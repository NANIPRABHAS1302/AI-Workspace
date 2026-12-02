"""Unit tests verifying all 7 export formats (CSV, XLSX, JSON, MD, DOCX, PDF, PPTX)."""

from __future__ import annotations

import io
import json

import pytest
from docx import Document as DocxDocument
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader

from engines.export import ExportError, export_report

SAMPLE_PAYLOAD = {
    "title": "Q4 AI Systems Review — Executive Summary",
    "workspace": "business",
    "summary": "### Key Finding\n- Total revenue reached **$10,000** across 3 records.\n- Completeness is **100%**.",
    "kpi_cards": [
        {"label": "Total Rows", "value": "3", "subtitle": "2 columns"},
        {"label": "Total Revenue", "value": "10,000", "subtitle": "Mean: 3,333.33"},
    ],
    "profile": {"row_count": 3, "column_count": 2},
    "rows": [
        {"team": "AI", "revenue": 5000},
        {"team": "Infra", "revenue": 3000},
        {"team": "Product", "revenue": 2000},
    ],
    "chat_messages": [
        {"role": "user", "content": "Summarize revenue by team."},
        {"role": "assistant", "content": "AI leads with 5,000."},
    ],
}


def test_export_csv() -> None:
    data, media_type, filename = export_report(fmt="csv", **SAMPLE_PAYLOAD)
    assert filename.endswith(".csv")
    assert "text/csv" in media_type
    decoded = data.decode("utf-8-sig")
    assert "team,revenue" in decoded
    assert "AI,5000" in decoded


def test_export_xlsx() -> None:
    data, media_type, filename = export_report(fmt="xlsx", **SAMPLE_PAYLOAD)
    assert filename.endswith(".xlsx")
    assert "spreadsheetml" in media_type
    wb = load_workbook(io.BytesIO(data))
    assert "Executive Summary" in wb.sheetnames
    assert "Data" in wb.sheetnames
    assert "Chat Log" in wb.sheetnames


def test_export_json() -> None:
    data, media_type, filename = export_report(fmt="json", **SAMPLE_PAYLOAD)
    assert filename.endswith(".json")
    assert "application/json" in media_type
    parsed = json.loads(data.decode("utf-8"))
    assert parsed["workspace"] == "business"
    assert len(parsed["rows"]) == 3


def test_export_md() -> None:
    data, media_type, filename = export_report(fmt="md", **SAMPLE_PAYLOAD)
    assert filename.endswith(".md")
    assert "text/markdown" in media_type
    text = data.decode("utf-8")
    assert "# Q4 AI Systems Review" in text
    assert "| Total Rows | 3 |" in text


def test_export_docx() -> None:
    data, media_type, filename = export_report(fmt="docx", **SAMPLE_PAYLOAD)
    assert filename.endswith(".docx")
    assert "wordprocessingml" in media_type
    doc = DocxDocument(io.BytesIO(data))
    all_text = "\n".join(p.text for p in doc.paragraphs)
    assert "Q4 AI Systems Review" in all_text
    assert len(doc.tables) >= 2


def test_export_pdf() -> None:
    data, media_type, filename = export_report(fmt="pdf", **SAMPLE_PAYLOAD)
    assert filename.endswith(".pdf")
    assert media_type == "application/pdf"
    reader = PdfReader(io.BytesIO(data))
    assert len(reader.pages) >= 1
    extracted = reader.pages[0].extract_text() or ""
    assert "Q4 AI Systems Review" in extracted


def test_export_pptx() -> None:
    data, media_type, filename = export_report(fmt="pptx", **SAMPLE_PAYLOAD)
    assert filename.endswith(".pptx")
    assert "presentationml" in media_type
    prs = Presentation(io.BytesIO(data))
    assert len(prs.slides) == 4


def test_export_invalid_format() -> None:
    with pytest.raises(ExportError):
        export_report(fmt="exe", **SAMPLE_PAYLOAD)
