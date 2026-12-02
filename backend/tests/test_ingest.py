"""Unit tests for the file ingestion engine (CSV, XLSX, JSON, PDF, DOCX + 10 MB cap)."""

from __future__ import annotations

import io
import json

import pandas as pd
import pytest
from docx import Document as DocxDocument
from fpdf import FPDF

from engines.ingest import IngestError, MAX_FILE_SIZE_BYTES, ingest_bytes


def test_ingest_csv_success() -> None:
    csv_bytes = b"region,revenue,units\nNorth,1200,10\nSouth,800,5\n"
    doc = ingest_bytes(csv_bytes, "sales.csv")
    assert doc.file_type == "tabular"
    assert doc.extension == ".csv"
    assert doc.dataframe is not None
    assert list(doc.dataframe.columns) == ["region", "revenue", "units"]
    assert len(doc.dataframe) == 2


def test_ingest_xlsx_success() -> None:
    df = pd.DataFrame({"product": ["Alpha", "Beta"], "margin": [42.5, 58.0]})
    buf = io.BytesIO()
    df.to_excel(buf, index=False, engine="openpyxl")

    doc = ingest_bytes(buf.getvalue(), "metrics.xlsx")
    assert doc.file_type == "tabular"
    assert doc.extension == ".xlsx"
    assert doc.dataframe is not None
    assert len(doc.dataframe) == 2
    assert "selected_sheet" in doc.metadata


def test_ingest_json_tabular_and_nested() -> None:
    records = [{"name": "A", "score": 90}, {"name": "B", "score": 80}]
    doc_tab = ingest_bytes(json.dumps(records).encode("utf-8"), "grades.json")
    assert doc_tab.file_type == "tabular"
    assert doc_tab.dataframe is not None
    assert len(doc_tab.dataframe) == 2

    nested = {"project": "AI Workspace", "settings": {"theme": "obsidian", "version": 1}}
    doc_nested = ingest_bytes(json.dumps(nested).encode("utf-8"), "config.json")
    assert doc_nested.file_type == "document"
    assert "obsidian" in doc_nested.raw_text


def test_ingest_pdf_success() -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "Quarterly Strategy Memo for AI Workspace v0.1")
    pdf_bytes = bytes(pdf.output())

    doc = ingest_bytes(pdf_bytes, "memo.pdf")
    assert doc.file_type == "document"
    assert doc.metadata["page_count"] == 1
    assert "Quarterly Strategy Memo" in doc.raw_text


def test_ingest_docx_success() -> None:
    word = DocxDocument()
    word.add_heading("Study Plan", level=1)
    word.add_paragraph("Master distributed systems and linear algebra fundamentals.")
    buf = io.BytesIO()
    word.save(buf)

    doc = ingest_bytes(buf.getvalue(), "study.docx")
    assert doc.file_type == "document"
    assert doc.metadata["paragraph_count"] >= 2
    assert "distributed systems" in doc.raw_text


def test_ingest_rejects_unsupported_extension() -> None:
    with pytest.raises(IngestError) as exc_info:
        ingest_bytes(b"hello world", "notes.exe")
    assert exc_info.value.status_code == 400


def test_ingest_rejects_file_over_10mb() -> None:
    oversized = b"a" * (MAX_FILE_SIZE_BYTES + 1)
    with pytest.raises(IngestError) as exc_info:
        ingest_bytes(oversized, "huge.csv")
    assert exc_info.value.status_code == 413
