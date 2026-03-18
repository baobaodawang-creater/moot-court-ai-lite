from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import aiosqlite


class TranscriptStore:
    """庭审记录存储层（SQLite）。"""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def init_db(self) -> None:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS trials (
                    id TEXT PRIMARY KEY,
                    case_name TEXT,
                    status TEXT,
                    config TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS utterances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trial_id TEXT REFERENCES trials(id),
                    stage TEXT,
                    role TEXT,
                    content TEXT,
                    token_count INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS trial_reflections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trial_id TEXT REFERENCES trials(id),
                    role TEXT,
                    content TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.commit()

    async def create_trial(self, trial_id: str, case_name: str, status: str, config: dict[str, Any]) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO trials (id, case_name, status, config)
                VALUES (?, ?, ?, ?)
                """,
                (trial_id, case_name, status, json.dumps(config, ensure_ascii=False)),
            )
            await db.commit()

    async def get_trial(self, trial_id: str) -> dict[str, Any] | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM trials WHERE id = ?", (trial_id,))
            row = await cursor.fetchone()
            if not row:
                return None
            data = dict(row)
            data["config"] = json.loads(data["config"] or "{}")
            return data

    async def update_trial_status(self, trial_id: str, status: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE trials
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, trial_id),
            )
            await db.commit()

    async def add_utterance(
        self,
        trial_id: str,
        stage: str,
        role: str,
        content: str,
        token_count: int,
    ) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO utterances (trial_id, stage, role, content, token_count)
                VALUES (?, ?, ?, ?, ?)
                """,
                (trial_id, stage, role, content, token_count),
            )
            await db.execute(
                """
                UPDATE trials
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (trial_id,),
            )
            await db.commit()

    async def get_utterances(self, trial_id: str) -> list[dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT id, trial_id, stage, role, content, token_count, created_at
                FROM utterances
                WHERE trial_id = ?
                ORDER BY id ASC
                """,
                (trial_id,),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def add_trial_reflection(self, trial_id: str, role: str, content: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO trial_reflections (trial_id, role, content)
                VALUES (?, ?, ?)
                """,
                (trial_id, role, content),
            )
            await db.commit()

    async def has_trial_reflection(self, trial_id: str, role: str) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                SELECT 1
                FROM trial_reflections
                WHERE trial_id = ? AND role = ?
                LIMIT 1
                """,
                (trial_id, role),
            )
            row = await cursor.fetchone()
            return row is not None

    async def get_trial_reflections(self, trial_id: str) -> list[dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT id, trial_id, role, content, created_at
                FROM trial_reflections
                WHERE trial_id = ?
                ORDER BY id ASC
                """,
                (trial_id,),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
