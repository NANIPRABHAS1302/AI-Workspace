"""Thread-safe SQLite metadata and Student Progress store."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from config import get_settings


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SQLiteStore:
    """Lightweight SQLite store for file metadata, chat history, and student mastery."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or get_settings().database_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS uploaded_files (
                    id TEXT PRIMARY KEY,
                    workspace TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    storage_path TEXT NOT NULL,
                    profile_json TEXT NOT NULL,
                    kpi_cards_json TEXT NOT NULL,
                    chart_series_json TEXT NOT NULL,
                    sample_rows_json TEXT NOT NULL,
                    ai_summary TEXT NOT NULL,
                    ai_status TEXT NOT NULL,
                    text_excerpt TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    workspace TEXT NOT NULL,
                    file_id TEXT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS student_progress (
                    id TEXT PRIMARY KEY,
                    topic TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    category TEXT NOT NULL DEFAULT 'General',
                    mastery_level TEXT NOT NULL CHECK(mastery_level IN ('Beginner', 'Intermediate', 'Advanced')),
                    confidence_score INTEGER NOT NULL DEFAULT 50,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    def ping(self) -> bool:
        with self._connect() as conn:
            row = conn.execute("SELECT 1 AS ok").fetchone()
            return bool(row and row["ok"] == 1)

    # ------------------------------------------------------------------
    # Uploaded files
    # ------------------------------------------------------------------
    def save_uploaded_file(
        self,
        *,
        file_id: str,
        workspace: str,
        filename: str,
        extension: str,
        file_type: str,
        size_bytes: int,
        storage_path: str,
        profile: dict[str, Any],
        kpi_cards: list[dict[str, Any]],
        chart_series: list[dict[str, Any]],
        sample_rows: list[dict[str, Any]],
        ai_summary: str,
        ai_status: str,
        text_excerpt: str,
    ) -> dict[str, Any]:
        now = _utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO uploaded_files (
                    id, workspace, filename, extension, file_type, size_bytes,
                    storage_path, profile_json, kpi_cards_json, chart_series_json,
                    sample_rows_json, ai_summary, ai_status, text_excerpt, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    file_id,
                    workspace,
                    filename,
                    extension,
                    file_type,
                    size_bytes,
                    storage_path,
                    json.dumps(profile, default=str),
                    json.dumps(kpi_cards, default=str),
                    json.dumps(chart_series, default=str),
                    json.dumps(sample_rows, default=str),
                    ai_summary,
                    ai_status,
                    text_excerpt,
                    now,
                ),
            )
        return self.get_uploaded_file(file_id)  # type: ignore[return-value]

    def get_uploaded_file(self, file_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM uploaded_files WHERE id = ?", (file_id,)
            ).fetchone()
        if not row:
            return None
        return self._deserialize_file_row(row)

    def list_uploaded_files(
        self, workspace: str | None = None, limit: int = 20
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if workspace:
                rows = conn.execute(
                    """
                    SELECT * FROM uploaded_files
                    WHERE workspace = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (workspace, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM uploaded_files
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        return [self._deserialize_file_row(row) for row in rows]

    @staticmethod
    def _deserialize_file_row(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "file_id": row["id"],
            "workspace": row["workspace"],
            "filename": row["filename"],
            "extension": row["extension"],
            "file_type": row["file_type"],
            "size_bytes": row["size_bytes"],
            "storage_path": row["storage_path"],
            "profile": json.loads(row["profile_json"]),
            "kpi_cards": json.loads(row["kpi_cards_json"]),
            "chart_series": json.loads(row["chart_series_json"]),
            "sample_rows": json.loads(row["sample_rows_json"]),
            "ai_summary": row["ai_summary"],
            "ai_status": row["ai_status"],
            "text_excerpt": row["text_excerpt"],
            "created_at": row["created_at"],
        }

    # ------------------------------------------------------------------
    # Chat messages
    # ------------------------------------------------------------------
    def save_chat_message(
        self,
        *,
        session_id: str,
        workspace: str,
        role: str,
        content: str,
        file_id: str | None = None,
    ) -> dict[str, Any]:
        msg_id = str(uuid.uuid4())
        now = _utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chat_messages (id, session_id, workspace, file_id, role, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (msg_id, session_id, workspace, file_id, role, content, now),
            )
        return {
            "id": msg_id,
            "session_id": session_id,
            "workspace": workspace,
            "file_id": file_id,
            "role": role,
            "content": content,
            "created_at": now,
        }

    def get_chat_history(self, session_id: str, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM chat_messages
                WHERE session_id = ?
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------
    # Student progress (Beginner / Intermediate / Advanced)
    # ------------------------------------------------------------------
    def list_student_progress(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM student_progress
                ORDER BY updated_at DESC, topic ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def upsert_student_progress(
        self,
        *,
        topic: str,
        category: str,
        mastery_level: str,
        confidence_score: int,
        notes: str = "",
    ) -> dict[str, Any]:
        clean_topic = topic.strip()
        clean_category = category.strip() or "General"
        clamped_score = max(0, min(100, int(confidence_score)))
        now = _utc_now_iso()

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM student_progress WHERE topic = ? COLLATE NOCASE",
                (clean_topic,),
            ).fetchone()

            if existing:
                topic_id = existing["id"]
                conn.execute(
                    """
                    UPDATE student_progress
                    SET topic = ?, category = ?, mastery_level = ?,
                        confidence_score = ?, notes = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        clean_topic,
                        clean_category,
                        mastery_level,
                        clamped_score,
                        notes.strip(),
                        now,
                        topic_id,
                    ),
                )
            else:
                topic_id = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO student_progress (
                        id, topic, category, mastery_level, confidence_score,
                        notes, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        topic_id,
                        clean_topic,
                        clean_category,
                        mastery_level,
                        clamped_score,
                        notes.strip(),
                        now,
                        now,
                    ),
                )

            row = conn.execute(
                "SELECT * FROM student_progress WHERE id = ?", (topic_id,)
            ).fetchone()
        return dict(row)

    def delete_student_progress(self, topic_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM student_progress WHERE id = ?", (topic_id,)
            )
            return cursor.rowcount > 0


def get_store() -> SQLiteStore:
    return SQLiteStore(get_settings().database_path)
