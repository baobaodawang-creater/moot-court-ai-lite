from __future__ import annotations

import json
import os
from pathlib import Path
import re
import uuid
from typing import Any

from docx import Document
from fastapi import UploadFile
from openai import AsyncOpenAI
from PyPDF2 import PdfReader


class CaseImporter:
    """案卷智能导入：上传文件 -> 提取文本 -> 大模型结构化 -> 生成案件目录。"""

    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir)
        self.cases_dir = self.base_dir / "cases"
        self.upload_dir = self.base_dir / "data" / "uploads"

    async def import_case(self, files: list[UploadFile]) -> dict[str, Any]:
        if not files:
            raise ValueError("未上传任何文件")

        case_upload_id = uuid.uuid4().hex[:12]
        save_dir = self.upload_dir / case_upload_id
        save_dir.mkdir(parents=True, exist_ok=True)

        extracted_blocks: list[str] = []
        file_summaries: list[dict[str, str]] = []

        for file in files:
            filename = file.filename or f"unknown_{uuid.uuid4().hex[:8]}"
            file_path = save_dir / filename
            data = await file.read()
            file_path.write_bytes(data)

            text = self._extract_text(file_path)
            status = "已提取" if text else "已跳过"
            file_summaries.append({"file": filename, "status": status})

            if text:
                extracted_blocks.append(f"### 文件：{filename}\n{text}")

        merged_text = "\n\n".join(extracted_blocks).strip()
        if not merged_text:
            raise ValueError("上传文件未提取到可用文本（图片暂不支持 OCR）")

        case_struct = await self._analyze_case(merged_text)
        case_name = self._normalize_case_name(case_struct.get("case_name") or "导入案件")
        case_name = self._ensure_unique_case_name(case_name)
        case_dir = self.cases_dir / case_name
        self._write_case_files(case_dir, case_struct)

        summary = {
            "案号": case_struct.get("case_number") or "（未识别）",
            "案由": case_struct.get("cause_of_action") or "（未识别）",
            "诉讼请求条数": len(case_struct.get("claims") or []),
            "原告证据条数": len(case_struct.get("plaintiff_evidence") or []),
            "被告证据条数": len(case_struct.get("defendant_evidence") or []),
            "争议焦点": case_struct.get("dispute_focus") or "（未识别）",
        }

        return {
            "case_name": case_name,
            "summary": summary,
            "files": file_summaries,
        }

    @staticmethod
    def _extract_text(path: Path) -> str:
        suffix = path.suffix.lower()
        try:
            if suffix == ".pdf":
                return CaseImporter._extract_pdf(path)
            if suffix == ".docx":
                return CaseImporter._extract_docx(path)
            if suffix in {".txt", ".md", ".json", ".csv"}:
                return CaseImporter._extract_text_file(path)
            if suffix in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
                return ""
            return CaseImporter._extract_text_file(path)
        except Exception:
            return ""

    @staticmethod
    def _extract_pdf(path: Path) -> str:
        reader = PdfReader(str(path))
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        return "\n".join(pages).strip()

    @staticmethod
    def _extract_docx(path: Path) -> str:
        doc = Document(str(path))
        return "\n".join([p.text for p in doc.paragraphs if p.text]).strip()

    @staticmethod
    def _extract_text_file(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError:
            return path.read_text(encoding="gbk", errors="ignore").strip()

    async def _analyze_case(self, merged_text: str) -> dict[str, Any]:
        api_key = os.getenv("DEEPSEEK_API_KEY", "")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

        if not api_key:
            raise ValueError("缺少 DEEPSEEK_API_KEY，无法执行案卷智能解析")

        client = AsyncOpenAI(api_key=api_key, base_url=base_url)

        system_prompt = """
你是中国民商事诉讼案件整理助手。请从用户提供的案卷文本中提取关键信息，并严格输出 JSON。

JSON 必须符合以下结构（字段必须齐全）：
{
  "case_name": "案件名称",
  "case_number": "案号（如有）",
  "plaintiff": "原告名称",
  "defendant": "被告名称",
  "cause_of_action": "案由",
  "claims": ["诉讼请求1", "诉讼请求2"],
  "plaintiff_facts": "原告主张的事实（详细）",
  "defendant_facts": "被告主张的事实（如能从文件推断）",
  "dispute_focus": "争议焦点",
  "plaintiff_evidence": [
    {"id": "P01", "name": "证据名称", "content": "证据内容摘要"}
  ],
  "defendant_evidence": [
    {"id": "D01", "name": "证据名称", "content": "证据内容摘要"}
  ],
  "legal_references": "相关法律条文"
}

要求：
1. 仅输出 JSON，不输出额外解释文字。
2. 如信息缺失，用“（未明确）”或空数组填充，不得编造。
3. 原告/被告证据 id 分别使用 P01/P02 与 D01/D02 递增。
4. 输出语言为中文。
""".strip()

        resp = await client.chat.completions.create(
            model=model,
            temperature=0.1,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        "请基于以下案卷文本进行结构化提取：\n\n"
                        f"{merged_text[:120000]}"
                    ),
                },
            ],
        )

        content = (resp.choices[0].message.content or "").strip()
        data = self._parse_json(content)
        return self._normalize_struct(data)

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any]:
        if not text:
            raise ValueError("模型返回为空，无法解析案件")

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group(0))

        raise ValueError("模型返回不是合法 JSON")

    @staticmethod
    def _normalize_struct(data: dict[str, Any]) -> dict[str, Any]:
        result = {
            "case_name": data.get("case_name") or "导入案件",
            "case_number": data.get("case_number") or "（未明确）",
            "plaintiff": data.get("plaintiff") or "（未明确）",
            "defendant": data.get("defendant") or "（未明确）",
            "cause_of_action": data.get("cause_of_action") or "（未明确）",
            "claims": data.get("claims") if isinstance(data.get("claims"), list) else [],
            "plaintiff_facts": data.get("plaintiff_facts") or "（未明确）",
            "defendant_facts": data.get("defendant_facts") or "（未明确）",
            "dispute_focus": data.get("dispute_focus") or "（未明确）",
            "plaintiff_evidence": data.get("plaintiff_evidence") if isinstance(data.get("plaintiff_evidence"), list) else [],
            "defendant_evidence": data.get("defendant_evidence") if isinstance(data.get("defendant_evidence"), list) else [],
            "legal_references": data.get("legal_references") or "（未明确）",
        }
        return result

    @staticmethod
    def _normalize_case_name(case_name: str) -> str:
        name = re.sub(r"[\\/:*?\"<>|]", "_", case_name).strip()
        return name or "导入案件"

    def _ensure_unique_case_name(self, case_name: str) -> str:
        if not (self.cases_dir / case_name).exists():
            return case_name

        idx = 2
        while True:
            candidate = f"{case_name}_{idx}"
            if not (self.cases_dir / candidate).exists():
                return candidate
            idx += 1

    @staticmethod
    def _safe_filename(text: str) -> str:
        return re.sub(r"[^\w\u4e00-\u9fa5-]+", "_", text).strip("_") or "未命名证据"

    def _write_case_files(self, case_dir: Path, data: dict[str, Any]) -> None:
        (case_dir / "evidence" / "plaintiff").mkdir(parents=True, exist_ok=True)
        (case_dir / "evidence" / "defendant").mkdir(parents=True, exist_ok=True)

        claims_text = "\n".join([f"  {i + 1}. {item}" for i, item in enumerate(data["claims"])])
        if not claims_text:
            claims_text = "  1. （未明确）"

        case_info = (
            f"# {data['case_name']}\n\n"
            f"- 案号：{data['case_number']}\n"
            f"- 原告：{data['plaintiff']}\n"
            f"- 被告：{data['defendant']}\n"
            f"- 案由：{data['cause_of_action']}\n"
            f"- 争议焦点：{data['dispute_focus']}\n"
            f"- 诉讼请求：\n{claims_text}\n"
        )

        (case_dir / "case_info.md").write_text(case_info, encoding="utf-8")
        (case_dir / "plaintiff_facts.md").write_text(
            f"# 原告事实主张\n\n{data['plaintiff_facts']}\n",
            encoding="utf-8",
        )
        (case_dir / "defendant_facts.md").write_text(
            f"# 被告事实主张\n\n{data['defendant_facts']}\n",
            encoding="utf-8",
        )
        (case_dir / "legal_references.md").write_text(
            f"# 法律参考\n\n{data['legal_references']}\n",
            encoding="utf-8",
        )

        self._write_evidence_group(case_dir / "evidence" / "plaintiff", data["plaintiff_evidence"], "P")
        self._write_evidence_group(case_dir / "evidence" / "defendant", data["defendant_evidence"], "D")

    def _write_evidence_group(self, target_dir: Path, items: list[dict[str, Any]], prefix: str) -> None:
        if not items:
            placeholder = target_dir / f"{prefix}01_暂无证据.md"
            placeholder.write_text(f"# {prefix}01 暂无证据\n\n（模型未识别到明确证据）\n", encoding="utf-8")
            return

        for idx, item in enumerate(items, start=1):
            evidence_id = item.get("id") or f"{prefix}{idx:02d}"
            name = item.get("name") or "未命名证据"
            content = item.get("content") or "（无内容）"
            filename = f"{evidence_id}_{self._safe_filename(name)}.md"
            file_path = target_dir / filename
            file_path.write_text(
                f"# {evidence_id} {name}\n\n{content}\n",
                encoding="utf-8",
            )
