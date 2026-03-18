from __future__ import annotations

import sqlite3
from typing import Any

import aiosqlite


class ExperienceMemory:
    """经验记忆库：管理角色经验的增删查。"""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def init_db(self) -> None:
        """初始化经验表。"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_experiences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    case_type TEXT NOT NULL,
                    lesson TEXT NOT NULL,
                    context TEXT,
                    success BOOLEAN DEFAULT TRUE,
                    confidence REAL DEFAULT 0.5,
                    source_trial_id TEXT,
                    used_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.commit()

    async def add_experience(
        self,
        role: str,
        case_type: str,
        lesson: str,
        context: str,
        success: bool,
        confidence: float,
        source_trial_id: str,
    ) -> int:
        """写入新经验。"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO agent_experiences
                (role, case_type, lesson, context, success, confidence, source_trial_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    role,
                    case_type,
                    lesson,
                    context,
                    int(success),
                    float(max(0.0, min(1.0, confidence))),
                    source_trial_id,
                ),
            )
            await db.commit()
            return int(cursor.lastrowid)

    async def retrieve(
        self,
        role: str,
        case_type: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """按案由检索经验，返回 top_k 条。"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT id, role, case_type, lesson, context, success, confidence,
                       source_trial_id, used_count, created_at
                FROM agent_experiences
                WHERE role = ? AND case_type = ?
                ORDER BY success DESC, confidence DESC, created_at DESC
                LIMIT ?
                """,
                (role, case_type, top_k),
            )
            rows = [dict(row) for row in await cursor.fetchall()]

            if rows:
                ids = [str(r["id"]) for r in rows]
                await db.execute(
                    f"UPDATE agent_experiences SET used_count = used_count + 1 WHERE id IN ({','.join(['?'] * len(ids))})",
                    ids,
                )
                await db.commit()

            return rows

    def retrieve_sync(
        self,
        role: str,
        case_type: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """同步检索接口：供同步上下文构建器使用。"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            cursor = conn.execute(
                """
                SELECT id, role, case_type, lesson, context, success, confidence,
                       source_trial_id, used_count, created_at
                FROM agent_experiences
                WHERE role = ? AND case_type = ?
                ORDER BY success DESC, confidence DESC, created_at DESC
                LIMIT ?
                """,
                (role, case_type, top_k),
            )
            rows = [dict(row) for row in cursor.fetchall()]
            if rows:
                ids = [str(r["id"]) for r in rows]
                conn.execute(
                    f"UPDATE agent_experiences SET used_count = used_count + 1 WHERE id IN ({','.join(['?'] * len(ids))})",
                    ids,
                )
                conn.commit()
            return rows
        finally:
            conn.close()

    async def list_experiences(self, role: str, case_type: str | None = None) -> list[dict[str, Any]]:
        """查看某角色经验库，可按案由过滤。"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if case_type:
                cursor = await db.execute(
                    """
                    SELECT id, role, case_type, lesson, context, success, confidence,
                           source_trial_id, used_count, created_at
                    FROM agent_experiences
                    WHERE role = ? AND case_type = ?
                    ORDER BY created_at DESC
                    """,
                    (role, case_type),
                )
            else:
                cursor = await db.execute(
                    """
                    SELECT id, role, case_type, lesson, context, success, confidence,
                           source_trial_id, used_count, created_at
                    FROM agent_experiences
                    WHERE role = ?
                    ORDER BY created_at DESC
                    """,
                    (role,),
                )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
