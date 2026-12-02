"""FastAPI application entrypoint for AI Workspace v0.1."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import chat, export, health, student, upload
from config import get_settings
from db.store import get_store


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Ensure storage directories and SQLite tables exist at startup
    get_settings()
    get_store()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AI Workspace API",
        version="0.1.0",
        description="Deterministic analytics + Gemini 3.5 Flash Lite backend for multi-workspace AI app.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition", "X-Export-Filename"],
    )

    app.include_router(health.router, prefix="/api")
    app.include_router(upload.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")
    app.include_router(export.router, prefix="/api")
    app.include_router(student.router, prefix="/api")

    return app


app = create_app()
