"""Fundamentals report cache: context, hit/miss and safe failure."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from tradingagents.dataflows.vendors.research_corpus.manifest import CorpusFingerprint
from tradingagents.research import fundamentals_cache


def _config(tmp_path: Path) -> dict:
    return {
        "data_cache_dir": str(tmp_path / "cache"),
        "output_language": "English",
        "fundamental_rating_vocabulary": "Positive, Neutral, Negative",
        "fundamentals_cache_enabled": True,
    }


def _state(**overrides) -> dict:
    state = {
        "company_of_interest": "TEST.TW",
        "trade_date": "2026-11-27",
        "research_package": "model package",
        "portfolio_context": "",
        "decision_horizon": "3-6 months",
    }
    state.update(overrides)
    return state


def _context(state: dict, config: dict, corpus: str = "sha256:corpus"):
    return fundamentals_cache.context_for_state(
        state, corpus_digest=corpus, corpus_enabled=True, config=config
    )


def test_context_changes_with_date_package_and_portfolio(tmp_path):
    config = _config(tmp_path)
    base = _context(_state(), config)
    assert base.digest != _context(_state(trade_date="2026-11-28"), config).digest
    assert base.digest != _context(_state(research_package="other"), config).digest
    assert base.digest != _context(_state(portfolio_context="100 shares"), config).digest
    assert base.digest != _context(_state(), config, corpus="sha256:other").digest


def test_save_and_load_round_trip(tmp_path):
    config = _config(tmp_path)
    context = _context(_state(), config)
    fingerprint = SimpleNamespace(
        files={"a.txt": "sha256:a"}, overrides_digest="sha256:o", unreadable=[]
    )

    path = fundamentals_cache.save(
        context,
        config,
        report="The report body.",
        segment_evidence='{"facts": []}',
        segment_evidence_source="STRUCTURED",
        segment_evidence_retry='{"attempted": false}',
        corpus_fingerprint=fingerprint,
    )

    assert path is not None and path.is_file()
    cached = fundamentals_cache.load(context, config)
    assert cached is not None
    assert cached.report == "The report body."
    assert cached.segment_evidence == '{"facts": []}'
    assert cached.segment_evidence_source == "STRUCTURED"
    assert cached.context_digest == context.digest


def test_a_changed_context_misses(tmp_path):
    config = _config(tmp_path)
    context = _context(_state(), config)
    fundamentals_cache.save(context, config, report="The report body.", segment_evidence="{}")

    changed = _context(_state(trade_date="2026-11-28"), config)
    assert fundamentals_cache.load(changed, config) is None


def test_a_schema_missing_report_is_not_cached(tmp_path):
    config = _config(tmp_path)
    context = _context(_state(), config)

    path = fundamentals_cache.save(
        context,
        config,
        report="The report body.",
        segment_evidence="{}",
        segment_evidence_schema_missing=True,
    )

    assert path is None
    assert fundamentals_cache.load(context, config) is None


def test_a_corrupt_cache_file_is_a_miss(tmp_path):
    config = _config(tmp_path)
    context = _context(_state(), config)
    path = fundamentals_cache.cache_path(context, config)
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")

    assert fundamentals_cache.load(context, config) is None
    assert "unreadable" in fundamentals_cache.explain_miss(context, config)


def test_explain_miss_names_the_changed_files(tmp_path):
    config = _config(tmp_path)
    context = _context(_state(), config)
    before = CorpusFingerprint(
        root="",
        ticker="TEST.TW",
        digest="sha256:before",
        files={"a.txt": "sha256:a", "b.txt": "sha256:b"},
        overrides_digest="sha256:o",
    )
    fundamentals_cache.save(
        context,
        config,
        report="The report body.",
        segment_evidence="{}",
        corpus_fingerprint=before,
    )
    after = CorpusFingerprint(
        root="",
        ticker="TEST.TW",
        digest="sha256:after",
        files={"a.txt": "sha256:changed", "c.txt": "sha256:c"},
        overrides_digest="sha256:o",
    )

    reason = fundamentals_cache.explain_miss(
        _context(_state(), config, corpus="sha256:other"), config, after
    )

    assert "modified: a.txt" in reason
    assert "added: c.txt" in reason
    assert "removed: b.txt" in reason
