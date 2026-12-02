"""Backend-only Gemini (google-genai) client for narration and workspace chat."""

from __future__ import annotations

import json
import logging
from typing import Any

from config import get_settings

logger = logging.getLogger(__name__)

WORKSPACE_SYSTEM_PROMPTS: dict[str, str] = {
    "student": (
        "You are an expert Academic Tutor & Learning Systems Architect in the Student workspace. "
        "Explain concepts clearly, highlight study priorities, suggest active-recall exercises, "
        "and build structured study plans. Never invent or recalculate statistics that contradict "
        "the deterministic analytics provided."
    ),
    "jobs": (
        "You are a Principal Career Strategist & Hiring Bar Raiser in the Career & Jobs workspace. "
        "Provide crisp, actionable guidance on resumes, job descriptions, interview preparation, "
        "application pipelines, and skill gaps. Ground every quantitative claim in the provided metrics."
    ),
    "business": (
        "You are a Chief Strategy & Data Officer in the Business & Ideas workspace. "
        "Deliver executive-grade insights, KPI commentary, risk flags, and strategic next steps. "
        "Use ONLY the pre-computed deterministic figures; never fabricate arithmetic."
    ),
    "personal": (
        "You are a thoughtful Executive Assistant & Personal Knowledge Architect in the Personal & Other workspace. "
        "Organize information clearly, summarize documents and spreadsheets accurately, and propose practical next actions."
    ),
}


def _call_gemini(system_instruction: str, prompt: str) -> tuple[str | None, str]:
    """Call Gemini via google-genai SDK. Returns (text_or_none, status)."""
    settings = get_settings()
    if not settings.gemini_configured:
        return None, "fallback"

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.3,
            ),
        )
        text = (response.text or "").strip()
        if text:
            return text, "live"
        return None, "fallback"
    except Exception as exc:  # pragma: no cover - external API fallback
        logger.warning("Gemini API call failed; using deterministic fallback: %s", exc)
        return None, "fallback"


def build_deterministic_narrative(
    *,
    workspace: str,
    filename: str,
    file_type: str,
    profile: dict[str, Any],
    kpi_cards: list[dict[str, Any]],
) -> str:
    """Build a zero-hallucination narrative directly from deterministic stats."""
    lines: list[str] = [
        f"### Deterministic Summary — `{filename}` ({workspace.title()} Workspace)",
        "",
    ]

    if kpi_cards:
        lines.append("**Key Computed Metrics:**")
        for card in kpi_cards:
            subtitle = f" ({card['subtitle']})" if card.get("subtitle") else ""
            lines.append(f"- **{card['label']}**: {card['value']}{subtitle}")
        lines.append("")

    if file_type == "tabular":
        row_count = profile.get("row_count", 0)
        col_count = profile.get("column_count", 0)
        null_summary = profile.get("null_summary", {})
        total_nulls = null_summary.get("total_nulls", 0)
        null_pct = null_summary.get("null_percentage", 0.0)
        lines.append(
            f"The dataset contains **{row_count:,} rows** across **{col_count} columns**, "
            f"with **{total_nulls:,} missing cells ({null_pct:.2f}%)**."
        )

        numeric_summary = profile.get("numeric_summary", {})
        if numeric_summary:
            lines.append("")
            lines.append("**Numeric Column Highlights:**")
            for col_name, stats in list(numeric_summary.items())[:4]:
                lines.append(
                    f"- `{col_name}`: sum = **{stats['sum']:,.2f}**, mean = **{stats['mean']:,.2f}**, "
                    f"min = **{stats['min']:,.2f}**, max = **{stats['max']:,.2f}**"
                )

        cat_summary = profile.get("categorical_summary", {})
        if cat_summary:
            lines.append("")
            lines.append("**Top Categorical Signals:**")
            for col_name, info in list(cat_summary.items())[:3]:
                top_vals = info.get("top_values", [])
                if top_vals:
                    top = top_vals[0]
                    lines.append(
                        f"- `{col_name}` ({info['unique_count']} unique): "
                        f"leading value is **{top['label']}** ({top['count']:,} rows, {top['percentage']:.1f}%)"
                    )
    else:
        wc = profile.get("word_count", 0)
        read_min = profile.get("estimated_read_minutes", 1)
        keywords = profile.get("top_keywords", [])
        lines.append(
            f"The document contains **{wc:,} words** (est. **{read_min} min** read)."
        )
        if keywords:
            top_terms = ", ".join(f"{k['term']} ({k['count']})" for k in keywords[:6])
            lines.append(f"**Most Frequent Terms:** {top_terms}.")

    lines.append("")
    lines.append(
        "_Note: Generated from deterministic Pandas/Python analytics. Add a valid `GEMINI_API_KEY` in `backend/.env` to enable live Gemini 3.5 Flash Lite narration._"
    )
    return "\n".join(lines)


