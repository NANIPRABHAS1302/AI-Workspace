"""Health check endpoint."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from config import get_settings
from db.store import get_store
from engines.export import SUPPORTED_EXPORT_FORMATS
from engines.ingest import SUPPORTED_EXTENSIONS

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, object]:
    settings = get_settings()
    store = get_store()
    db_ok = store.ping()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": "ai-workspace-backend",
        "version": "0.1.0",
        "database": "sqlite_ok" if db_ok else "sqlite_error",
        "model": settings.gemini_model,
        "gemini_configured": settings.gemini_configured,
        "max_upload_size_mb": settings.max_upload_size_mb,
        "supported_upload_formats": sorted(SUPPORTED_EXTENSIONS),
        "supported_export_formats": sorted(SUPPORTED_EXPORT_FORMATS.keys()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
