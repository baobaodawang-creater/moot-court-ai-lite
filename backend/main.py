from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

from api.config import router as config_router
from api.trial import agent_router, router as trial_router
from core.agent_memory import ExperienceMemory
from core.case_importer import CaseImporter
from core.context_builder import ContextBuilder
from core.llm_client import LLMClient
from core.replay_loader import ReplayLoader
from core.reflection import PostTrialReflector
from core.transcript import TranscriptStore

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")


def create_app() -> FastAPI:
    app = FastAPI(title="Moot Court AI Lite Backend", version="0.1.0")

    db_path = os.getenv("SQLITE_DB_PATH", "./data/trials.db")
    history_char_limit = int(os.getenv("HISTORY_CHAR_LIMIT", "6000"))
    db_path_resolved = str((BASE_DIR / db_path).resolve()) if db_path.startswith("./") else db_path

    transcript_store = TranscriptStore(db_path=db_path_resolved)
    experience_memory = ExperienceMemory(db_path=db_path_resolved)
    context_builder = ContextBuilder(
        prompts_dir=str(BASE_DIR / "prompts"),
        cases_dir=str(BASE_DIR / "cases"),
        history_char_limit=history_char_limit,
        experience_memory=experience_memory,
    )
    llm_client = LLMClient()
    case_importer = CaseImporter(base_dir=str(BASE_DIR))
    replay_loader = ReplayLoader(replays_dir=str(BASE_DIR / "data" / "replays"))
    reflector = PostTrialReflector(
        transcript_store=transcript_store,
        context_builder=context_builder,
        llm_client=llm_client,
        experience_memory=experience_memory,
        prompts_dir=str(BASE_DIR / "prompts"),
    )

    app.state.transcript_store = transcript_store
    app.state.experience_memory = experience_memory
    app.state.context_builder = context_builder
    app.state.llm_client = llm_client
    app.state.case_importer = case_importer
    app.state.replay_loader = replay_loader
    app.state.reflector = reflector

    @app.on_event("startup")
    async def on_startup() -> None:
        await transcript_store.init_db()
        await experience_memory.init_db()

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(trial_router)
    app.include_router(agent_router)
    app.include_router(config_router)
    return app


app = create_app()
