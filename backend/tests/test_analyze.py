"""Unit tests for deterministic Pandas and document analysis engine."""

from __future__ import annotations

import pandas as pd

from engines.analyze import analyze_document, compute_document_analysis, compute_tabular_analysis
from engines.ingest import ingest_bytes


def test_deterministic_tabular_stats_accuracy() -> None:
    df = pd.DataFrame(
        {
            "category": ["SaaS", "SaaS", "Services", "Hardware", None],
            "revenue": [100.0, 200.0, 300.0, 400.0, None],
            "seats": [10, 20, 30, 40, 50],
        }
    )

    profile, kpi_cards, chart_series, sample_rows = compute_tabular_analysis(df)

    assert profile["row_count"] == 5
    assert profile["column_count"] == 3

    rev = profile["numeric_summary"]["revenue"]
    assert rev["sum"] == 1000.0
    assert rev["mean"] == 250.0
    assert rev["min"] == 100.0
    assert rev["max"] == 400.0
    assert rev["null_count"] == 1

    seats = profile["numeric_summary"]["seats"]
    assert seats["sum"] == 150.0
    assert seats["mean"] == 30.0
    assert seats["min"] == 10.0
    assert seats["max"] == 50.0

    assert profile["null_summary"]["total_nulls"] == 2
    top_cat = profile["categorical_summary"]["category"]["top_values"][0]
    assert top_cat["label"] == "SaaS"
    assert top_cat["count"] == 2

    assert len(kpi_cards) >= 4
    assert len(chart_series) >= 1
    assert len(sample_rows) == 5


def test_deterministic_document_analysis() -> None:
    text = (
        "FastAPI backend with Python Pandas analytics. "
        "Python Pandas guarantees deterministic arithmetic. "
        "Revenue grew 25% across 4 quarters."
    )
    profile, kpi_cards, chart_series, sample_rows = compute_document_analysis(
        text, metadata={"page_count": 2}
    )

    assert profile["word_count"] > 10
    assert profile["numeric_mentions"] >= 2
    top_terms = {item["term"] for item in profile["top_keywords"]}
    assert "python" in top_terms
    assert "pandas" in top_terms
    assert len(kpi_cards) == 4
    assert chart_series[0]["type"] == "bar"
    assert len(sample_rows) > 0


def test_analyze_document_runs_without_gemini_key() -> None:
    csv_bytes = b"team,budget\nAI,5000\nInfra,3000\nAI,2000\n"
    ingested = ingest_bytes(csv_bytes, "budgets.csv")
    result = analyze_document(ingested, workspace="business", enable_ai=True)

    assert result["ai_status"] == "fallback"
    assert result["profile"]["numeric_summary"]["budget"]["sum"] == 10000.0
    assert "10,000.00" in result["ai_summary"]
