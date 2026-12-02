"""End-to-end FastAPI route integration tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from main import create_app


def _client() -> TestClient:
    return TestClient(create_app())


def test_health_endpoint() -> None:
    client = _client()
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"
    assert body["model"] == "gemini-3.5-flash-lite"
    assert ".csv" in body["supported_upload_formats"]
    assert "pptx" in body["supported_export_formats"]


def test_upload_chat_and_export_flow() -> None:
    client = _client()

    csv_content = b"department,spend,headcount\nEngineering,120000,12\nDesign,45000,5\nEngineering,80000,8\n"
    up_res = client.post(
        "/api/upload",
        data={"workspace": "business"},
        files={"file": ("quarterly_spend.csv", csv_content, "text/csv")},
    )
    assert up_res.status_code == 200
    up_data = up_res.json()
    file_id = up_data["file_id"]
    assert up_data["file_type"] == "tabular"
    assert up_data["profile"]["row_count"] == 3
    assert up_data["profile"]["numeric_summary"]["spend"]["sum"] == 245000.0
    assert len(up_data["kpi_cards"]) >= 4
    assert len(up_data["chart_series"]) >= 1

    # Chat with uploaded file context
    chat_res = client.post(
        "/api/chat",
        json={
            "workspace": "business",
            "message": "What stands out in our spend dataset?",
            "file_id": file_id,
        },
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["file_id"] == file_id
    assert chat_data["file_name"] == "quarterly_spend.csv"
    assert len(chat_data["reply"]) > 20

    # Export in multiple formats referencing file_id
    for fmt in ("csv", "xlsx", "json", "md", "docx", "pdf", "pptx"):
        exp_res = client.post(
            "/api/export",
            json={
                "format": fmt,
                "workspace": "business",
                "file_id": file_id,
                "chat_messages": [
                    {"role": "user", "content": "What stands out?"},
                    {"role": "assistant", "content": chat_data["reply"]},
                ],
            },
        )
        assert exp_res.status_code == 200, f"Export failed for {fmt}"
        assert len(exp_res.content) > 20
        assert f".{fmt}" in exp_res.headers.get("content-disposition", "")


def test_student_progress_sqlite_crud() -> None:
    client = _client()

    # Initially empty
    res0 = client.get("/api/student/progress")
    assert res0.status_code == 200
    assert res0.json()["summary"]["total_topics"] == 0

    # Create Beginner topic
    res1 = client.post(
        "/api/student/progress",
        json={
            "topic": "Linear Algebra",
            "category": "Mathematics",
            "mastery_level": "Beginner",
            "confidence_score": 35,
            "notes": "Reviewing eigenvalues and SVD.",
        },
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["item"]["mastery_level"] == "Beginner"
    assert body1["summary"]["counts"]["Beginner"] == 1
    topic_id = body1["item"]["id"]

    # Upgrade same topic to Intermediate (upsert by topic name)
    res2 = client.post(
        "/api/student/progress",
        json={
            "topic": "Linear Algebra",
            "category": "Mathematics",
            "mastery_level": "Intermediate",
            "confidence_score": 72,
            "notes": "Completed MIT 18.06 problem sets.",
        },
    )
    assert res2.status_code == 200
    body2 = res2.json()
    assert body2["summary"]["total_topics"] == 1
    assert body2["summary"]["counts"]["Intermediate"] == 1
    assert body2["item"]["confidence_score"] == 72

    # Add an Advanced topic
    res3 = client.post(
        "/api/student/progress",
        json={
            "topic": "SQL Window Functions",
            "category": "Data Engineering",
            "mastery_level": "Advanced",
            "confidence_score": 92,
            "notes": "Comfortable with RANK, LAG, LEAD, and framing.",
        },
    )
    assert res3.status_code == 200
    assert res3.json()["summary"]["total_topics"] == 2
    assert res3.json()["summary"]["counts"]["Advanced"] == 1

    # Delete first topic
    del_res = client.delete(f"/api/student/progress/{topic_id}")
    assert del_res.status_code == 200
    assert del_res.json()["summary"]["total_topics"] == 1
