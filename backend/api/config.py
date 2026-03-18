from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from starlette.responses import JSONResponse

router = APIRouter(prefix="/api", tags=["config"])


@router.get("/cases")
async def list_cases(request: Request) -> JSONResponse:
    context_builder = request.app.state.context_builder
    return JSONResponse(context_builder.list_cases())


@router.get("/cases/{case_name}")
async def get_case_detail(case_name: str, request: Request) -> JSONResponse:
    context_builder = request.app.state.context_builder
    case_names = context_builder.list_cases()
    if case_name not in case_names:
        raise HTTPException(status_code=404, detail=f"案件不存在：{case_name}")

    case_data = context_builder.load_case(case_name)
    return JSONResponse(
        {
            "case_name": case_data.case_name,
            "case_info": case_data.case_info,
            "plaintiff_facts": case_data.plaintiff_facts,
            "defendant_facts": case_data.defendant_facts,
            "legal_references": case_data.legal_references,
            "plaintiff_evidence": case_data.plaintiff_evidence,
            "defendant_evidence": case_data.defendant_evidence,
        }
    )


@router.post("/cases/import")
async def import_case_files(
    request: Request,
    files: list[UploadFile] = File(...),
) -> JSONResponse:
    importer = request.app.state.case_importer
    if not files:
        raise HTTPException(status_code=400, detail="请至少上传一个文件")

    try:
        result = await importer.import_case(files)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"案卷导入失败：{exc}") from exc

    return JSONResponse(
        {
            "ok": True,
            "case_name": result["case_name"],
            "summary": result["summary"],
            "files": result["files"],
        }
    )


@router.get("/config")
async def get_config(request: Request) -> JSONResponse:
    llm_client = request.app.state.llm_client
    return JSONResponse(
        {
            "roles_config": {
                role: {
                    "base_url": cfg.base_url,
                    "model": cfg.model,
                    "temperature": cfg.temperature,
                }
                for role, cfg in llm_client._configs.items()
            }
        }
    )


@router.get("/replays")
async def list_replays(request: Request) -> JSONResponse:
    replay_loader = request.app.state.replay_loader
    return JSONResponse(replay_loader.list_demos())
