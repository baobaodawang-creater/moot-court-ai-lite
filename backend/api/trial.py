from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.responses import FileResponse, JSONResponse, StreamingResponse

from core.docx_exporter import TrialDocxExporter
from core.pdf_exporter import TrialPdfExporter
from core.state_machine import TrialFSM, TrialStage

router = APIRouter(prefix="/api/trial", tags=["trial"])
agent_router = APIRouter(prefix="/api/agent", tags=["agent"])


class CreateTrialRequest(BaseModel):
    case_name: str = Field(..., description="案件目录名")
    evidence_rounds: int = Field(2, ge=1, le=10, description="举证质证轮数")
    mode: str = Field("live", description="庭审模式：live/replay")
    demo_id: str | None = Field(None, description="replay 模式下的演示数据 ID")


class HumanInputRequest(BaseModel):
    content: str = Field(..., min_length=1, description="人工输入内容")
    role: str = Field("human", description="输入角色")


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _normalize_mode(raw_mode: str | None) -> str:
    value = (raw_mode or "live").strip().lower()
    return value if value in {"live", "replay"} else "live"


def _role_label(role: str) -> str:
    mapping = {
        "judge": "审判长",
        "plaintiff": "原告代理人",
        "defendant": "被告代理人",
        "human": "当事人",
    }
    return mapping.get(role, role)


def _coerce_token_chunks(chunks: object, full_text: str) -> list[str]:
    if isinstance(chunks, list):
        values = [str(item) for item in chunks if str(item)]
        if values:
            return values
    return [full_text] if full_text else []


@router.post("/create")
async def create_trial(payload: CreateTrialRequest, request: Request) -> JSONResponse:
    context_builder = request.app.state.context_builder
    transcript_store = request.app.state.transcript_store

    case_names = context_builder.list_cases()
    if payload.case_name not in case_names:
        raise HTTPException(status_code=404, detail=f"案件不存在：{payload.case_name}")

    raw_mode = payload.mode.strip().lower()
    if raw_mode not in {"live", "replay"}:
        raise HTTPException(status_code=400, detail="mode 必须是 live 或 replay")
    mode = _normalize_mode(raw_mode)

    demo_id = (payload.demo_id or "").strip() or None
    evidence_rounds = payload.evidence_rounds

    if mode == "replay":
        if not demo_id:
            raise HTTPException(status_code=400, detail="replay 模式必须提供 demo_id")

        replay_loader = request.app.state.replay_loader
        try:
            replay_loader.load_demo(demo_id)
            evidence_rounds = replay_loader.get_evidence_rounds(demo_id, fallback=payload.evidence_rounds)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"replay 配置无效：{exc}") from exc

    fsm = TrialFSM(evidence_rounds=evidence_rounds)
    trial_id = str(uuid.uuid4())

    config = {
        "evidence_rounds": evidence_rounds,
        "mode": mode,
    }
    if mode == "replay":
        config["demo_id"] = demo_id

    await transcript_store.create_trial(
        trial_id=trial_id,
        case_name=payload.case_name,
        status=fsm.current_stage,
        config=config,
    )

    return JSONResponse(
        {
            "trial_id": trial_id,
            "status": fsm.current_stage,
            "stage_info": fsm.get_stage_info().__dict__,
            "mode": mode,
            "demo_id": demo_id,
        }
    )


@router.get("/{trial_id}/status")
async def get_status(trial_id: str, request: Request) -> JSONResponse:
    transcript_store = request.app.state.transcript_store
    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")

    mode = _normalize_mode(trial["config"].get("mode", "live"))
    evidence_rounds = int(trial["config"].get("evidence_rounds", 2))
    fsm = TrialFSM(evidence_rounds=evidence_rounds, current_stage=trial["status"])

    return JSONResponse(
        {
            "trial_id": trial_id,
            "case_name": trial["case_name"],
            "stage": fsm.current_stage,
            "role": fsm.get_current_role(),
            "label": fsm.get_stage_label(),
            "progress": fsm.get_progress(),
            "finished": fsm.is_finished(),
            "mode": mode,
            "demo_id": trial["config"].get("demo_id"),
        }
    )


@router.get("/{trial_id}/transcript")
async def get_transcript(trial_id: str, request: Request) -> JSONResponse:
    transcript_store = request.app.state.transcript_store
    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")

    utterances = await transcript_store.get_utterances(trial_id)
    return JSONResponse(utterances)


