"""File validation and ingestion engine for CSV, XLSX, JSON, PDF, and DOCX."""

from __future__ import annotations

import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import pandas as pd
from docx import Document as DocxDocument
from pypdf import PdfReader

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".csv", ".xlsx", ".json", ".pdf", ".docx"})
MAX_FILE_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB


class IngestError(Exception):
    """Raised when an uploaded file fails validation or parsing."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class IngestedDocument:
    """Normalized output of the ingestion engine."""

    filename: str
    extension: str
    size_bytes: int
    file_type: Literal["tabular", "document"]
    dataframe: pd.DataFrame | None = None
    raw_text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


def validate_file(filename: str, size_bytes: int, max_size_bytes: int = MAX_FILE_SIZE_BYTES) -> str:
    """Validate filename extension and enforce file size limits. Returns normalized extension."""
    if not filename or not filename.strip():
        raise IngestError("Filename is required.", status_code=400)

    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise IngestError(
            f"Unsupported file format '{ext or 'none'}'. Supported formats: {supported}.",
            status_code=400,
        )

    if size_bytes <= 0:
        raise IngestError("Uploaded file is empty.", status_code=400)

    if size_bytes > max_size_bytes:
        max_mb = round(max_size_bytes / (1024 * 1024), 2)
        actual_mb = round(size_bytes / (1024 * 1024), 2)
        raise IngestError(
            f"File size ({actual_mb} MB) exceeds the maximum allowed limit of {max_mb} MB.",
            status_code=413,
        )

    return ext


def _parse_csv(content: bytes) -> tuple[pd.DataFrame, dict[str, Any]]:
    last_exc: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = content.decode(encoding)
            df = pd.read_csv(io.StringIO(text))
            return df, {"encoding": encoding}
        except Exception as exc:
            last_exc = exc
    raise IngestError(f"Failed to parse CSV file: {last_exc}", status_code=422)


def _parse_xlsx(content: bytes) -> tuple[pd.DataFrame, dict[str, Any]]:
    try:
        excel = pd.ExcelFile(io.BytesIO(content), engine="openpyxl")
        sheet_names = list(excel.sheet_names)
        if not sheet_names:
            raise IngestError("Excel workbook contains no sheets.", status_code=422)

        selected_sheet = sheet_names[0]
        df = excel.parse(selected_sheet)
        for name in sheet_names:
            candidate = excel.parse(name)
            if not candidate.empty:
                selected_sheet = name
                df = candidate
                break

        return df, {"sheet_names": sheet_names, "selected_sheet": selected_sheet}
    except IngestError:
        raise
    except Exception as exc:
        raise IngestError(f"Failed to parse XLSX file: {exc}", status_code=422)


def _parse_json(content: bytes) -> tuple[Literal["tabular", "document"], pd.DataFrame | None, str, dict[str, Any]]:
    try:
        decoded = content.decode("utf-8-sig")
        data = json.loads(decoded)
    except Exception as exc:
        raise IngestError(f"Failed to parse JSON file: {exc}", status_code=422)

    pretty_text = json.dumps(data, indent=2, ensure_ascii=False)

    # Case 1: List of objects -> tabular DataFrame
    if isinstance(data, list) and data and all(isinstance(item, dict) for item in data):
        df = pd.json_normalize(data)
        return "tabular", df, pretty_text[:6000], {"json_structure": "records_list"}

    # Case 2: Dict wrapping a list of objects (e.g., {"data": [...]})
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list) and value and all(isinstance(item, dict) for item in value):
                df = pd.json_normalize(value)
                return "tabular", df, pretty_text[:6000], {
                    "json_structure": "nested_records_list",
                    "records_key": key,
                }

        # Case 3: Dict of equal-length lists -> tabular DataFrame
        if data and all(isinstance(v, list) for v in data.values()):
            lengths = {len(v) for v in data.values()}
            if len(lengths) == 1 and next(iter(lengths)) > 0:
                df = pd.DataFrame(data)
                return "tabular", df, pretty_text[:6000], {"json_structure": "columnar_dict"}

    # Fallback: document mode for nested/config JSON
    return "document", None, pretty_text, {"json_structure": type(data).__name__}


def _parse_pdf(content: bytes) -> tuple[str, dict[str, Any]]:
    try:
        reader = PdfReader(io.BytesIO(content))
        pages_text: list[str] = []
        for page in reader.pages:
            extracted = page.extract_text() or ""
            if extracted.strip():
                pages_text.append(extracted.strip())
        full_text = "\n\n".join(pages_text)
        return full_text, {"page_count": len(reader.pages)}
    except Exception as exc:
        raise IngestError(f"Failed to parse PDF file: {exc}", status_code=422)


def _parse_docx(content: bytes) -> tuple[str, dict[str, Any]]:
    try:
        doc = DocxDocument(io.BytesIO(content))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        table_lines: list[str] = []
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                if any(cells):
                    table_lines.append(" | ".join(cells))

        combined = "\n".join(paragraphs)
        if table_lines:
            combined = (combined + "\n\n" + "\n".join(table_lines)).strip()

        return combined, {
            "paragraph_count": len(paragraphs),
            "table_count": len(doc.tables),
        }
    except Exception as exc:
        raise IngestError(f"Failed to parse DOCX file: {exc}", status_code=422)


def ingest_bytes(
    content: bytes,
    filename: str,
    max_size_bytes: int = MAX_FILE_SIZE_BYTES,
) -> IngestedDocument:
    """Validate and parse uploaded file bytes into a normalized IngestedDocument."""
    size_bytes = len(content)
    ext = validate_file(filename, size_bytes, max_size_bytes=max_size_bytes)

    if ext == ".csv":
        df, meta = _parse_csv(content)
        preview_text = df.head(20).to_string(index=False) if not df.empty else ""
        return IngestedDocument(
            filename=filename,
            extension=ext,
            size_bytes=size_bytes,
            file_type="tabular",
            dataframe=df,
            raw_text=preview_text,
            metadata=meta,
        )

    if ext == ".xlsx":
        df, meta = _parse_xlsx(content)
        preview_text = df.head(20).to_string(index=False) if not df.empty else ""
        return IngestedDocument(
            filename=filename,
            extension=ext,
            size_bytes=size_bytes,
            file_type="tabular",
            dataframe=df,
            raw_text=preview_text,
            metadata=meta,
        )

    if ext == ".json":
        file_type, df, raw_text, meta = _parse_json(content)
        return IngestedDocument(
            filename=filename,
            extension=ext,
            size_bytes=size_bytes,
            file_type=file_type,
            dataframe=df,
            raw_text=raw_text,
            metadata=meta,
        )

    if ext == ".pdf":
        raw_text, meta = _parse_pdf(content)
        return IngestedDocument(
            filename=filename,
            extension=ext,
            size_bytes=size_bytes,
            file_type="document",
            dataframe=None,
            raw_text=raw_text,
            metadata=meta,
        )

    if ext == ".docx":
        raw_text, meta = _parse_docx(content)
        return IngestedDocument(
            filename=filename,
            extension=ext,
            size_bytes=size_bytes,
            file_type="document",
            dataframe=None,
            raw_text=raw_text,
            metadata=meta,
        )

    raise IngestError(f"Unsupported extension: {ext}", status_code=400)
