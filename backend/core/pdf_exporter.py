from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer


ROLE_LABELS = {
    "judge": "审判长",
    "plaintiff": "原告代理人",
    "defendant": "被告代理人",
    "human": "当事人",
    "system": "系统",
}

SECTION_MAP = {
    "INIT": "一、开庭程序",
    "PLAINTIFF_STATEMENT": "二、法庭调查",
    "DEFENDANT_DEFENSE": "二、法庭调查",
    "EVIDENCE_PLAINTIFF": "三、举证质证",
    "EVIDENCE_DEFENDANT": "三、举证质证",
    "JUDGE_FOCUS": "四、归纳争议焦点",
    "DEBATE_PLAINTIFF": "五、法庭辩论",
    "DEBATE_DEFENDANT": "五、法庭辩论",
    "FINAL_STATEMENT_PLAINTIFF": "六、最后陈述",
    "FINAL_STATEMENT_DEFENDANT": "六、最后陈述",
    "JUDGMENT": "七、法庭裁判",
    "FINISHED": "八、庭审结束",
}


class TrialPdfExporter:
    """庭审笔录 PDF 导出器。"""

    def __init__(self) -> None:
        self._register_fonts()
        self.styles = self._build_styles()

    @staticmethod
    def _register_fonts() -> None:
        # STSong-Light 是 reportlab 内置 CID 中文字体，macOS 上可稳定显示中文。
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))

    @staticmethod
    def _escape(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br/>")
        )

    def _build_styles(self) -> dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()
        return {
            "title": ParagraphStyle(
                "title",
                parent=base["Title"],
                fontName="STSong-Light",
                fontSize=20,
                leading=28,
                alignment=1,
                spaceAfter=12,
            ),
            "meta": ParagraphStyle(
                "meta",
                parent=base["BodyText"],
                fontName="STSong-Light",
                fontSize=11,
                leading=18,
                spaceAfter=4,
            ),
            "section": ParagraphStyle(
                "section",
                parent=base["Heading2"],
                fontName="STSong-Light",
                fontSize=14,
                leading=22,
                spaceBefore=10,
                spaceAfter=6,
            ),
            "speech": ParagraphStyle(
                "speech",
                parent=base["BodyText"],
                fontName="STSong-Light",
                fontSize=11,
                leading=18,
                firstLineIndent=0,
                spaceAfter=6,
            ),
            "footer": ParagraphStyle(
                "footer",
                parent=base["BodyText"],
                fontName="STSong-Light",
                fontSize=11,
                leading=18,
                spaceBefore=12,
            ),
        }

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

        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            leftMargin=20 * mm,
            rightMargin=20 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title="民事案件庭审笔录",
        )

        meta = self._extract_meta(case_info)
        story: list[Any] = [
            Paragraph("民事案件庭审笔录", self.styles["title"]),
            Paragraph(f"案号：{self._escape(meta['案号'])}", self.styles["meta"]),
            Paragraph(f"原告：{self._escape(meta['原告'])}", self.styles["meta"]),
            Paragraph(f"被告：{self._escape(meta['被告'])}", self.styles["meta"]),
            Paragraph(f"审判员：{self._escape(meta['审判员'])}", self.styles["meta"]),
            Paragraph(f"庭审编号：{self._escape(trial_id)}", self.styles["meta"]),
            Paragraph(f"案件名称：{self._escape(case_name)}", self.styles["meta"]),
            Spacer(1, 4 * mm),
            HRFlowable(width="100%", thickness=0.8, color="#666666"),
            Spacer(1, 2 * mm),
        ]

        current_section = ""
        for row in utterances:
            stage = row.get("stage", "")
            section = SECTION_MAP.get(self._section_key(stage), "九、其他记录")
            if section != current_section:
                story.append(Spacer(1, 2 * mm))
                story.append(Paragraph(section, self.styles["section"]))
                story.append(HRFlowable(width="100%", thickness=0.5, color="#999999"))
                story.append(Spacer(1, 1.5 * mm))
                current_section = section

            role = ROLE_LABELS.get(row.get("role", ""), "发言人")
            content = self._escape((row.get("content") or "").strip() or "（无内容）")
            story.append(Paragraph(f"【{role}】：{content}", self.styles["speech"]))

        story.extend(
            [
                Spacer(1, 8 * mm),
                HRFlowable(width="100%", thickness=0.8, color="#666666"),
                Spacer(1, 3 * mm),
                Paragraph("以上笔录经各方当事人核对无误。", self.styles["footer"]),
                Spacer(1, 4 * mm),
                Paragraph("审判员签名：____________________", self.styles["footer"]),
                Paragraph("原告代理人签名：________________", self.styles["footer"]),
                Paragraph("被告代理人签名：________________", self.styles["footer"]),
            ]
        )

        doc.build(story)
        return str(path)
