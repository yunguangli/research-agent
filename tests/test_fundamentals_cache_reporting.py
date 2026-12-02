"""The report header tells the reader when the Fundamentals report was reused."""

from __future__ import annotations

from tradingagents import reporting


def test_a_cache_hit_is_visible_in_the_header():
    text = reporting._header(
        "TEST.TW",
        {
            "trade_date": "2026-11-27",
            "fundamentals_cache_status": "HIT",
        },
        {},
    )

    assert "Fundamentals report: reused from the run cache" in text
    assert "corpus, analysis date and model inputs unchanged" in text
