"""Multi-format export engine supporting CSV, XLSX, JSON, MD, DOCX, PDF, and PPTX."""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, timezone
from typing import Any

from docx import Document as DocxDocument
from docx.shared import Pt, RGBColor
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from pptx import Presentation
from pptx.dml.color import RGBColor as PptxRGBColor
from pptx.util import Inches, Pt as PptxPt

SUPPORTED_EXPORT_FORMATS: dict[str, tuple[str, str]] = {
    "csv": ("text/csv; charset=utf-8", ".csv"),
    "xlsx": (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xlsx",
    ),
    "json": ("application/json; charset=utf-8", ".json"),
    "md": ("text/markdown; charset=utf-8", ".md"),
    "docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".docx",
    ),
    "pdf": ("application/pdf", ".pdf"),
    "pptx": (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".pptx",
    ),
}


class ExportError(Exception):
    """Raised when an export request is invalid or fails."""


def _sanitize_filename(title: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", title.strip()).strip("_")
    return (slug or "ai_workspace_report")[:60]


def _latin1_safe(text: str) -> str:
    """Normalize common Unicode typography so FPDF built-in fonts never fail."""
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2026": "...",
        "\u00a0": " ",
    }
    out = text
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out.encode("latin-1", errors="replace").decode("latin-1")


def _strip_markdown(text: str) -> str:
    cleaned = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    cleaned = cleaned.replace("**", "").replace("__", "").replace("`", "")
    return cleaned


def _export_csv(
    *,
    kpi_cards: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    summary: str,
) -> bytes:
    buf = io.StringIO()
    if rows:
        fieldnames = list(dict.fromkeys(k for row in rows for k in row.keys()))
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    elif kpi_cards:
        writer = csv.DictWriter(buf, fieldnames=["metric", "value", "subtitle"])
        writer.writeheader()
        for card in kpi_cards:
            writer.writerow(
                {
                    "metric": card.get("label", ""),
                    "value": card.get("value", ""),
                    "subtitle": card.get("subtitle", ""),
                }
            )
    else:
        writer = csv.writer(buf)
        writer.writerow(["section", "content"])
        writer.writerow(["summary", summary or "No tabular rows supplied."])
    return buf.getvalue().encode("utf-8-sig")


