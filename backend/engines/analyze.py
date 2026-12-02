"""Deterministic analytics engine (Pandas + Python) with Gemini narration layer."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

import pandas as pd

from engines.ingest import IngestedDocument
from services.llm import build_deterministic_narrative, narrate_analysis

STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "you", "your", "our", "their", "they",
        "them", "will", "would", "can", "could", "should", "into", "about", "more",
        "than", "then", "also", "been", "being", "over", "under", "such", "when",
        "where", "which", "while", "what", "who", "how", "why", "all", "any", "each",
        "other", "some", "most", "very", "just", "only", "both", "through", "during",
        "before", "after", "above", "below", "between", "does", "did", "doing", "its",
        "out", "per", "via", "use", "used", "using", "based", "data", "file", "true",
        "false", "null", "none",
    }
)


def _safe_float(value: Any, decimals: int = 4) -> float | None:
    if value is None:
        return None
    try:
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return None
        return round(num, decimals)
    except (TypeError, ValueError):
        return None


def _safe_cell(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, (int, bool, str)):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return round(value, 4)
    return str(value)


def _format_compact_number(value: float) -> str:
    abs_val = abs(value)
    if abs_val >= 1_000_000_000:
        return f"{value / 1_000_000_000:,.2f}B"
    if abs_val >= 1_000_000:
        return f"{value / 1_000_000:,.2f}M"
    if abs_val >= 10_000:
        return f"{value / 1_000:,.1f}K"
    if abs_val == int(abs_val):
        return f"{int(value):,}"
    return f"{value:,.2f}"


def compute_tabular_analysis(
    df: pd.DataFrame, metadata: dict[str, Any] | None = None
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Compute strictly deterministic Pandas profile, KPI cards, chart series, and sample rows."""
    row_count = int(len(df))
    col_count = int(len(df.columns))
    total_cells = row_count * col_count
    total_nulls = int(df.isna().sum().sum()) if total_cells > 0 else 0
    null_pct = round((total_nulls / total_cells) * 100, 2) if total_cells > 0 else 0.0
    completeness_pct = round(100.0 - null_pct, 2) if total_cells > 0 else 100.0

    # Column-level profile
    columns_info: list[dict[str, Any]] = []
    columns_with_nulls: dict[str, int] = {}
    for col in df.columns:
        series = df[col]
        null_count = int(series.isna().sum())
        if null_count > 0:
            columns_with_nulls[str(col)] = null_count
        columns_info.append(
            {
                "name": str(col),
                "dtype": str(series.dtype),
                "null_count": null_count,
                "null_pct": round((null_count / row_count) * 100, 2) if row_count > 0 else 0.0,
                "unique_count": int(series.nunique(dropna=True)),
            }
        )

    # Numeric column statistics (excluding pure boolean columns)
    numeric_df = df.select_dtypes(include=["number"])
    numeric_cols = [c for c in numeric_df.columns if not pd.api.types.is_bool_dtype(df[c])]
    numeric_summary: dict[str, dict[str, Any]] = {}
    for col in numeric_cols:
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if series.empty:
            continue
        numeric_summary[str(col)] = {
            "sum": _safe_float(series.sum(), 4),
            "mean": _safe_float(series.mean(), 4),
            "median": _safe_float(series.median(), 4),
            "min": _safe_float(series.min(), 4),
            "max": _safe_float(series.max(), 4),
            "std": _safe_float(series.std(ddof=0), 4) if len(series) > 0 else 0.0,
            "non_null_count": int(len(series)),
            "null_count": int(df[col].isna().sum()),
        }

    # Categorical / string columns top categories
    categorical_cols = [c for c in df.columns if c not in numeric_cols]
    categorical_summary: dict[str, dict[str, Any]] = {}
    for col in categorical_cols[:12]:
        series = df[col].dropna().astype(str).str.strip()
        series = series[series != ""]
        if series.empty:
            continue
        counts = series.value_counts()
        total_non_null = int(len(series))
        top_values = [
            {
                "label": str(label),
                "count": int(cnt),
                "percentage": round((int(cnt) / total_non_null) * 100, 2),
            }
            for label, cnt in counts.head(8).items()
        ]
        categorical_summary[str(col)] = {
            "unique_count": int(series.nunique()),
            "top_values": top_values,
        }

    profile: dict[str, Any] = {
        "row_count": row_count,
        "column_count": col_count,
        "columns": columns_info,
        "numeric_summary": numeric_summary,
        "categorical_summary": categorical_summary,
        "null_summary": {
            "total_nulls": total_nulls,
            "total_cells": total_cells,
            "null_percentage": null_pct,
            "completeness_percentage": completeness_pct,
            "columns_with_nulls": columns_with_nulls,
        },
        "metadata": metadata or {},
    }

    # KPI Cards (strictly deterministic)
    kpi_cards: list[dict[str, Any]] = [
        {
            "label": "Total Rows",
            "value": f"{row_count:,}",
            "subtitle": f"{col_count} columns detected",
            "accent": "crimson",
        },
        {
            "label": "Data Completeness",
            "value": f"{completeness_pct:.1f}%",
            "subtitle": f"{total_nulls:,} missing cells",
            "accent": "amber",
        },
    ]

    primary_num_col = next(iter(numeric_summary.keys()), None)
    if primary_num_col:
        num_stats = numeric_summary[primary_num_col]
        kpi_cards.append(
            {
                "label": f"Total {primary_num_col}",
                "value": _format_compact_number(num_stats["sum"] or 0.0),
                "subtitle": f"Mean: {_format_compact_number(num_stats['mean'] or 0.0)}",
                "accent": "crimson",
            }
        )
        kpi_cards.append(
            {
                "label": f"Range ({primary_num_col})",
                "value": f"{_format_compact_number(num_stats['min'] or 0.0)} – {_format_compact_number(num_stats['max'] or 0.0)}",
                "subtitle": f"Median: {_format_compact_number(num_stats['median'] or 0.0)}",
                "accent": "amber",
            }
        )

    primary_cat_col = _pick_best_categorical(categorical_summary, row_count)
    if primary_cat_col and categorical_summary[primary_cat_col]["top_values"]:
        top_cat = categorical_summary[primary_cat_col]["top_values"][0]
        kpi_cards.append(
            {
                "label": f"Top {primary_cat_col}",
                "value": str(top_cat["label"])[:24],
                "subtitle": f"{top_cat['count']:,} rows ({top_cat['percentage']:.1f}%)",
                "accent": "amber",
            }
        )

    # Chart-ready series for Recharts
    chart_series: list[dict[str, Any]] = []

    if primary_cat_col and primary_num_col:
        grouped = (
            df[[primary_cat_col, primary_num_col]]
            .dropna()
            .assign(**{primary_cat_col: lambda d: d[primary_cat_col].astype(str).str.strip()})
            .groupby(primary_cat_col, as_index=False)[primary_num_col]
            .sum()
            .sort_values(by=primary_num_col, ascending=False)
            .head(10)
        )
        if not grouped.empty:
            chart_series.append(
                {
                    "id": "grouped_bar",
                    "type": "bar",
                    "title": f"{primary_num_col} by {primary_cat_col}",
                    "x_key": "name",
                    "y_key": "value",
                    "unit": primary_num_col,
                    "data": [
                        {
                            "name": str(row[primary_cat_col])[:22],
                            "value": _safe_float(row[primary_num_col], 2) or 0.0,
                        }
                        for _, row in grouped.iterrows()
                    ],
                }
            )
    elif primary_cat_col:
        top_vals = categorical_summary[primary_cat_col]["top_values"][:10]
        if top_vals:
            chart_series.append(
                {
                    "id": "category_counts",
                    "type": "bar",
                    "title": f"Top {primary_cat_col} Distribution",
                    "x_key": "name",
                    "y_key": "value",
                    "unit": "Count",
                    "data": [
                        {"name": str(item["label"])[:22], "value": int(item["count"])}
                        for item in top_vals
                    ],
                }
            )

    if primary_num_col and row_count >= 2:
        # Build a clean series trend (up to 30 rows)
        label_col = categorical_cols[0] if categorical_cols else None
        slice_df = df.head(30)
        trend_data: list[dict[str, Any]] = []
        for idx, (_, row) in enumerate(slice_df.iterrows(), start=1):
            val = _safe_float(row[primary_num_col], 2)
            if val is None:
                continue
            label = str(row[label_col])[:18] if label_col and pd.notna(row[label_col]) else f"Row {idx}"
            trend_data.append({"name": label, "value": val})
        if len(trend_data) >= 2:
            chart_series.append(
                {
                    "id": "numeric_trend",
                    "type": "area",
                    "title": f"{primary_num_col} Trend (First {len(trend_data)} Records)",
                    "x_key": "name",
                    "y_key": "value",
                    "unit": primary_num_col,
                    "data": trend_data,
                }
            )
    elif len(numeric_summary) >= 2:
        chart_series.append(
            {
                "id": "numeric_means",
                "type": "bar",
                "title": "Numeric Column Means",
                "x_key": "name",
                "y_key": "value",
                "unit": "Mean",
                "data": [
                    {"name": col[:22], "value": stats["mean"] or 0.0}
                    for col, stats in list(numeric_summary.items())[:10]
                ],
            }
        )

    # Sample rows (first 15 rows)
    sample_rows = [
        {str(col): _safe_cell(val) for col, val in row.items()}
        for row in df.head(15).to_dict(orient="records")
    ]

    return profile, kpi_cards, chart_series, sample_rows


