"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

# Load .env from backend/ if present (does not overwrite existing env vars)
load_dotenv(BACKEND_DIR / ".env")


def _resolve_path(raw: str, base: Path) -> Path:
    path = Path(raw)
    if path.is_absolute():
        return path
    return (base / path).resolve()


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str
    cors_origins: list[str]
    max_upload_size_mb: int
    max_upload_size_bytes: int
    storage_dir: Path
    uploads_dir: Path
    exports_dir: Path
    database_path: Path

    @property
    def gemini_configured(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key) and key != "your_gemini_api_key_here"


def get_settings() -> Settings:
    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    cors_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

    max_mb = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
    storage_dir = _resolve_path(os.getenv("STORAGE_DIR", "../storage"), BACKEND_DIR)
    uploads_dir = storage_dir / "uploads"
    exports_dir = storage_dir / "exports"
    database_path = _resolve_path(os.getenv("DATABASE_PATH", str(storage_dir / "workspace.db")), BACKEND_DIR)

    uploads_dir.mkdir(parents=True, exist_ok=True)
    exports_dir.mkdir(parents=True, exist_ok=True)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    return Settings(
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        cors_origins=cors_origins,
        max_upload_size_mb=max_mb,
        max_upload_size_bytes=max_mb * 1024 * 1024,
        storage_dir=storage_dir,
        uploads_dir=uploads_dir,
        exports_dir=exports_dir,
        database_path=database_path,
    )
