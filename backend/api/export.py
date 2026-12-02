"""Multi-format file export endpoint."""

from __future__ import annotations

import io
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from db.store import get_store
from engines.export import ExportError, export_report

router = APIRouter(tags=["export"])


class ExportRequest(BaseModel):
    format: Literal["csv", "xlsx", "json", "md", "docx", "pdf", "pptx"]
    title: str = Field(default="AI Workspace Report", max_length=160)
    workspace: Literal["student", "jobs", "business", "personal"] = "personal"
    file_id: str | None = None
    summary: str = ""
    kpi_cards: list[dict[str, Any]] = Field(default_factory=list)
    profile: dict[str, Any] = Field(default_factory=dict)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    chat_messages: list[dict[str, Any]] = Field(default_factory=list)


@router.post("/export")
def export_workspace_artifact(payload: ExportRequest) -> StreamingResponse:
    summary = payload.summary
    kpi_cards = payload.kpi_cards
    profile = payload.profile
    rows = payload.rows
    title = payload.title

    if payload.file_id:
        store = get_store()
        record = store.get_uploaded_file(payload.file_id)
        if not record:
            raise HTTPException(
                status_code=404,
                detail=f"Uploaded file '{payload.file_id}' not found.",
            )
        summary = summary or record["ai_summary"]
        kpi_cards = kpi_cards or record["kpi_cards"]
        profile = profile or record["profile"]
        rows = rows or record["sample_rows"]
        if title == "AI Workspace Report":
            title = f"{record['filename']} — {payload.workspace.title()} Report"

    try:
        data, media_type, filename = export_report(
            fmt=payload.format,
            title=title,
            workspace=payload.workspace,
            summary=summary,
            kpi_cards=kpi_cards,
            profile=profile,
            rows=rows,
            chat_messages=payload.chat_messages,
        )
    except ExportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return StreamingResponse(
        io.BytesIO(data),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Export-Filename": filename,
        },
    )
