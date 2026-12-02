"""SQLite-backed Student Progress API (Beginner / Intermediate / Advanced)."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from db.store import get_store

router = APIRouter(prefix="/student", tags=["student"])


class StudentProgressInput(BaseModel):
    topic: str = Field(..., min_length=1, max_length=120)
    category: str = Field(default="General", max_length=80)
    mastery_level: Literal["Beginner", "Intermediate", "Advanced"]
    confidence_score: int = Field(default=50, ge=0, le=100)
    notes: str = Field(default="", max_length=1000)


def _build_summary(items: list[dict[str, Any]]) -> dict[str, Any]:
    counts = {"Beginner": 0, "Intermediate": 0, "Advanced": 0}
    for item in items:
        lvl = item.get("mastery_level", "Beginner")
        if lvl in counts:
            counts[lvl] += 1
    avg_confidence = (
        round(sum(int(i.get("confidence_score", 0)) for i in items) / len(items), 1)
        if items
        else 0.0
    )
    return {
        "total_topics": len(items),
        "counts": counts,
        "average_confidence": avg_confidence,
    }


@router.get("/progress")
def get_student_progress() -> dict[str, Any]:
    store = get_store()
    items = store.list_student_progress()
    return {
        "items": items,
        "summary": _build_summary(items),
    }


@router.post("/progress")
def upsert_student_progress(payload: StudentProgressInput) -> dict[str, Any]:
    store = get_store()
    saved = store.upsert_student_progress(
        topic=payload.topic,
        category=payload.category,
        mastery_level=payload.mastery_level,
        confidence_score=payload.confidence_score,
        notes=payload.notes,
    )
    items = store.list_student_progress()
    return {
        "item": saved,
        "items": items,
        "summary": _build_summary(items),
    }


@router.delete("/progress/{topic_id}")
def delete_student_progress(topic_id: str) -> dict[str, Any]:
    store = get_store()
    deleted = store.delete_student_progress(topic_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Topic not found.")
    items = store.list_student_progress()
    return {
        "deleted": True,
        "items": items,
        "summary": _build_summary(items),
    }