@router.get("/{trial_id}/reflections")
async def get_reflections(trial_id: str, request: Request) -> JSONResponse:
    transcript_store = request.app.state.transcript_store
    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")

    reflections = await transcript_store.get_trial_reflections(trial_id)
    return JSONResponse(reflections)


@router.post("/{trial_id}/human_input")
async def human_input(trial_id: str, payload: HumanInputRequest, request: Request) -> JSONResponse:
    transcript_store = request.app.state.transcript_store
    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")

    await transcript_store.add_utterance(
        trial_id=trial_id,
        stage=trial["status"],
        role=payload.role,
        content=payload.content,
        token_count=len(payload.content),
    )
    return JSONResponse({"ok": True})


@router.get("/{trial_id}/next")
async def next_step(trial_id: str, request: Request) -> StreamingResponse:
    transcript_store = request.app.state.transcript_store
    context_builder = request.app.state.context_builder
    llm_client = request.app.state.llm_client

    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")

    mode = _normalize_mode(trial["config"].get("mode", "live"))
    demo_id = trial["config"].get("demo_id")
    evidence_rounds = int(trial["config"].get("evidence_rounds", 2))
    fsm = TrialFSM(evidence_rounds=evidence_rounds, current_stage=trial["status"])

    if fsm.current_stage == TrialStage.FINISHED.value:

        async def finished_stream():
            yield _sse("done", {"token_count": 0, "next_stage": TrialStage.FINISHED.value, "next_role": "system"})

        return StreamingResponse(finished_stream(), media_type="text/event-stream")

    stage = fsm.current_stage
    role = fsm.get_current_role()

    if mode == "replay":
        if not demo_id:
            raise HTTPException(status_code=400, detail="当前 replay 庭审缺少 demo_id 配置")

        replay_loader = request.app.state.replay_loader

        try:
            stage_payload = replay_loader.get_stage_payload(demo_id=demo_id, stage=stage)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"读取 replay 阶段失败：{exc}") from exc

        stage_role = str(stage_payload.get("role") or role)
        stage_label = str(stage_payload.get("label") or fsm.get_stage_label(stage))
        full_text = str(stage_payload.get("full_text") or "")
        token_chunks = _coerce_token_chunks(stage_payload.get("token_chunks"), full_text)

        async def replay_stream() -> str:
            yield _sse(
                "stage_info",
                {
                    "stage": stage,
                    "role": stage_role,
                    "label": stage_label,
                },
            )

            token_count = 0
            for token in token_chunks:
                token_count += len(token)
                yield _sse("token", {"content": token})

            content = full_text.strip() or "".join(token_chunks).strip()
            if content:
                await transcript_store.add_utterance(
                    trial_id=trial_id,
                    stage=stage,
                    role=stage_role,
                    content=content,
                    token_count=token_count or len(content),
                )

            next_stage = fsm.advance()
            await transcript_store.update_trial_status(trial_id, next_stage)

            yield _sse(
                "done",
                {
                    "token_count": token_count,
                    "next_stage": next_stage,
                    "next_role": fsm.get_current_role() if next_stage != TrialStage.FINISHED.value else "system",
                },
            )

        return StreamingResponse(
            replay_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    transcript = await transcript_store.get_utterances(trial_id)
    system_prompt, messages = context_builder.build_messages(
        stage=stage,
        role=role,
        case_name=trial["case_name"],
        transcript=transcript,
    )

    async def stream() -> str:
        yield _sse(
            "stage_info",
            {
                "stage": stage,
                "role": role,
                "label": fsm.get_stage_label(stage),
            },
        )

        chunks: list[str] = []
        token_count = 0

        try:
            async for token in llm_client.stream_chat(role=role, system_prompt=system_prompt, messages=messages):
                chunks.append(token)
                token_count += len(token)
                yield _sse("token", {"content": token})
        except Exception as exc:  # noqa: BLE001
            yield _sse("error", {"message": f"模型调用失败：{exc}"})
            return

        content = "".join(chunks).strip()
        await transcript_store.add_utterance(
            trial_id=trial_id,
            stage=stage,
            role=role,
            content=content,
            token_count=token_count,
        )

        next_stage = fsm.advance()
        await transcript_store.update_trial_status(trial_id, next_stage)
        if next_stage == TrialStage.FINISHED.value:
            reflector = request.app.state.reflector
            reflector.schedule_reflection(trial_id)

        yield _sse(
            "done",
            {
                "token_count": token_count,
                "next_stage": next_stage,
                "next_role": fsm.get_current_role() if next_stage != TrialStage.FINISHED.value else "system",
            },
        )

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{trial_id}/export")
async def export_transcript(trial_id: str, request: Request, format: str = "pdf") -> FileResponse:
    transcript_store = request.app.state.transcript_store
    context_builder = request.app.state.context_builder

    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")
    if trial["status"] != TrialStage.FINISHED.value:
        raise HTTPException(status_code=400, detail="庭审未结束，暂不可导出笔录")

    utterances = await transcript_store.get_utterances(trial_id)
    if not utterances:
        raise HTTPException(status_code=400, detail="当前庭审没有可导出的发言记录")

    case_data = context_builder.load_case(trial["case_name"])
    export_dir = Path(__file__).resolve().parents[1] / "data" / "exports"

    def extract_case_number(case_info: str) -> str:
        import re
        match = re.search(r"(?:^|\n)\s*[-*]?\s*案号[:：]\s*(.+)", case_info)
        if match:
            case_num = match.group(1).strip()
            case_num = re.sub(r"^模拟", "", case_num)
            return case_num
        return "（2026）模拟法初字第001号"

    case_number = extract_case_number(case_data.case_info)

    if format.lower() == "docx":
        exporter = TrialDocxExporter()
        output_path = export_dir / f"{case_number}_判决书.docx"
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{case_number}_判决书.docx"
    else:
        exporter = TrialPdfExporter()
        output_path = export_dir / f"{case_number}_判决书.pdf"
        media_type = "application/pdf"
        filename = f"{case_number}_判决书.pdf"

    exporter.export(
        output_path=str(output_path),
        trial_id=trial_id,
        case_name=trial["case_name"],
        case_info=case_data.case_info,
        utterances=utterances,
    )

    return FileResponse(
        path=str(output_path),
        media_type=media_type,
        filename=filename,
    )


@router.get("/{trial_id}/risk_report")
async def risk_report(trial_id: str, request: Request) -> StreamingResponse:
    transcript_store = request.app.state.transcript_store
    context_builder = request.app.state.context_builder
    llm_client = request.app.state.llm_client

    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")
    if trial["status"] != TrialStage.FINISHED.value:
        raise HTTPException(status_code=400, detail="庭审未结束，暂不可生成风险推演报告")

    mode = _normalize_mode(trial["config"].get("mode", "live"))
    demo_id = trial["config"].get("demo_id")

    utterances = await transcript_store.get_utterances(trial_id)
    if not utterances:
        raise HTTPException(status_code=400, detail="当前庭审无可用记录，无法生成报告")

    if mode == "replay":
        if not demo_id:
            raise HTTPException(status_code=400, detail="当前 replay 庭审缺少 demo_id 配置")

        replay_loader = request.app.state.replay_loader
        try:
            payload = replay_loader.get_risk_report_payload(demo_id)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"读取 replay 风险报告失败：{exc}") from exc

        stage = str(payload.get("stage") or "RISK_REPORT")
        role = str(payload.get("role") or "judge")
        label = str(payload.get("label") or "诉讼风险推演报告")
        full_text = str(payload.get("content") or "")
        token_chunks = _coerce_token_chunks(payload.get("token_chunks"), full_text)

        async def replay_stream() -> str:
            yield _sse("stage_info", {"stage": stage, "role": role, "label": label})

            token_count = 0
            for token in token_chunks:
                token_count += len(token)
                yield _sse("token", {"content": token})

            content = full_text.strip() or "".join(token_chunks).strip()
            if content:
                await transcript_store.add_utterance(
                    trial_id=trial_id,
                    stage=stage,
                    role=role,
                    content=content,
                    token_count=token_count or len(content),
                )

            yield _sse("done", {"token_count": token_count or len(content)})

        return StreamingResponse(
            replay_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    case_data = context_builder.load_case(trial["case_name"])
    transcript_text = "\n".join(
        [
            f"[{item['stage']}] 【{_role_label(item['role'])}】：{item['content']}"
            for item in utterances
        ]
    )

    system_prompt = """
你是资深民商事审判法官，请基于完整庭审记录生成《诉讼风险推演报告》。

请严格按以下结构输出（标题必须完整保留）：
【案件基本情况概述】
【争议焦点分析】
【证据强弱评估】
【原告胜诉概率评估】
【被告抗辩有效性评估】
【判决预测】
【双方诉讼策略建议】

写作要求：
1. 使用中文，语言专业、严谨、客观，适当使用法律术语；
2. 概率评估必须给出明确百分比，并说明核心依据；
3. 证据强弱评估必须结合真实性、合法性、关联性三性进行判断；
4. 策略建议分别针对原告与被告，具有可执行性；
5. 不得编造庭审记录之外的事实。
""".strip()

    messages = [
        {
            "role": "user",
            "content": (
                f"【案件名称】\n{trial['case_name']}\n\n"
                f"【案件基础信息】\n{case_data.case_info}\n\n"
                f"【完整庭审记录】\n{transcript_text}"
            ),
        }
    ]

    async def stream() -> str:
        yield _sse(
            "stage_info",
            {"stage": "RISK_REPORT", "role": "judge", "label": "诉讼风险推演报告"},
        )

        chunks: list[str] = []
        token_count = 0

        try:
            async for token in llm_client.stream_chat(
                role="judge",
                system_prompt=system_prompt,
                messages=messages,
            ):
                chunks.append(token)
                token_count += len(token)
                yield _sse("token", {"content": token})
        except Exception as exc:  # noqa: BLE001
            yield _sse("error", {"message": f"风险报告生成失败：{exc}"})
            return

        content = "".join(chunks).strip()
        await transcript_store.add_utterance(
            trial_id=trial_id,
            stage="RISK_REPORT",
            role="judge",
            content=content,
            token_count=token_count,
        )
        yield _sse("done", {"token_count": token_count})

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{trial_id}/analytics")
async def get_analytics(trial_id: str, request: Request) -> JSONResponse:
    transcript_store = request.app.state.transcript_store
    trial = await transcript_store.get_trial(trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="庭审不存在")

    utterances = await transcript_store.get_utterances(trial_id)
    if not utterances:
        return JSONResponse({
            "trial_id": trial_id,
            "role_stats": [],
            "stage_stats": [],
            "total_duration_seconds": 0,
            "total_utterances": 0,
            "total_chars": 0,
            "total_tokens": 0,
        })

    # --- 角色统计 ---
    role_map: dict[str, dict] = {}
    for u in utterances:
        role = u["role"]
        if role not in role_map:
            role_map[role] = {"role": role, "label": _role_label(role), "count": 0, "chars": 0, "tokens": 0}
        role_map[role]["count"] += 1
        role_map[role]["chars"] += len(u.get("content") or "")
        role_map[role]["tokens"] += u.get("token_count") or 0

    # --- 阶段统计 ---
    evidence_rounds = int(trial["config"].get("evidence_rounds", 2))
    fsm = TrialFSM(evidence_rounds=evidence_rounds, current_stage=trial["status"])

    stage_map: dict[str, dict] = {}
    for u in utterances:
        stage = u["stage"]
        if stage not in stage_map:
            stage_map[stage] = {
                "stage": stage,
                "label": fsm.get_stage_label(stage),
                "utterances": 0,
                "chars": 0,
                "tokens": 0,
            }
        stage_map[stage]["utterances"] += 1
        stage_map[stage]["chars"] += len(u.get("content") or "")
        stage_map[stage]["tokens"] += u.get("token_count") or 0

    # --- 总耗时（首条到末条 utterance 的时间差） ---
    total_duration = 0.0
    if len(utterances) >= 2:
        fmt = "%Y-%m-%d %H:%M:%S"
        try:
            t_first = datetime.strptime(utterances[0]["created_at"][:19], fmt)
            t_last = datetime.strptime(utterances[-1]["created_at"][:19], fmt)
            total_duration = max((t_last - t_first).total_seconds(), 0)
        except (ValueError, TypeError):
            total_duration = 0.0

    total_chars = sum(r["chars"] for r in role_map.values())
    total_tokens = sum(r["tokens"] for r in role_map.values())

    return JSONResponse({
        "trial_id": trial_id,
        "role_stats": list(role_map.values()),
        "stage_stats": list(stage_map.values()),
        "total_duration_seconds": total_duration,
        "total_utterances": len(utterances),
        "total_chars": total_chars,
        "total_tokens": total_tokens,
    })


@agent_router.get("/{role}/experiences")
async def get_agent_experiences(role: str, request: Request, case_type: str | None = None) -> JSONResponse:
    if role not in {"plaintiff", "defendant", "judge"}:
        raise HTTPException(status_code=400, detail="角色必须是 plaintiff / defendant / judge")

    experience_memory = request.app.state.experience_memory
    rows = await experience_memory.list_experiences(role=role, case_type=case_type)
    return JSONResponse(rows)
