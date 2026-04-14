from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from core.pdf_exporter import ROLE_LABELS, SECTION_MAP


class TrialDocxExporter:
    """庭审笔录 Word 导出器。"""

    def __init__(self) -> None:
        self.doc = Document()

    @staticmethod
    def _extract_meta(case_info: str) -> dict[str, str]:
        def pick(key: str, default: str) -> str:
            match = re.search(rf"(?:^|\n)\s*[-*]?\s*{key}[:：]\s*(.+)", case_info)
            if match:
                return match.group(1).strip()
            return default

        return {
            "案号": pick("案号", "（未载明）"),
            "原告": pick("原告", "（未载明）"),
            "被告": pick("被告", "（未载明）"),
            "审判员": "AI 审判员",
        }

    @staticmethod
    def _section_key(stage: str) -> str:
        if stage.startswith("EVIDENCE_PLAINTIFF"):
            return "EVIDENCE_PLAINTIFF"
        if stage.startswith("EVIDENCE_DEFENDANT"):
            return "EVIDENCE_DEFENDANT"
        return stage

    def _set_font(self, paragraph, font_name: str = "宋体", font_size: int = 11, bold: bool = False):
        for run in paragraph.runs:
            run.font.name = font_name
            run.font.size = Pt(font_size)
            run.font.bold = bold
            run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)

    def _add_horizontal_line(self, paragraph):
        p = paragraph._p
        pPr = p.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '12')
        bottom.set(qn('w:space'), '1')
        bottom.set(qn('w:color'), '000000')
        pBdr.append(bottom)
        pPr.append(pBdr)

    def _add_judgment_content_with_separator(self, role: str, content: str):
        judgment_keywords = ["判决如下", "裁判如下", "裁定如下"]
        found_separator = False
        
        for keyword in judgment_keywords:
            if keyword in content:
                parts = content.split(keyword, 1)
                if parts[0].strip():
                    p1 = self.doc.add_paragraph(f"【{role}】：{parts[0].strip()}")
                    self._set_font(p1, "宋体", 11)
                
                sep_p = self.doc.add_paragraph()
                self._add_horizontal_line(sep_p)
                
                p2 = self.doc.add_paragraph(f"【{role}】：{keyword}{parts[1]}")
                self._set_font(p2, "宋体", 11)
                found_separator = True
                break
        
        if not found_separator:
            speech_p = self.doc.add_paragraph(f"【{role}】：{content}")
            self._set_font(speech_p, "宋体", 11)

    def export(
        self,
        output_path: str,
        trial_id: str,
        case_name: str,
        case_info: str,
        utterances: list[dict[str, Any]],
    ) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        self.doc = Document()

        meta = self._extract_meta(case_info)

        title = self.doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title.add_run("民事案件庭审笔录")
        title_run.font.name = "宋体"
        title_run.font.size = Pt(20)
        title_run.font.bold = True
        title_run._element.rPr.rFonts.set(qn('w:eastAsia'), "宋体")

        self.doc.add_paragraph()

        meta_items = [
            f"案号：{meta['案号']}",
            f"原告：{meta['原告']}",
            f"被告：{meta['被告']}",
            f"审判员：{meta['审判员']}",
            f"庭审编号：{trial_id}",
            f"案件名称：{case_name}",
        ]

        for item in meta_items:
            p = self.doc.add_paragraph(item)
            self._set_font(p, "宋体", 11)

        separator = self.doc.add_paragraph()
        self._add_horizontal_line(separator)

        self.doc.add_paragraph()

        current_section = ""
        for row in utterances:
            stage = row.get("stage", "")
            section = SECTION_MAP.get(self._section_key(stage), "九、其他记录")
            if section != current_section:
                self.doc.add_paragraph()
                section_p = self.doc.add_paragraph(section)
                self._set_font(section_p, "宋体", 14, bold=True)
                section_sep = self.doc.add_paragraph()
                self._add_horizontal_line(section_sep)
                current_section = section

            role = ROLE_LABELS.get(row.get("role", ""), "发言人")
            content = (row.get("content") or "").strip() or "（无内容）"
            
            if stage == "JUDGMENT":
                self._add_judgment_content_with_separator(role, content)
            else:
                speech_p = self.doc.add_paragraph(f"【{role}】：{content}")
                self._set_font(speech_p, "宋体", 11)

        self.doc.add_paragraph()
        self.doc.add_paragraph()

        footer_sep = self.doc.add_paragraph()
        self._add_horizontal_line(footer_sep)

        self.doc.add_paragraph()

        footer_items = [
            "以上笔录经各方当事人核对无误。",
            "",
            "审判员签名：____________________",
            "原告代理人签名：________________",
            "被告代理人签名：________________",
        ]

        for i, item in enumerate(footer_items):
            p = self.doc.add_paragraph(item)
            self._set_font(p, "宋体", 11)
            if i >= 2:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        self.doc.save(str(path))
        return str(path)
