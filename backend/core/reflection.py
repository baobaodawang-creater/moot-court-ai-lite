from __future__ import annotations

import asyncio
from pathlib import Path
import re
from typing import Any

from core.agent_memory import ExperienceMemory
from core.context_builder import ContextBuilder
from core.llm_client import LLMClient
from core.transcript import TranscriptStore


class PostTrialReflector:
    """庭后反思执行器：庭审结束后自动复盘并沉淀经验。"""

    def __init__(
        self,
        transcript_store: TranscriptStore,
        context_builder: ContextBuilder,
        llm_client: LLMClient,
        experience_memory: ExperienceMemory,
        prompts_dir: str,
    ) -> None:
        self.transcript_store = transcript_store
        self.context_builder = context_builder
        self.llm_client = llm_client
        self.experience_memory = experience_memory
        self.prompts_dir = Path(prompts_dir)

    async def reflect(self, trial_id: str, role: str) -> dict[str, Any]:
        """对指定角色执行一次庭后反思并写入经验库。"""
        if await self.transcript_store.has_trial_reflection(trial_id, role):
            return {"role": role, "skipped": True, "reason": "已存在反思记录"}

        trial = await self.transcript_store.get_trial(trial_id)
        if not trial:
            raise ValueError("庭审不存在")

        utterances = await self.transcript_store.get_utterances(trial_id)
        if not utterances:
            raise ValueError("庭审无发言记录")

        case_data = self.context_builder.load_case(trial["case_name"])
        case_type = self._extract_case_type(case_data.case_info)
        judgment_text = self._extract_judgment_text(utterances)
        transcript_text = self._format_transcript(utterances)

        reflection_prompt = self._read_reflection_prompt(role)
        messages = [
            {
                "role": "user",
                "content": (
                    f"【案件名称】\n{trial['case_name']}\n\n"
                    f"【案由】\n{case_type}\n\n"
                    f"【完整庭审记录】\n{transcript_text}\n\n"
                    f"【最终判决摘要】\n{judgment_text or '（暂无）'}"
                ),
            }
        ]

        chunks: list[str] = []
        async for token in self.llm_client.stream_chat(
            role=role,
            system_prompt=reflection_prompt,
            messages=messages,
        ):
            chunks.append(token)

        reflection_text = "".join(chunks).strip()
        if not reflection_text:
            reflection_text = "（模型未返回有效反思内容）"

        await self.transcript_store.add_trial_reflection(trial_id=trial_id, role=role, content=reflection_text)

        experiences = self._parse_experiences(reflection_text)
        saved_count = 0
        for exp in experiences:
            await self.experience_memory.add_experience(
                role=role,
                case_type=case_type,
                lesson=exp["lesson"],
                context=exp.get("context", ""),
                success=exp.get("success", True),
                confidence=exp.get("confidence", 0.6),
                source_trial_id=trial_id,
            )
            saved_count += 1

        return {
            "role": role,
            "case_type": case_type,
            "saved_experiences": saved_count,
            "reflection": reflection_text,
        }

    async def reflect_all_roles(self, trial_id: str) -> list[dict[str, Any]]:
        """按三个角色执行庭后反思。"""
        results = []
        for role in ["plaintiff", "defendant", "judge"]:
            try:
                results.append(await self.reflect(trial_id, role))
            except Exception as exc:  # noqa: BLE001
                results.append({"role": role, "error": str(exc)})
        return results

    def schedule_reflection(self, trial_id: str) -> None:
        """后台异步触发反思，不阻塞当前请求。"""
        asyncio.create_task(self.reflect_all_roles(trial_id))

    def _read_reflection_prompt(self, role: str) -> str:
        path = self.prompts_dir / "reflection" / f"{role}_reflection.md"
        if not path.exists():
            raise ValueError(f"反思 Prompt 缺失：{path.name}")
        return path.read_text(encoding="utf-8").strip()

    @staticmethod
    def _format_transcript(utterances: list[dict[str, Any]]) -> str:
        role_map = {
            "plaintiff": "原告代理人",
            "defendant": "被告代理人",
            "judge": "审判长",
            "human": "当事人",
        }
        lines = []
        for item in utterances:
            role = role_map.get(item["role"], item["role"])
            lines.append(f"[{item['stage']}] 【{role}】：{item['content']}")
        return "\n".join(lines)

    @staticmethod
    def _extract_case_type(case_info: str) -> str:
        match = re.search(r"(?:^|\n)\s*[-*]?\s*案由[:：]\s*(.+)", case_info)
        if match:
            return match.group(1).strip()
        if "民间借贷" in case_info:
            return "民间借贷纠纷"
        return "一般民事纠纷"

    @staticmethod
    def _extract_judgment_text(utterances: list[dict[str, Any]]) -> str:
        for item in reversed(utterances):
            if item["stage"] == "JUDGMENT":
                return item["content"]
        return ""

    @staticmethod
    def _parse_experiences(text: str) -> list[dict[str, Any]]:
        """解析反思文本中的经验条目。"""
        pattern = re.compile(
            r"EXPERIENCE\s*[:：]\s*(?P<lesson>.+?)\n"
            r"APPLICABLE_TO\s*[:：]\s*(?P<context>.+?)\n"
            r"SUCCESS\s*[:：]\s*(?P<success>true|false)",
            flags=re.IGNORECASE | re.DOTALL,
        )

        items = []
        for m in pattern.finditer(text):
            lesson = m.group("lesson").strip()
            context = m.group("context").strip()
            success = m.group("success").lower() == "true"
            if lesson:
                items.append(
                    {
                        "lesson": lesson,
                        "context": context,
                        "success": success,
                        "confidence": 0.7 if success else 0.55,
                    }
                )

        # 若未命中标准格式，则退化为按行提取。
        if not items:
            for line in text.splitlines():
                if line.strip().startswith("EXPERIENCE"):
                    lesson = line.split(":", 1)[-1].strip() if ":" in line else line.split("：", 1)[-1].strip()
                    if lesson:
                        items.append(
                            {
                                "lesson": lesson,
                                "context": "通用场景",
                                "success": True,
                                "confidence": 0.5,
                            }
                        )

        return items[:5]
