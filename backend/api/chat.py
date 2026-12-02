"""Workspace-aware chat endpoint with optional uploaded-file context."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from db.store import get_store
from services.llm import generate_workspace_chat

router = APIRouter(tags=["chat"])


class ChatMessageInput(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    workspace: Literal["student", "jobs", "business", "personal"] = "personal"
    message: str = Field(..., min_length=1, max_length=12000)
    file_id: str | None = None
    session_id: str | None = None
    history: list[ChatMessageInput] = Field(default_factory=list)


@router.post("/chat")
def workspace_chat(payload: ChatRequest) -> dict[str, Any]:
    store = get_store()
    session_id = (payload.session_id or "").strip() or str(uuid.uuid4())

    file_context: dict[str, Any] | None = None
    if payload.file_id:
        file_context = store.get_uploaded_file(payload.file_id)
        if not file_context:
            raise HTTPException(
                status_code=404,
                detail=f"Uploaded file '{payload.file_id}' not found.",
            )

    history_dicts = [m.model_dump() for m in payload.history]
    if not history_dicts:
        stored = store.get_chat_history(session_id, limit=10)
        history_dicts = [
            {"role": row["role"], "content": row["content"]} for row in stored
        ]

    store.save_chat_message(
        session_id=session_id,
        workspace=payload.workspace,
        role="user",
        content=payload.message,
        file_id=payload.file_id,
    )

    reply, ai_status, model_name = generate_workspace_chat(
        workspace=payload.workspace,
        message=payload.message,
        file_context=file_context,
        history=history_dicts,
    )

    store.save_chat_message(
        session_id=session_id,
        workspace=payload.workspace,
        role="assistant",
        content=reply,
        file_id=payload.file_id,
    )

    return {
        "session_id": session_id,
        "workspace": payload.workspace,
        "file_id": payload.file_id,
        "file_name": file_context["filename"] if file_context else None,
        "reply": reply,
        "ai_status": ai_status,
        "model": model_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