def narrate_analysis(
    *,
    workspace: str,
    filename: str,
    file_type: str,
    profile: dict[str, Any],
    kpi_cards: list[dict[str, Any]],
    text_excerpt: str = "",
) -> tuple[str, str]:
    """Ask Gemini to narrate pre-computed deterministic stats; fallback safely if offline/unconfigured."""
    system_prompt = (
        WORKSPACE_SYSTEM_PROMPTS.get(workspace, WORKSPACE_SYSTEM_PROMPTS["personal"])
        + "\nSTRICT RULE: You are narrating PRE-COMPUTED deterministic statistics. "
        "Cite ONLY the exact numbers given in the JSON payload. Do NOT compute new arithmetic or invent figures. "
        "Return concise Markdown with: (1) Executive Takeaway, (2) Key Patterns, and (3) 3 Recommended Next Steps."
    )

    payload = {
        "workspace": workspace,
        "filename": filename,
        "file_type": file_type,
        "kpi_cards": kpi_cards,
        "profile": profile,
        "text_excerpt": text_excerpt[:2500] if text_excerpt else "",
    }
    prompt = (
        "Analyze and narrate the following deterministic profile JSON. "
        "Keep it crisp, structured, and grounded exclusively in these numbers:\n\n"
        + json.dumps(payload, indent=2, default=str)
    )

    text, status = _call_gemini(system_prompt, prompt)
    if text and status == "live":
        return text, "live"

    fallback = build_deterministic_narrative(
        workspace=workspace,
        filename=filename,
        file_type=file_type,
        profile=profile,
        kpi_cards=kpi_cards,
    )
    return fallback, "fallback"


def generate_workspace_chat(
    *,
    workspace: str,
    message: str,
    file_context: dict[str, Any] | None = None,
    history: list[dict[str, str]] | None = None,
) -> tuple[str, str, str]:
    """Generate a workspace-aware chat reply via Gemini, grounded in attached file stats if present."""
    settings = get_settings()
    system_prompt = WORKSPACE_SYSTEM_PROMPTS.get(
        workspace, WORKSPACE_SYSTEM_PROMPTS["personal"]
    )

    prompt_parts: list[str] = []
    if file_context:
        compact_context = {
            "filename": file_context.get("filename"),
            "file_type": file_context.get("file_type"),
            "kpi_cards": file_context.get("kpi_cards", []),
            "profile": file_context.get("profile", {}),
            "text_excerpt": (file_context.get("text_excerpt") or "")[:2500],
        }
        prompt_parts.append(
            "ATTACHED FILE DETERMINISTIC CONTEXT (use ONLY these verified numbers, do not invent arithmetic):\n"
            + json.dumps(compact_context, indent=2, default=str)
        )

    if history:
        recent = history[-8:]
        convo_lines = [
            f"{item.get('role', 'user').upper()}: {item.get('content', '')}"
            for item in recent
        ]
        prompt_parts.append("RECENT CONVERSATION:\n" + "\n".join(convo_lines))

    prompt_parts.append(f"USER REQUEST:\n{message}")
    full_prompt = "\n\n".join(prompt_parts)

    text, status = _call_gemini(system_prompt, full_prompt)
    if text and status == "live":
        return text, "live", settings.gemini_model

    # Deterministic, helpful offline/no-key fallback response
    fallback_lines = [
        f"**[{workspace.title()} Workspace — Local Deterministic Mode]**",
        "",
        f"Received your prompt: _{message}_",
        "",
    ]
    if file_context:
        fname = file_context.get("filename", "uploaded file")
        kpis = file_context.get("kpi_cards", [])
        fallback_lines.append(f"**Grounded Context from `{fname}`:**")
        for card in kpis[:5]:
            fallback_lines.append(f"- **{card['label']}**: {card['value']}")
        fallback_lines.append("")
        fallback_lines.append(
            "All quantitative metrics above were computed deterministically in Python/Pandas. "
            "You can export this analysis using the Export Bar (CSV, XLSX, JSON, MD, DOCX, PDF, PPTX)."
        )
    else:
        fallback_lines.append(
            "Upload a `.csv`, `.xlsx`, `.json`, `.pdf`, or `.docx` file to run deterministic Pandas/document profiling, "
            "or configure `GEMINI_API_KEY` in `backend/.env` to enable live `gemini-3.5-flash-lite` chat responses."
        )

    return "\n".join(fallback_lines), "fallback", settings.gemini_model
