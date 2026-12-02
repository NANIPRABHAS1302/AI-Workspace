"""File upload, deterministic profiling, and AI narration endpoints."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

from config import get_settings
from db.store import get_store
from engines.analyze import analyze_document
from engines.ingest import IngestError, ingest_bytes

router = APIRouter(tags=["upload"])

VALID_WORKSPACES = {"student", "jobs", "business", "personal"}


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    workspace: str = Form("personal"),
) -> dict[str, Any]:
    settings = get_settings()
    ws = workspace.strip().lower()
    if ws not in VALID_WORKSPACES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid workspace '{workspace}'. Must be one of: {sorted(VALID_WORKSPACES)}.",
        )

    filename = file.filename or "untitled"
    content = await file.read()

    try:
        ingested = ingest_bytes(
            content,
            filename,
            max_size_bytes=settings.max_upload_size_bytes,
        )
    except IngestError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    file_id = str(uuid.uuid4())
    safe_name = f"{file_id}_{Path(filename).name}"
    stored_path = settings.uploads_dir / safe_name
    stored_path.write_bytes(content)

    analysis = analyze_document(ingested, workspace=ws, enable_ai=True)

    store = get_store()
    record = store.save_uploaded_file(
        file_id=file_id,
        workspace=ws,
        filename=ingested.filename,
        extension=ingested.extension,
        file_type=ingested.file_type,
        size_bytes=ingested.size_bytes,
        storage_path=str(stored_path),
        profile=analysis["profile"],
        kpi_cards=analysis["kpi_cards"],
        chart_series=analysis["chart_series"],
        sample_rows=analysis["sample_rows"],
        ai_summary=analysis["ai_summary"],
        ai_status=analysis["ai_status"],
        text_excerpt=analysis["text_excerpt"],
    )

    return {
        "file_id": record["file_id"],
        "workspace": record["workspace"],
        "filename": record["filename"],
        "extension": record["extension"],
        "file_type": record["file_type"],
        "size_bytes": record["size_bytes"],
        "profile": record["profile"],
        "kpi_cards": record["kpi_cards"],
        "chart_series": record["chart_series"],
        "sample_rows": record["sample_rows"],
        "ai_summary": record["ai_summary"],
        "ai_status": record["ai_status"],
        "created_at": record["created_at"],
    }


@router.get("/files")
def list_files(
    workspace: str | None = Query(default=None),
    limit: int = Query(default=15, ge=1, le=50),
) -> dict[str, Any]:
    store = get_store()
    ws = workspace.strip().lower() if workspace else None
    if ws and ws not in VALID_WORKSPACES:
        raise HTTPException(status_code=400, detail=f"Invalid workspace '{workspace}'.")
    items = store.list_uploaded_files(workspace=ws, limit=limit)
    return {"files": items, "count": len(items)}