def _export_xlsx(
    *,
    title: str,
    workspace: str,
    generated_at: str,
    summary: str,
    kpi_cards: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    chat_messages: list[dict[str, Any]],
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Executive Summary"

    header_fill = PatternFill(start_color="111827", end_color="111827", fill_type="solid")
    accent_fill = PatternFill(start_color="E11D48", end_color="E11D48", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    title_font = Font(color="111827", bold=True, size=15)

    ws["A1"] = title
    ws["A1"].font = title_font
    ws["A2"] = f"Workspace: {workspace.title()} | Generated: {generated_at}"

    row_idx = 4
    if kpi_cards:
        ws.cell(row=row_idx, column=1, value="KPI Metric").fill = accent_fill
        ws.cell(row=row_idx, column=1).font = header_font
        ws.cell(row=row_idx, column=2, value="Value").fill = accent_fill
        ws.cell(row=row_idx, column=2).font = header_font
        ws.cell(row=row_idx, column=3, value="Detail").fill = accent_fill
        ws.cell(row=row_idx, column=3).font = header_font
        row_idx += 1
        for card in kpi_cards:
            ws.cell(row=row_idx, column=1, value=str(card.get("label", "")))
            ws.cell(row=row_idx, column=2, value=str(card.get("value", "")))
            ws.cell(row=row_idx, column=3, value=str(card.get("subtitle", "")))
            row_idx += 1
        row_idx += 1

    ws.cell(row=row_idx, column=1, value="Narrative Summary").fill = header_fill
    ws.cell(row=row_idx, column=1).font = header_font
    row_idx += 1
    for line in _strip_markdown(summary or "No summary available.").splitlines():
        if line.strip():
            cell = ws.cell(row=row_idx, column=1, value=line.strip())
            cell.alignment = Alignment(wrap_text=True)
            row_idx += 1

    ws.column_dimensions["A"].width = 48
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 36

    if rows:
        data_ws = wb.create_sheet(title="Data")
        headers = list(dict.fromkeys(k for r in rows for k in r.keys()))
        for col_i, h in enumerate(headers, start=1):
            c = data_ws.cell(row=1, column=col_i, value=str(h))
            c.fill = header_fill
            c.font = header_font
        for r_i, item in enumerate(rows, start=2):
            for col_i, h in enumerate(headers, start=1):
                val = item.get(h)
                data_ws.cell(row=r_i, column=col_i, value="" if val is None else val)

    if chat_messages:
        chat_ws = wb.create_sheet(title="Chat Log")
        for col_i, h in enumerate(["Role", "Message"], start=1):
            c = chat_ws.cell(row=1, column=col_i, value=h)
            c.fill = header_fill
            c.font = header_font
        for r_i, msg in enumerate(chat_messages, start=2):
            chat_ws.cell(row=r_i, column=1, value=str(msg.get("role", "")))
            chat_ws.cell(row=r_i, column=2, value=str(msg.get("content", "")))
        chat_ws.column_dimensions["A"].width = 16
        chat_ws.column_dimensions["B"].width = 90

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _export_json(
    *,
    title: str,
    workspace: str,
    generated_at: str,
    summary: str,
    kpi_cards: list[dict[str, Any]],
    profile: dict[str, Any],
    rows: list[dict[str, Any]],
    chat_messages: list[dict[str, Any]],
) -> bytes:
    payload = {
        "title": title,
        "workspace": workspace,
        "generated_at": generated_at,
        "kpi_cards": kpi_cards,
        "summary": summary,
        "profile": profile,
        "rows": rows,
        "chat_messages": chat_messages,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, default=str).encode("utf-8")


def _export_markdown(
    *,
    title: str,
    workspace: str,
    generated_at: str,
    summary: str,
    kpi_cards: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    chat_messages: list[dict[str, Any]],
) -> bytes:
    lines: list[str] = [
        f"# {title}",
        "",
        f"- **Workspace:** {workspace.title()}",
        f"- **Generated:** {generated_at}",
        "",
    ]
    if kpi_cards:
        lines.extend(["## Key Deterministic Metrics", "", "| Metric | Value | Detail |", "| --- | --- | --- |"])
        for card in kpi_cards:
            lines.append(
                f"| {card.get('label', '')} | {card.get('value', '')} | {card.get('subtitle', '')} |"
            )
        lines.append("")

    if summary:
        lines.extend(["## Insights & Summary", "", summary, ""])

    if rows:
        headers = list(dict.fromkeys(k for r in rows for k in r.keys()))[:8]
        lines.append("## Data Preview")
        lines.append("")
        lines.append("| " + " | ".join(str(h) for h in headers) + " |")
        lines.append("| " + " | ".join("---" for _ in headers) + " |")
        for r in rows[:20]:
            vals = [str(r.get(h, "")).replace("|", "\\|").replace("\n", " ") for h in headers]
            lines.append("| " + " | ".join(vals) + " |")
        lines.append("")

    if chat_messages:
        lines.extend(["## Workspace Chat Transcript", ""])
        for msg in chat_messages:
            role = str(msg.get("role", "user")).title()
            lines.append(f"### {role}")
            lines.append(str(msg.get("content", "")))
            lines.append("")

    return "\n".join(lines).encode("utf-8")


def _export_docx(
    *,
    title: str,
    workspace: str,
    generated_at: str,
    summary: str,
    kpi_cards: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    chat_messages: list[dict[str, Any]],
) -> bytes:
    doc = DocxDocument()

    heading = doc.add_heading(title, level=0)
    if heading.runs:
        heading.runs[0].font.color.rgb = RGBColor(0xE1, 0x1D, 0x48)

    meta = doc.add_paragraph(f"Workspace: {workspace.title()}  |  Generated: {generated_at}")
    if meta.runs:
        meta.runs[0].font.size = Pt(9)
        meta.runs[0].font.color.rgb = RGBColor(0x6B, 0x72, 0x80)

    if kpi_cards:
        doc.add_heading("Key Deterministic Metrics", level=1)
        table = doc.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        hdr[0].text = "Metric"
        hdr[1].text = "Value"
        hdr[2].text = "Detail"
        for card in kpi_cards:
            r = table.add_row().cells
            r[0].text = str(card.get("label", ""))
            r[1].text = str(card.get("value", ""))
            r[2].text = str(card.get("subtitle", ""))

    if summary:
        doc.add_heading("Insights & Narrative Summary", level=1)
        for line in _strip_markdown(summary).splitlines():
            if line.strip():
                doc.add_paragraph(line.strip())

    if rows:
        doc.add_heading("Data Sample", level=1)
        headers = list(dict.fromkeys(k for r in rows for k in r.keys()))[:6]
        table = doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        for i, h in enumerate(headers):
            table.rows[0].cells[i].text = str(h)
        for item in rows[:20]:
            cells = table.add_row().cells
            for i, h in enumerate(headers):
                val = item.get(h)
                cells[i].text = "" if val is None else str(val)[:80]

    if chat_messages:
        doc.add_heading("Chat Transcript", level=1)
        for msg in chat_messages[-12:]:
            p = doc.add_paragraph()
            r_role = p.add_run(f"{str(msg.get('role', 'user')).upper()}: ")
            r_role.bold = True
            p.add_run(_strip_markdown(str(msg.get("content", ""))))

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _export_pdf(
    *,
    title: str,
    workspace: str,
    generated_at: str,
    summary: str,
    kpi_cards: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    chat_messages: list[dict[str, Any]],
) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header bar
    pdf.set_fill_color(17, 24, 39)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, _latin1_safe(title[:80]), new_x="LMARGIN", new_y="NEXT", fill=True)

    pdf.set_text_color(107, 114, 128)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0,
        7,
        _latin1_safe(f"Workspace: {workspace.title()} | Generated: {generated_at}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(3)

    if kpi_cards:
        pdf.set_text_color(225, 29, 72)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Key Deterministic Metrics", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(17, 24, 39)
        pdf.set_font("Helvetica", "", 10)
        for card in kpi_cards:
            line = f"- {card.get('label', '')}: {card.get('value', '')}"
            if card.get("subtitle"):
                line += f" ({card['subtitle']})"
            pdf.multi_cell(0, 6, _latin1_safe(line), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    if summary:
        pdf.set_text_color(225, 29, 72)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Insights & Summary", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(31, 41, 55)
        pdf.set_font("Helvetica", "", 10)
        for line in _strip_markdown(summary).splitlines():
            clean = line.strip()
            if clean:
                pdf.multi_cell(0, 5.5, _latin1_safe(clean), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    if rows:
        pdf.set_text_color(225, 29, 72)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Data Preview", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(31, 41, 55)
        pdf.set_font("Helvetica", "", 8.5)
        headers = list(dict.fromkeys(k for r in rows for k in r.keys()))[:5]
        pdf.multi_cell(0, 5, _latin1_safe(" | ".join(str(h) for h in headers)), new_x="LMARGIN", new_y="NEXT")
        for item in rows[:15]:
            row_str = " | ".join(
                str(item.get(h, ""))[:30] for h in headers
            )
            pdf.multi_cell(0, 4.8, _latin1_safe(row_str), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    if chat_messages:
        pdf.set_text_color(225, 29, 72)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Chat Transcript", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(31, 41, 55)
        pdf.set_font("Helvetica", "", 9.5)
        for msg in chat_messages[-10:]:
            prefix = f"{str(msg.get('role', 'user')).upper()}: "
            body = _strip_markdown(str(msg.get("content", "")))
            pdf.multi_cell(0, 5, _latin1_safe(prefix + body[:600]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.5)

    return bytes(pdf.output())


def _apply_dark_slide_bg(slide: Any) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = PptxRGBColor(0x0B, 0x0D, 0x12)


def _export_pptx(
    *,
    title: str,
    workspace: str,
    generated_at: str,
    summary: str,
    kpi_cards: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    chat_messages: list[dict[str, Any]],
) -> bytes:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank_layout)
    _apply_dark_slide_bg(s1)

    badge_box = s1.shapes.add_textbox(Inches(0.9), Inches(1.4), Inches(4.5), Inches(0.5))
    bp = badge_box.text_frame.paragraphs[0]
    bp.text = f"AI WORKSPACE  •  {workspace.upper()}"
    bp.font.size = PptxPt(13)
    bp.font.bold = True
    bp.font.color.rgb = PptxRGBColor(0xF5, 0x9E, 0x0B)

    title_box = s1.shapes.add_textbox(Inches(0.9), Inches(2.1), Inches(11.5), Inches(2.2))
    tf = title_box.text_frame
    tf.word_wrap = True
    tp = tf.paragraphs[0]
    tp.text = title
    tp.font.size = PptxPt(40)
    tp.font.bold = True
    tp.font.color.rgb = PptxRGBColor(0xFF, 0xFF, 0xFF)

    sub_box = s1.shapes.add_textbox(Inches(0.9), Inches(4.6), Inches(10.5), Inches(0.8))
    sp = sub_box.text_frame.paragraphs[0]
    sp.text = f"Deterministic Analytics & AI Synthesis  |  {generated_at}"
    sp.font.size = PptxPt(14)
    sp.font.color.rgb = PptxRGBColor(0x9C, 0xA3, 0xAF)

    # Slide 2: KPI Cards
    if kpi_cards:
        s2 = prs.slides.add_slide(blank_layout)
        _apply_dark_slide_bg(s2)

        hdr = s2.shapes.add_textbox(Inches(0.8), Inches(0.5), Inches(11.5), Inches(0.8))
        hp = hdr.text_frame.paragraphs[0]
        hp.text = "Deterministic KPI Overview"
        hp.font.size = PptxPt(26)
        hp.font.bold = True
        hp.font.color.rgb = PptxRGBColor(0xFF, 0xFF, 0xFF)

        for idx, card in enumerate(kpi_cards[:6]):
            col = idx % 3
            row = idx // 3
            left = Inches(0.8 + col * 4.0)
            top = Inches(1.6 + row * 2.4)
            shape = s2.shapes.add_shape(1, left, top, Inches(3.7), Inches(2.0))
            shape.fill.solid()
            shape.fill.fore_color.rgb = PptxRGBColor(0x11, 0x18, 0x27)
            shape.line.color.rgb = (
                PptxRGBColor(0xE1, 0x1D, 0x48)
                if idx % 2 == 0
                else PptxRGBColor(0xF5, 0x9E, 0x0B)
            )
            tf_card = shape.text_frame
            tf_card.word_wrap = True
            p1 = tf_card.paragraphs[0]
            p1.text = str(card.get("label", ""))
            p1.font.size = PptxPt(12)
            p1.font.color.rgb = PptxRGBColor(0x9C, 0xA3, 0xAF)

            p2 = tf_card.add_paragraph()
            p2.text = str(card.get("value", ""))
            p2.font.size = PptxPt(26)
            p2.font.bold = True
            p2.font.color.rgb = PptxRGBColor(0xFF, 0xFF, 0xFF)

            if card.get("subtitle"):
                p3 = tf_card.add_paragraph()
                p3.text = str(card.get("subtitle", ""))
                p3.font.size = PptxPt(11)
                p3.font.color.rgb = PptxRGBColor(0xF5, 0x9E, 0x0B)

    # Slide 3: Summary / Insights
    s3 = prs.slides.add_slide(blank_layout)
    _apply_dark_slide_bg(s3)
    h3 = s3.shapes.add_textbox(Inches(0.8), Inches(0.5), Inches(11.5), Inches(0.7))
    h3p = h3.text_frame.paragraphs[0]
    h3p.text = "Executive Insights & Synthesis"
    h3p.font.size = PptxPt(26)
    h3p.font.bold = True
    h3p.font.color.rgb = PptxRGBColor(0xFF, 0xFF, 0xFF)

    body_box = s3.shapes.add_textbox(Inches(0.8), Inches(1.4), Inches(11.7), Inches(5.4))
    btf = body_box.text_frame
    btf.word_wrap = True
    summary_text = _strip_markdown(summary or "No narrative summary available.")
    summary_lines = [ln.strip() for ln in summary_text.splitlines() if ln.strip()][:12]
    for i, ln in enumerate(summary_lines):
        p = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
        p.text = ln[:220]
        p.font.size = PptxPt(14)
        p.font.color.rgb = PptxRGBColor(0xE5, 0xE7, 0xEB)
        p.space_after = PptxPt(8)

    # Slide 4: Data Table Preview (if rows exist)
    if rows:
        s4 = prs.slides.add_slide(blank_layout)
        _apply_dark_slide_bg(s4)
        h4 = s4.shapes.add_textbox(Inches(0.8), Inches(0.5), Inches(11.5), Inches(0.7))
        h4p = h4.text_frame.paragraphs[0]
        h4p.text = "Data Breakdown Preview"
        h4p.font.size = PptxPt(24)
        h4p.font.bold = True
        h4p.font.color.rgb = PptxRGBColor(0xFF, 0xFF, 0xFF)

        headers = list(dict.fromkeys(k for r in rows for k in r.keys()))[:5]
        preview = rows[:7]
        tbl_shape = s4.shapes.add_table(
            rows=len(preview) + 1,
            cols=len(headers),
            left=Inches(0.8),
            top=Inches(1.4),
            width=Inches(11.7),
            height=Inches(4.8),
        )
        tbl = tbl_shape.table
        for c_idx, h in enumerate(headers):
            cell = tbl.cell(0, c_idx)
            cell.text = str(h)
            cell.fill.solid()
            cell.fill.fore_color.rgb = PptxRGBColor(0xE1, 0x1D, 0x48)
            for p in cell.text_frame.paragraphs:
                p.font.size = PptxPt(12)
                p.font.bold = True
                p.font.color.rgb = PptxRGBColor(0xFF, 0xFF, 0xFF)

        for r_idx, item in enumerate(preview, start=1):
            for c_idx, h in enumerate(headers):
                cell = tbl.cell(r_idx, c_idx)
                val = item.get(h)
                cell.text = "" if val is None else str(val)[:45]
                cell.fill.solid()
                cell.fill.fore_color.rgb = PptxRGBColor(0x11, 0x18, 0x27)
                for p in cell.text_frame.paragraphs:
                    p.font.size = PptxPt(11)
                    p.font.color.rgb = PptxRGBColor(0xE5, 0xE7, 0xEB)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def export_report(
    *,
    fmt: str,
    title: str,
    workspace: str = "personal",
    summary: str = "",
    kpi_cards: list[dict[str, Any]] | None = None,
    profile: dict[str, Any] | None = None,
    rows: list[dict[str, Any]] | None = None,
    chat_messages: list[dict[str, Any]] | None = None,
) -> tuple[bytes, str, str]:
    """Export workspace results into any of the 7 supported formats.

    Returns (payload_bytes, media_type, download_filename).
    """
    normalized = fmt.lower().lstrip(".")
    if normalized not in SUPPORTED_EXPORT_FORMATS:
        supported = ", ".join(sorted(SUPPORTED_EXPORT_FORMATS.keys()))
        raise ExportError(f"Unsupported export format '{fmt}'. Supported: {supported}.")

    media_type, ext = SUPPORTED_EXPORT_FORMATS[normalized]
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    safe_title = title.strip() or f"{workspace.title()} Workspace Report"
    filename = f"{_sanitize_filename(safe_title)}{ext}"

    cards = kpi_cards or []
    prof = profile or {}
    row_list = rows or []
    chats = chat_messages or []

    if normalized == "csv":
        data = _export_csv(kpi_cards=cards, rows=row_list, summary=summary)
    elif normalized == "xlsx":
        data = _export_xlsx(
            title=safe_title,
            workspace=workspace,
            generated_at=generated_at,
            summary=summary,
            kpi_cards=cards,
            rows=row_list,
            chat_messages=chats,
        )
    elif normalized == "json":
        data = _export_json(
            title=safe_title,
            workspace=workspace,
            generated_at=generated_at,
            summary=summary,
            kpi_cards=cards,
            profile=prof,
            rows=row_list,
            chat_messages=chats,
        )
    elif normalized == "md":
        data = _export_markdown(
            title=safe_title,
            workspace=workspace,
            generated_at=generated_at,
            summary=summary,
            kpi_cards=cards,
            rows=row_list,
            chat_messages=chats,
        )
    elif normalized == "docx":
        data = _export_docx(
            title=safe_title,
            workspace=workspace,
            generated_at=generated_at,
            summary=summary,
            kpi_cards=cards,
            rows=row_list,
            chat_messages=chats,
        )
    elif normalized == "pdf":
        data = _export_pdf(
            title=safe_title,
            workspace=workspace,
            generated_at=generated_at,
            summary=summary,
            kpi_cards=cards,
            rows=row_list,
            chat_messages=chats,
        )
    elif normalized == "pptx":
        data = _export_pptx(
            title=safe_title,
            workspace=workspace,
            generated_at=generated_at,
            summary=summary,
            kpi_cards=cards,
            rows=row_list,
            chat_messages=chats,
        )
    else:  # pragma: no cover
        raise ExportError(f"Unsupported format: {normalized}")

    return data, media_type, filename
