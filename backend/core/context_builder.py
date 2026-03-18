from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

from core.agent_memory import ExperienceMemory
from core.knowledge_base import KnowledgeBase


@dataclass
class CaseData:
    """案件材料聚合对象。"""

    case_name: str
    case_info: str
    plaintiff_facts: str
    defendant_facts: str
    legal_references: str
    plaintiff_evidence: list[dict[str, str]]
    defendant_evidence: list[dict[str, str]]


class ContextBuilder:
    """分阶段上下文构建器：按当前庭审阶段精准注入信息。"""

    def __init__(
        self,
        prompts_dir: str,
        cases_dir: str,
        history_char_limit: int = 6000,
        experience_memory: ExperienceMemory | None = None,
    ) -> None:
        self.prompts_dir = Path(prompts_dir)
        self.cases_dir = Path(cases_dir)
        self.history_char_limit = history_char_limit
        self.knowledge_base = KnowledgeBase()
        self.experience_memory = experience_memory

    def list_cases(self) -> list[str]:
        if not self.cases_dir.exists():
            return []
        return sorted([p.name for p in self.cases_dir.iterdir() if p.is_dir()])

    def build_messages(
        self,
        stage: str,
        role: str,
        case_name: str,
        transcript: list[dict[str, Any]],
    ) -> tuple[str, list[dict[str, str]]]:
        case_data = self.load_case(case_name)
        role_prompt = self._read_text(self.prompts_dir / f"{role}.md")
        stage_key = self._resolve_stage_key(stage)
        stage_prompt = self._read_text(self.prompts_dir / "stages" / f"{stage_key}.md")

        stage_context = self._build_stage_context(stage, role, case_data, transcript)
        history_text = self._build_history_text(transcript)
        legal_hits = self.knowledge_base.search(f"{case_name} {stage}")
        legal_knowledge = "\n".join([f"- {item}" for item in legal_hits]) if legal_hits else "（暂无外部法律知识检索结果）"
        case_type = self._extract_case_type(case_data.case_info)
        experience_items = self._retrieve_role_experiences(role=role, case_type=case_type, top_k=5)
        experience_text = self._format_experience_prompt(experience_items)

        system_prompt_template = (
            "{role_prompt}\n\n"
            "【历史庭审经验参考】\n{experience_reference}\n\n"
            "【阶段任务】\n{stage_prompt}\n\n"
            "【法律知识补充】\n{legal_knowledge}\n\n"
            "【输出要求】\n"
            "1. 全文中文表达，语气专业、简洁。\n"
            "2. 紧扣当前阶段，不得越权进入下一阶段。\n"
            "3. 如引用证据，请标注证据编号。\n"
            "4. 避免编造案件中不存在的事实。"
        )
        system_prompt = system_prompt_template.format(
            role_prompt=role_prompt,
            experience_reference=experience_text,
            stage_prompt=stage_prompt,
            legal_knowledge=legal_knowledge,  # 预留占位符：{legal_knowledge}
        )

        user_content = (
            f"【当前案件】\n{case_data.case_name}\n\n"
            f"【当前阶段】\n{stage}\n\n"
            f"【阶段上下文】\n{stage_context}\n\n"
            f"【历史发言】\n{history_text}\n"
        )

        messages = [{"role": "user", "content": user_content}]
        return system_prompt, messages

    def load_case(self, case_name: str) -> CaseData:
        case_dir = self.cases_dir / case_name
        if not case_dir.exists():
            raise FileNotFoundError(f"未找到案件目录：{case_name}")

        return CaseData(
            case_name=case_name,
            case_info=self._read_text(case_dir / "case_info.md"),
            plaintiff_facts=self._read_text(case_dir / "plaintiff_facts.md"),
            defendant_facts=self._read_text(case_dir / "defendant_facts.md"),
            legal_references=self._read_text(case_dir / "legal_references.md"),
            plaintiff_evidence=self._load_evidence(case_dir / "evidence" / "plaintiff"),
            defendant_evidence=self._load_evidence(case_dir / "evidence" / "defendant"),
        )

    def _build_stage_context(
        self,
        stage: str,
        role: str,
        case_data: CaseData,
        transcript: list[dict[str, Any]],
    ) -> str:
        if stage == "INIT":
            return (
                f"{case_data.case_info}\n\n"
                "请法官宣读法庭纪律、核对当事人信息，并宣布开庭。"
            )

        if stage == "PLAINTIFF_STATEMENT":
            return (
                f"【案件信息】\n{case_data.case_info}\n\n"
                f"【原告事实主张】\n{case_data.plaintiff_facts}\n\n"
                f"【原告证据目录】\n{self._format_evidence_list(case_data.plaintiff_evidence)}"
            )

        if stage == "DEFENDANT_DEFENSE":
            plaintiff_statement = self._latest_content_by_role(transcript, "plaintiff")
            return (
                f"【案件信息】\n{case_data.case_info}\n\n"
                f"【被告事实主张】\n{case_data.defendant_facts}\n\n"
                f"【被告证据目录】\n{self._format_evidence_list(case_data.defendant_evidence)}\n\n"
                f"【原告上一轮陈述】\n{plaintiff_statement or '（暂无）'}"
            )

        if stage.startswith("EVIDENCE_PLAINTIFF_"):
            round_idx = self._parse_round(stage)
            evidence_text = self._pick_evidence_text(case_data.plaintiff_evidence, round_idx)
            return (
                f"【原告事实主张】\n{case_data.plaintiff_facts}\n\n"
                f"【本轮举证材料（第 {round_idx} 轮）】\n{evidence_text}\n\n"
                "请围绕该证据的真实性、合法性、关联性进行举证说明。"
            )

        if stage.startswith("EVIDENCE_DEFENDANT_"):
            round_idx = self._parse_round(stage)
            target_evidence = self._pick_evidence_text(case_data.plaintiff_evidence, round_idx)
            return (
                f"【被告事实主张】\n{case_data.defendant_facts}\n\n"
                f"【本轮需质证的原告证据（第 {round_idx} 轮）】\n{target_evidence}\n\n"
                "请围绕证据三性与证明力提出质证意见，必要时指出矛盾点。"
            )

        if stage == "JUDGE_FOCUS":
            evidence_history = "\n".join(
                [
                    f"- {item['role']}({item['stage']}): {item['content'][:220]}"
                    for item in transcript
                    if item["stage"].startswith("EVIDENCE_")
                ]
            )
            return (
                f"【法律参考】\n{case_data.legal_references}\n\n"
                f"【举证质证摘要】\n{evidence_history or '（暂无）'}\n\n"
                "请归纳 2-4 个争议焦点，语言中立。"
            )

        if stage in {"DEBATE_PLAINTIFF", "DEBATE_DEFENDANT"}:
            judge_focus = self._latest_content_by_stage(transcript, "JUDGE_FOCUS")
            side_facts = case_data.plaintiff_facts if role == "plaintiff" else case_data.defendant_facts
            return (
                f"【法官归纳的争议焦点】\n{judge_focus or '（法官尚未归纳）'}\n\n"
                f"【本方事实与证据基础】\n{side_facts}\n\n"
                "请围绕争议焦点进行法庭辩论，突出逻辑链条。"
            )

        if stage.startswith("FINAL_STATEMENT_"):
            side_facts = case_data.plaintiff_facts if role == "plaintiff" else case_data.defendant_facts
            return (
                f"【本方核心主张】\n{side_facts}\n\n"
                "请作最后陈述，重点回应争议焦点并提出明确诉请/抗辩请求。"
            )

        if stage == "JUDGMENT":
            return (
                f"【法律参考】\n{case_data.legal_references}\n\n"
                "请根据庭审记录作出裁判：先认定事实，再释明法律适用，最后给出主文。"
            )

        return "请根据当前角色与阶段正常发言。"

    def _build_history_text(self, transcript: list[dict[str, Any]]) -> str:
        if not transcript:
            return "（无历史发言）"

        rows = [
            f"[{item['stage']}] {item['role']}: {item['content']}"
            for item in transcript
        ]
        text = "\n".join(rows)
        if len(text) <= self.history_char_limit:
            return text

        # 轻量压缩策略：保留最近记录，早期内容做摘要提示。
        tail = text[-self.history_char_limit :]
        return (
            "（历史记录较长，以下为截取的最近内容）\n"
            f"{tail}"
        )

    @staticmethod
    def _extract_case_type(case_info: str) -> str:
        match = re.search(r"(?:^|\n)\s*[-*]?\s*案由[:：]\s*(.+)", case_info)
        if match:
            return match.group(1).strip()
        if "民间借贷" in case_info:
            return "民间借贷纠纷"
        return "一般民事纠纷"

    def _retrieve_role_experiences(self, role: str, case_type: str, top_k: int) -> list[dict[str, Any]]:
        if not self.experience_memory:
            return []
        try:
            return self.experience_memory.retrieve_sync(role=role, case_type=case_type, top_k=top_k)
        except Exception:
            return []

    @staticmethod
    def _format_experience_prompt(experiences: list[dict[str, Any]]) -> str:
        if not experiences:
            return "（暂无可用历史经验）"

        lines = []
        for idx, exp in enumerate(experiences, start=1):
            status = "✅ 成功经验" if bool(exp.get("success")) else "⚠️ 失败教训"
            lesson = exp.get("lesson", "（无经验描述）")
            context = exp.get("context") or "（未提供场景）"
            lines.append(f"{idx}. [{status}] {lesson}")
            lines.append(f"   场景：{context}")
        lines.append("请参考以上经验，但需结合本案事实灵活运用。")
        return "\n".join(lines)

    def _resolve_stage_key(self, stage: str) -> str:
        if stage.startswith("EVIDENCE_PLAINTIFF_"):
            return "evidence_plaintiff"
        if stage.startswith("EVIDENCE_DEFENDANT_"):
            return "evidence_defendant"

        mapping = {
            "INIT": "opening",
            "PLAINTIFF_STATEMENT": "plaintiff_statement",
            "DEFENDANT_DEFENSE": "defendant_defense",
            "JUDGE_FOCUS": "judge_focus",
            "DEBATE_PLAINTIFF": "debate_plaintiff",
            "DEBATE_DEFENDANT": "debate_defendant",
            "FINAL_STATEMENT_PLAINTIFF": "final_statement_plaintiff",
            "FINAL_STATEMENT_DEFENDANT": "final_statement_defendant",
            "JUDGMENT": "judgment",
            "FINISHED": "finished",
        }
        return mapping.get(stage, "general")

    @staticmethod
    def _parse_round(stage: str) -> int:
        match = re.search(r"_(\d+)$", stage)
        if not match:
            return 1
        return int(match.group(1))

    @staticmethod
    def _read_text(path: Path) -> str:
        if not path.exists():
            return "（文件缺失）"
        return path.read_text(encoding="utf-8").strip()

    def _load_evidence(self, evidence_dir: Path) -> list[dict[str, str]]:
        if not evidence_dir.exists():
            return []

        result = []
        for file in sorted(evidence_dir.glob("*.md")):
            result.append(
                {
                    "id": file.stem,
                    "title": file.stem,
                    "content": file.read_text(encoding="utf-8").strip(),
                    "path": str(file),
                }
            )
        return result

    @staticmethod
    def _format_evidence_list(items: list[dict[str, str]]) -> str:
        if not items:
            return "（暂无证据）"
        return "\n".join([f"- {item['id']}" for item in items])

    @staticmethod
    def _pick_evidence_text(items: list[dict[str, str]], round_idx: int) -> str:
        if not items:
            return "（暂无证据）"
        index = min(max(round_idx - 1, 0), len(items) - 1)
        item = items[index]
        return f"[{item['id']}]\n{item['content']}"

    @staticmethod
    def _latest_content_by_role(transcript: list[dict[str, Any]], role: str) -> str:
        for item in reversed(transcript):
            if item["role"] == role:
                return item["content"]
        return ""

    @staticmethod
    def _latest_content_by_stage(transcript: list[dict[str, Any]], stage: str) -> str:
        for item in reversed(transcript):
            if item["stage"] == stage:
                return item["content"]
        return ""
