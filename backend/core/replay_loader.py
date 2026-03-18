from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ReplayLoader:
    """Load replay demos and fetch stage/risk payloads."""

    def __init__(self, replays_dir: str) -> None:
        self.replays_dir = Path(replays_dir)

    def load_demo(self, demo_id: str) -> dict[str, Any]:
        if not demo_id:
            raise ValueError("demo_id 不能为空")

        path = self.replays_dir / f"{demo_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"未找到 replay 文件：{path.name}")

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"replay JSON 解析失败：{path.name}") from exc

        if not isinstance(data, dict):
            raise ValueError("replay 文件内容必须是 JSON 对象")

        mode = str(data.get("mode", "")).lower()
        if mode and mode != "replay":
            raise ValueError(f"replay 文件 mode 非 replay：{mode}")

        return data

    def list_demos(self) -> list[dict[str, str]]:
        demos: list[dict[str, str]] = []
        if not self.replays_dir.exists():
            return demos

        for path in sorted(self.replays_dir.glob("*.json")):
            try:
                data = self.load_demo(path.stem)
            except Exception:
                continue

            demos.append(
                {
                    # Use filename stem as canonical id to match load_demo() lookup.
                    "demo_id": path.stem,
                    "title": str(data.get("title") or path.stem),
                    "case_type": str(data.get("case_type") or ""),
                    "summary": str(data.get("summary") or ""),
                }
            )

        return demos

    def get_stage_payload(self, demo_id: str, stage: str) -> dict[str, Any]:
        data = self.load_demo(demo_id)
        stages = data.get("stages")
        if not isinstance(stages, list):
            raise ValueError("replay 文件缺少 stages 列表")

        for item in stages:
            if isinstance(item, dict) and item.get("stage") == stage:
                return item

        raise ValueError(f"replay 中不存在阶段：{stage}")

    def get_evidence_rounds(self, demo_id: str, fallback: int = 2) -> int:
        data = self.load_demo(demo_id)
        value = data.get("evidence_rounds", fallback)
        try:
            rounds = int(value)
        except (TypeError, ValueError):
            rounds = fallback

        return rounds if rounds >= 1 else fallback

    def get_risk_report_payload(self, demo_id: str) -> dict[str, Any]:
        data = self.load_demo(demo_id)
        payload = data.get("risk_report")
        if not isinstance(payload, dict):
            raise ValueError("replay 文件缺少 risk_report 对象")
        return payload
