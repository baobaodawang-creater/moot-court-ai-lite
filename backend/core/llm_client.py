from __future__ import annotations

from dataclasses import dataclass
import os
from typing import AsyncGenerator

from openai import AsyncOpenAI


@dataclass
class RoleLLMConfig:
    """单个角色对应的模型配置。"""

    api_key: str
    base_url: str
    model: str
    temperature: float


class LLMClient:
    """OpenAI SDK 统一封装，支持多角色与流式输出。"""

    def __init__(self) -> None:
        self._configs = {
            "plaintiff": RoleLLMConfig(
                api_key=os.getenv("DEEPSEEK_API_KEY", ""),
                base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
                model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
                temperature=0.7,
            ),
            "defendant": RoleLLMConfig(
                api_key=os.getenv("QWEN_API_KEY", ""),
                base_url=os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
                model=os.getenv("QWEN_MODEL", "qwen-max"),
                temperature=0.6,
            ),
            "judge": RoleLLMConfig(
                api_key=os.getenv("KIMI_API_KEY", ""),
                base_url=os.getenv("KIMI_BASE_URL", "https://api.moonshot.cn/v1"),
                model=os.getenv("KIMI_MODEL", "kimi-k2.5"),
                temperature=0.3,
            ),
        }

    @staticmethod
    def _extract_token(delta: object) -> str:
        """兼容多供应商流式字段：优先 content，其次 reasoning_content。"""
        content = getattr(delta, "content", None)
        if content:
            return str(content)

        reasoning_content = getattr(delta, "reasoning_content", None)
        if reasoning_content:
            return str(reasoning_content)

        # 兜底：部分 SDK/网关可能把字段放在字典结构中。
        if hasattr(delta, "model_dump"):
            delta_dict = delta.model_dump()
        elif isinstance(delta, dict):
            delta_dict = delta
        else:
            delta_dict = {}

        content = delta_dict.get("content")
        if content:
            return str(content)

        reasoning_content = delta_dict.get("reasoning_content")
        if reasoning_content:
            return str(reasoning_content)
        return ""

    def get_config(self, role: str) -> RoleLLMConfig:
        config = self._configs.get(role)
        if not config:
            raise ValueError(f"未知角色：{role}")

        if role in {"plaintiff", "defendant", "judge"} and not config.api_key:
            raise ValueError(f"角色 {role} 缺少 API Key，请检查 .env")
        return config

    async def stream_chat(
        self,
        role: str,
        system_prompt: str,
        messages: list[dict[str, str]],
    ) -> AsyncGenerator[str, None]:
        """调用模型并按 token 流式返回文本片段。"""
        config = self.get_config(role)
        client = AsyncOpenAI(api_key=config.api_key, base_url=config.base_url)

        stream = await client.chat.completions.create(
            model=config.model,
            messages=[{"role": "system", "content": system_prompt}] + messages,
            stream=True,
            temperature=config.temperature,
        )

        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if not delta:
                continue
            token = self._extract_token(delta)
            if token:
                yield token
