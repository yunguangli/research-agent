"""The Fundamentals node reuses a cached report and still emits evidence."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage

from tradingagents.agents.analysts import fundamentals_analyst, fundamentals_review
from tradingagents.agents.tools import CORPUS_TOOLS
from tradingagents.dataflows.config import set_config
from tradingagents.research import fundamentals_cache


@pytest.fixture(autouse=True)
def _placeholder_reports_are_complete(monkeypatch):
    monkeypatch.setattr(fundamentals_review, "missing_sections", lambda report: [])


class _FakeEvidence:
    clean_text = "Fundamentals report body."

    def __init__(self) -> None:
        self.source = "STRUCTURED"
        self.schema_missing = False

    def to_dict(self) -> dict:
        return {
            "facts": [],
            "disclosure_status": "NO_SEGMENT_DISCLOSURE",
            "schema_missing": False,
        }


def test_the_fundamentals_report_is_reused_until_the_corpus_changes(
    tmp_path: Path, monkeypatch
):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    document = corpus / "note.txt"
    document.write_text("initial evidence", encoding="utf-8")
    monkeypatch.setenv("TRADINGAGENTS_RESEARCH_DIR", str(corpus))
    set_config(
        {
            "data_cache_dir": str(tmp_path / "cache"),
            "fundamentals_cache_enabled": True,
            "output_language": "English",
            "fundamental_rating_vocabulary": "Positive, Neutral, Negative",
        }
    )

    calls = {"turns": 0}

    monkeypatch.setattr(
        fundamentals_analyst, "get_instrument_context_from_state", lambda state: ""
    )
    monkeypatch.setattr(
        fundamentals_analyst, "resolve_instrument_identity", lambda ticker: {"company_name": "Test"}
    )
    monkeypatch.setattr(
        fundamentals_analyst, "corpus_digest", lambda *args, **kwargs: "digest"
    )
    monkeypatch.setattr(
        fundamentals_analyst,
        "take_turn",
        lambda *args, **kwargs: (
            calls.__setitem__("turns", calls["turns"] + 1)
            or (AIMessage(content="generated"), "generated")
        ),
    )
    monkeypatch.setattr(
        fundamentals_analyst,
        "ensure_segment_evidence",
        lambda *args, **kwargs: (_FakeEvidence(), {"attempted": False}),
    )

    node = fundamentals_analyst.create_fundamentals_analyst(
        object(), tools=list(fundamentals_analyst.TOOLS) + list(CORPUS_TOOLS)
    )
    state = {
        "trade_date": "2026-11-27",
        "company_of_interest": "TEST.TW",
        "decision_horizon": "3-6 months",
        "research_package": "model package",
        "portfolio_context": "",
        "messages": [],
    }

    first = node(state)
    assert first["fundamentals_report"] == "Fundamentals report body."
    assert first["fundamentals_cache_status"] == "MISS_SAVED"
    assert calls["turns"] == 1
    assert json.loads(first["segment_evidence"])["disclosure_status"] == "NO_SEGMENT_DISCLOSURE"

    second = node(state)
    assert second["fundamentals_report"] == "Fundamentals report body."
    assert second["fundamentals_cache_status"] == "HIT"
    assert calls["turns"] == 1
    assert json.loads(second["segment_evidence"])["disclosure_status"] == "NO_SEGMENT_DISCLOSURE"

    from tradingagents.agents.context import fundamentals_with_repair_notice

    downstream = {**state, **second}
    assert "Fundamentals report body." in fundamentals_with_repair_notice(downstream)

    document.write_text("changed evidence", encoding="utf-8")
    third = node(state)
    assert third["fundamentals_cache_status"] == "MISS_SAVED"
    assert calls["turns"] == 2

def test_review_settings_are_part_of_the_cache_key(tmp_path: Path):
    state = {
        "trade_date": "2026-11-27",
        "company_of_interest": "TEST.TW",
        "decision_horizon": "3-6 months",
        "research_package": "model package",
        "portfolio_context": "",
    }
    config = {
        "data_cache_dir": str(tmp_path / "cache"),
        "output_language": "English",
        "fundamental_rating_vocabulary": "Positive, Neutral, Negative",
        "llm_provider": "openai",
        "deep_think_llm": "deep-model",
        "deep_think_provider": None,
        "fundamentals_review_enabled": True,
        "fundamentals_review_provider": "openai",
        "fundamentals_review_llm": "review-model",
    }
    context = fundamentals_cache.context_for_state(
        state, corpus_digest="corpus", corpus_enabled=True, config=config
    )
    assert context.review_enabled
    assert context.review_model == "review-model"
    assert context.review_prompt_version > 0

    other = {**config, "fundamentals_review_llm": "other-review-model"}
    changed = fundamentals_cache.context_for_state(
        state, corpus_digest="corpus", corpus_enabled=True, config=other
    )
    assert context.digest != changed.digest

    saved = fundamentals_cache.save(
        context,
        config,
        report="reviewed report",
        segment_evidence='{"segment_evidence": []}',
        review_status="REVISED",
        review_model="openai/review-model",
        review_markdown="**Status:** REVISED",
    )
    assert saved is not None
    loaded = fundamentals_cache.load(context, config)
    assert loaded is not None
    assert loaded.review_status == "REVISED"
    assert loaded.review_model == "openai/review-model"
    assert loaded.review_markdown == "**Status:** REVISED"

    failed = fundamentals_cache.save(
        context,
        config,
        report="reviewed report",
        segment_evidence='{"segment_evidence": []}',
        review_status="REVIEW_FAILED",
        review_model="openai/review-model",
        review_markdown="**Status:** REVIEW_FAILED",
    )
    assert failed is None

    missing_review = fundamentals_cache.save(
        context,
        config,
        report="reviewed report",
        segment_evidence='{"segment_evidence": []}',
    )
    assert missing_review is None

    assert context.review_prompt_version > 0
    assert context.pre_read_prompt_version > 0
