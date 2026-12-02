"""Purpose-specific packets and the suppressed-method reconstruction guard."""

from __future__ import annotations

import json

from tradingagents.agents.managers.portfolio_manager import (
    _accept_clean_decision,
    _invalidated_decision,
)
from tradingagents.agents.schemas import PortfolioDecision, PortfolioRating
from tradingagents.research import packets


def _state(*, pe: str = "SUPPRESSED", **overrides):
    state = {
        "valuation_method_statuses": json.dumps({"pe": pe, "ev_ebitda": "VERIFIED"}),
        "research_fair_value_verified": True,
        "research_fair_value_low": 6913.0,
        "research_fair_value_high": 8209.0,
        "fundamental_packet": "Net profit 128.0; operating profit 190.0.",
        "valuation_packet": "",
    }
    state.update(overrides)
    return state


def test_pe_suppression_reads_the_method_matrix():
    assert packets.pe_suppressed(_state(pe="SUPPRESSED")) is True
    assert packets.pe_suppressed(_state(pe="VERIFIED")) is False
    assert packets.pe_suppressed({}) is True


def test_legacy_eps_suppression_is_explicit_without_the_method_matrix():
    assert packets.pe_explicitly_suppressed({"eps_status": "SUPPRESSED"}) is True
    assert packets.pe_explicitly_suppressed(
        {"research_fair_value_verified": False, "research_fair_value_low": 5000.0}
    ) is True
    assert packets.pe_explicitly_suppressed({}) is False


def test_the_fundamental_packet_keeps_earnings_and_forbids_combination():
    text = packets.fundamental_packet(_state())

    assert "Net profit 128.0" in text
    assert "Do not combine them with price" in text


def test_the_valuation_packet_is_empty_when_pe_is_suppressed():
    text = packets.valuation_packet(_state())

    assert "P/E suppressed" in text
    assert "no P/E" in text


def test_the_valuation_packet_keeps_the_verified_ev_cross_check():
    text = packets.valuation_packet(
        _state(
            research_package=(
                "| Metric | Value | Basis |\n"
                "|---|---|---|\n"
                "| EV/EBITDA per share | 4,291 TWD | equity value / shares |\n"
            )
        )
    )

    assert "P/E suppressed" in text
    assert "EV/EBITDA cross-check: 4,291 TWD per share" in text
    assert "not a controlling fair value" in text


def test_the_fundamental_packet_keeps_operating_rows_and_drops_eps():
    text = packets.fundamental_packet(
        _state(
            fundamental_packet=(
                "- FY2027: revenue 356.7, operating profit 124.9, "
                "net profit 97.0, EPS 270.5"
            )
        )
    )

    assert "revenue 356.7" in text
    assert "operating profit 124.9" in text
    assert "net profit 97.0" in text
    assert "EPS 270.5" not in text


def test_the_valuation_packet_carries_the_band_when_pe_verified():
    text = packets.valuation_packet(_state(pe="VERIFIED"))

    assert "6,913-8,209" in text


def test_a_multiple_derived_from_earnings_is_a_reconstruction():
    findings = packets.reconstruction_findings(
        "At 35.5x EPS 211.9 the stock is full.", _state()
    )

    assert findings and "derives a multiple" in findings[0]


def test_an_explicit_pe_is_a_reconstruction():
    findings = packets.reconstruction_findings("The P/E is 35x.", _state())

    assert any("states a P/E" in finding for finding in findings)


def test_a_price_target_is_a_reconstruction():
    findings = packets.reconstruction_findings(
        "My fair value is 7,400 per share.", _state()
    )

    assert any("target or fair value" in finding for finding in findings)


def test_an_ev_multiple_is_not_a_reconstruction():
    findings = packets.reconstruction_findings(
        "15.4x EV/EBITDA is undemanding.", _state()
    )

    assert findings == []


def test_a_verified_pe_is_not_policed():
    findings = packets.reconstruction_findings(
        "At 35.5x EPS 211.9 the stock is full.", _state(pe="VERIFIED")
    )

    assert findings == []


def test_a_suppressed_pe_disclaimer_is_not_a_reconstruction():
    findings = packets.reconstruction_findings(
        "The P/E is suppressed in this run, so the decision uses 15.4x EV/EBITDA.",
        _state(),
    )

    assert findings == []


def test_a_pe_value_beside_a_disclaimer_is_still_a_reconstruction():
    findings = packets.reconstruction_findings(
        "The P/E is suppressed, but the model page still shows P/E 35x.", _state()
    )

    assert any("states a P/E" in finding for finding in findings)


def test_suppressed_valuation_is_removed_from_the_analyst_report():
    report = (
        "Revenue 100. Operating profit 20.\n"
        "| Price | P/E | Fair value |\n"
        "|---|---|---|\n"
        "| 50 | 14.7x | 70 |\n"
        "EPS 3.4. Net profit 12."
    )

    cleaned = packets.strip_suppressed_valuation(report)

    assert "14.7x" not in cleaned
    assert "EPS 3.4" not in cleaned
    assert "Fair value" not in cleaned
    assert "Revenue 100" in cleaned
    assert "Operating profit 20" in cleaned
    assert "Net profit 12" in cleaned


def test_a_suppressed_pe_is_scrubbed_before_the_decision_is_invalidated():
    decision = PortfolioDecision(
        rating=PortfolioRating.BUY,
        executive_summary="The stock trades on a P/E of 14.7x. Use EV/EBITDA instead.",
        investment_thesis="Revenue is growing.",
    )

    clean, removed = _accept_clean_decision(decision, _state())

    assert clean is not None
    assert clean.rating == PortfolioRating.BUY
    assert "14.7x" not in clean.executive_summary
    assert "EV/EBITDA" in clean.executive_summary
    assert removed


def test_an_invalidated_decision_publishes_no_rating():
    result = _invalidated_decision(
        _state(
            spec_compatibility="compatible",
            spec_compatibility_reason="spec hash ... match",
        ),
        ["states a P/E"],
    )

    assert result["final_rating"] == "REVIEW"
    assert result["decision_status"] == "PROVISIONAL"
    assert "Decision invalidated" in result["final_trade_decision"]
    assert json.loads(result["decision_audit_result"])["validation_passed"] is False
    # The finding is named, not just described in prose.
    findings = json.loads(result["decision_findings"])
    assert findings[0]["code"] == "PM_RECONSTRUCTED_SUPPRESSED_PE"
    # The fallback names the decision failure, not a positive provenance match.
    assert "decision check did not pass" in result["final_trade_decision"]
    assert "spec hash ... match" not in result["final_trade_decision"]
    assert "deterministic model did not verify" not in result["final_trade_decision"]
