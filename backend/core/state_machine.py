from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from typing import Any


class TrialStage(str, Enum):
    """庭审状态枚举（默认 14 个状态）。"""

    INIT = "INIT"
    PLAINTIFF_STATEMENT = "PLAINTIFF_STATEMENT"
    DEFENDANT_DEFENSE = "DEFENDANT_DEFENSE"
    EVIDENCE_PLAINTIFF_1 = "EVIDENCE_PLAINTIFF_1"
    EVIDENCE_DEFENDANT_1 = "EVIDENCE_DEFENDANT_1"
    EVIDENCE_PLAINTIFF_2 = "EVIDENCE_PLAINTIFF_2"
    EVIDENCE_DEFENDANT_2 = "EVIDENCE_DEFENDANT_2"
    JUDGE_FOCUS = "JUDGE_FOCUS"
    DEBATE_PLAINTIFF = "DEBATE_PLAINTIFF"
    DEBATE_DEFENDANT = "DEBATE_DEFENDANT"
    FINAL_STATEMENT_PLAINTIFF = "FINAL_STATEMENT_PLAINTIFF"
    FINAL_STATEMENT_DEFENDANT = "FINAL_STATEMENT_DEFENDANT"
    JUDGMENT = "JUDGMENT"
    FINISHED = "FINISHED"


@dataclass
class StageInfo:
    """当前阶段展示信息。"""

    stage: str
    role: str
    label: str
    progress: dict[str, Any]


class TrialFSM:
    """庭审有限状态机：负责严格、单向推进庭审流程。"""

    def __init__(self, evidence_rounds: int = 2, current_stage: str | None = None) -> None:
        if evidence_rounds < 1:
            raise ValueError("举证轮数必须大于等于 1")

        self.evidence_rounds = evidence_rounds
        self._sequence = self._build_sequence(evidence_rounds)
        self.current_stage = current_stage or self._sequence[0]
        if self.current_stage not in self._sequence:
            raise ValueError(f"非法状态：{self.current_stage}")

    @staticmethod
    def _build_sequence(evidence_rounds: int) -> list[str]:
        sequence = [
            TrialStage.INIT.value,
            TrialStage.PLAINTIFF_STATEMENT.value,
            TrialStage.DEFENDANT_DEFENSE.value,
        ]

        # 默认 2 轮对应 14 状态；若配置更高轮数，状态机会自动扩展。
        for round_idx in range(1, evidence_rounds + 1):
            sequence.append(f"EVIDENCE_PLAINTIFF_{round_idx}")
            sequence.append(f"EVIDENCE_DEFENDANT_{round_idx}")

        sequence.extend(
            [
                TrialStage.JUDGE_FOCUS.value,
                TrialStage.DEBATE_PLAINTIFF.value,
                TrialStage.DEBATE_DEFENDANT.value,
                TrialStage.FINAL_STATEMENT_PLAINTIFF.value,
                TrialStage.FINAL_STATEMENT_DEFENDANT.value,
                TrialStage.JUDGMENT.value,
                TrialStage.FINISHED.value,
            ]
        )
        return sequence

    def advance(self) -> str:
        """推进到下一状态，若已结束则保持 FINISHED。"""
        if self.current_stage == TrialStage.FINISHED.value:
            return self.current_stage

        index = self._sequence.index(self.current_stage)
        if index >= len(self._sequence) - 1:
            self.current_stage = TrialStage.FINISHED.value
        else:
            self.current_stage = self._sequence[index + 1]
        return self.current_stage

    def is_finished(self) -> bool:
        return self.current_stage == TrialStage.FINISHED.value

    def get_current_role(self) -> str:
        """根据当前状态返回应发言角色。"""
        stage = self.current_stage
        if stage in {TrialStage.INIT.value, TrialStage.JUDGE_FOCUS.value, TrialStage.JUDGMENT.value}:
            return "judge"
        if stage in {
            TrialStage.PLAINTIFF_STATEMENT.value,
            TrialStage.DEBATE_PLAINTIFF.value,
            TrialStage.FINAL_STATEMENT_PLAINTIFF.value,
        }:
            return "plaintiff"
        if stage in {
            TrialStage.DEFENDANT_DEFENSE.value,
            TrialStage.DEBATE_DEFENDANT.value,
            TrialStage.FINAL_STATEMENT_DEFENDANT.value,
        }:
            return "defendant"

        if stage.startswith("EVIDENCE_PLAINTIFF_"):
            return "plaintiff"
        if stage.startswith("EVIDENCE_DEFENDANT_"):
            return "defendant"
        if stage == TrialStage.FINISHED.value:
            return "system"

        raise ValueError(f"无法识别角色的状态：{stage}")

    def get_progress(self) -> dict[str, Any]:
        """返回进度信息。"""
        index = self._sequence.index(self.current_stage)
        total = len(self._sequence)
        percent = round((index + 1) / total * 100, 2)
        return {
            "current": index + 1,
            "total": total,
            "percent": percent,
            "evidence_rounds": self.evidence_rounds,
        }

    def get_stage_label(self, stage: str | None = None) -> str:
        """返回中文阶段标题。"""
        current = stage or self.current_stage

        static_map = {
            TrialStage.INIT.value: "开庭宣告",
            TrialStage.PLAINTIFF_STATEMENT.value: "原告诉讼陈述",
            TrialStage.DEFENDANT_DEFENSE.value: "被告答辩",
            TrialStage.JUDGE_FOCUS.value: "法官归纳争议焦点",
            TrialStage.DEBATE_PLAINTIFF.value: "法庭辩论（原告）",
            TrialStage.DEBATE_DEFENDANT.value: "法庭辩论（被告）",
            TrialStage.FINAL_STATEMENT_PLAINTIFF.value: "最后陈述（原告）",
            TrialStage.FINAL_STATEMENT_DEFENDANT.value: "最后陈述（被告）",
            TrialStage.JUDGMENT.value: "法官宣判",
            TrialStage.FINISHED.value: "庭审结束",
        }
        if current in static_map:
            return static_map[current]

        plaintiff_match = re.match(r"^EVIDENCE_PLAINTIFF_(\d+)$", current)
        if plaintiff_match:
            return f"原告举证（第 {plaintiff_match.group(1)} 轮）"

        defendant_match = re.match(r"^EVIDENCE_DEFENDANT_(\d+)$", current)
        if defendant_match:
            return f"被告质证（第 {defendant_match.group(1)} 轮）"

        return "未知阶段"

    def get_stage_info(self) -> StageInfo:
        return StageInfo(
            stage=self.current_stage,
            role=self.get_current_role(),
            label=self.get_stage_label(),
            progress=self.get_progress(),
        )

    def reset(self) -> str:
        self.current_stage = self._sequence[0]
        return self.current_stage
