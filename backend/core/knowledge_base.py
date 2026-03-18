"""法律知识库接口（预留）。

后续将在此接入向量数据库（如 ChromaDB），用于检索民法典、司法解释、指导案例等法律知识，
并将检索结果注入庭审上下文，形成 RAG 增强能力。
"""

from __future__ import annotations


class KnowledgeBase:
    """法律知识检索抽象层。"""

    def search(self, query: str) -> list[str]:
        """按查询词检索法律知识片段，当前为占位实现。"""
        _ = query
        return []