def _pick_best_categorical(
    categorical_summary: dict[str, dict[str, Any]], row_count: int
) -> str | None:
    """Prefer a categorical column with meaningful grouping (2..25 unique values)."""
    if not categorical_summary:
        return None
    for col, info in categorical_summary.items():
        u = info.get("unique_count", 0)
        if 2 <= u <= 25 and (row_count <= 2 or u < row_count):
            return col
    return next(iter(categorical_summary.keys()), None)


def compute_document_analysis(
    raw_text: str, metadata: dict[str, Any] | None = None
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Compute deterministic text statistics, keyword chart series, and KPI cards for PDF/DOCX/JSON."""
    text = raw_text or ""
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9_-]{2,}\b", text)
    all_tokens = text.split()
    word_count = len(all_tokens)
    char_count = len(text)
    line_count = len([ln for ln in text.splitlines() if ln.strip()])
    read_minutes = max(1, round(word_count / 200)) if word_count > 0 else 0
    numeric_mentions = len(re.findall(r"\b\d+(?:[.,]\d+)?%?\b", text))

    filtered = [w.lower() for w in words if w.lower() not in STOPWORDS]
    counts = Counter(filtered)
    top_keywords = [
        {"term": term, "count": int(cnt)} for term, cnt in counts.most_common(10)
    ]

    meta = metadata or {}
    profile: dict[str, Any] = {
        "word_count": word_count,
        "character_count": char_count,
        "line_count": line_count,
        "unique_word_count": len(set(w.lower() for w in words)),
        "estimated_read_minutes": read_minutes,
        "numeric_mentions": numeric_mentions,
        "top_keywords": top_keywords,
        "metadata": meta,
    }

    structural_label = "Lines"
    structural_value = f"{line_count:,}"
    if "page_count" in meta:
        structural_label = "Pages"
        structural_value = f"{meta['page_count']:,}"
    elif "paragraph_count" in meta:
        structural_label = "Paragraphs"
        structural_value = f"{meta['paragraph_count']:,}"

    kpi_cards: list[dict[str, Any]] = [
        {
            "label": "Word Count",
            "value": f"{word_count:,}",
            "subtitle": f"{char_count:,} characters",
            "accent": "crimson",
        },
        {
            "label": structural_label,
            "value": structural_value,
            "subtitle": f"Est. {read_minutes} min read",
            "accent": "amber",
        },
        {
            "label": "Numeric Mentions",
            "value": f"{numeric_mentions:,}",
            "subtitle": f"{profile['unique_word_count']:,} unique terms",
            "accent": "crimson",
        },
        {
            "label": "Top Keyword",
            "value": top_keywords[0]["term"].title() if top_keywords else "N/A",
            "subtitle": f"{top_keywords[0]['count']} occurrences" if top_keywords else "No repeated terms",
            "accent": "amber",
        },
    ]

    chart_series: list[dict[str, Any]] = []
    if top_keywords:
        chart_series.append(
            {
                "id": "keyword_frequency",
                "type": "bar",
                "title": "Top Extracted Keywords (Deterministic Frequency)",
                "x_key": "name",
                "y_key": "value",
                "unit": "Mentions",
                "data": [
                    {"name": item["term"], "value": item["count"]}
                    for item in top_keywords
                ],
            }
        )

    sample_rows = [
        {"rank": idx, "keyword": item["term"], "frequency": item["count"]}
        for idx, item in enumerate(top_keywords, start=1)
    ]

    return profile, kpi_cards, chart_series, sample_rows


def analyze_document(
    doc: IngestedDocument,
    *,
    workspace: str = "personal",
    enable_ai: bool = True,
) -> dict[str, Any]:
    """Run deterministic analysis FIRST, then optionally narrate via Gemini."""
    if doc.file_type == "tabular" and doc.dataframe is not None:
        profile, kpi_cards, chart_series, sample_rows = compute_tabular_analysis(
            doc.dataframe, metadata=doc.metadata
        )
    else:
        profile, kpi_cards, chart_series, sample_rows = compute_document_analysis(
            doc.raw_text, metadata=doc.metadata
        )

    if enable_ai:
        ai_summary, ai_status = narrate_analysis(
            workspace=workspace,
            filename=doc.filename,
            file_type=doc.file_type,
            profile=profile,
            kpi_cards=kpi_cards,
            text_excerpt=doc.raw_text[:2500],
        )
    else:
        ai_summary = build_deterministic_narrative(
            workspace=workspace,
            filename=doc.filename,
            file_type=doc.file_type,
            profile=profile,
            kpi_cards=kpi_cards,
        )
        ai_status = "fallback"

    return {
        "file_type": doc.file_type,
        "profile": profile,
        "kpi_cards": kpi_cards,
        "chart_series": chart_series,
        "sample_rows": sample_rows,
        "ai_summary": ai_summary,
        "ai_status": ai_status,
        "text_excerpt": doc.raw_text[:4000],
    }
