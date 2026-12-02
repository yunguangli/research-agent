"""Stable technical evidence: ids name facts, values are checked."""

from __future__ import annotations

import json

import pytest

from tradingagents.research import technical


def _item(**overrides):
    base = {
        "evidence_id": "tech_close_below_50sma",
        "metric": "close_vs_50sma",
        "observed_value": 7988.0,
        "comparison_value": 10126.0,
        "direction": "below",
        "timeframe": "3-6 months",
        "source_refs": ["market_data:2026-11-04"],
        "supports_action": True,
    }
    base.update(overrides)
    return technical.TechnicalEvidence.from_dict(base)


def _state_with(comparison: float) -> dict:
    item = {
        "evidence_id": "tech_close_below_200sma",
        "metric": "close_vs_200sma",
        "observed_value": comparison - 100.0,
        "comparison_value": comparison,
        "direction": "below",
        "timeframe": "3-6 months",
        "source_refs": ["market_data:2026-11-04"],
        "supports_action": True,
    }
    return {"technical_evidence": json.dumps([technical.validate(
        technical.TechnicalEvidence.from_dict(item)
    ).to_dict()])}


def test_the_pm_level_is_checked_against_the_verified_evidence():
    from tradingagents.agents.managers.portfolio_manager import _technical_mismatches

    state = _state_with(7794.0)

    assert _technical_mismatches("The 200-day SMA at 7,794 held.", state) == []
    # The 2026-11-04 run printed 7,884 for the same level.
    assert _technical_mismatches("The 200-day SMA at 7,884 held.", state)


def test_an_unverified_item_does_not_supply_a_level():
    from tradingagents.agents.managers.portfolio_manager import _technical_mismatches

    state = {"technical_evidence": json.dumps([{
        "evidence_id": "tech_close_below_200sma", "observed_value": 8037.0,
        "comparison_value": 7794.0, "direction": "below",
        "verification_status": "REJECTED",
    }])}

    assert _technical_mismatches("The 200-day SMA at 7,884 held.", state) == []


def test_a_consistent_reading_verifies():
    result = technical.validate(_item())

    assert result.verification_status == technical.VERIFIED


def test_a_generic_metric_label_is_normalised_from_the_stable_id():
    result = technical.validate(_item(metric="close"))

    assert result.verification_status == technical.VERIFIED
    assert result.metric == "close_vs_50sma"


def test_a_id_whose_direction_contradicts_its_numbers_is_rejected():
    result = technical.validate(_item(direction="above"))

    assert result.verification_status.startswith(technical.UNVERIFIED)
    assert "asserts below" in result.verification_status


def test_the_market_subgraph_returns_the_structured_evidence_channel():
    from tradingagents.graph.analyst_execution import ANALYST_NODE_SPECS

    # Without this output key the parent state loses every stable evidence id.
    assert ("technical_evidence", str) in ANALYST_NODE_SPECS["market"].extra_output


def test_numbers_that_do_not_support_the_claim_are_rejected():
    result = technical.validate(
        _item(observed_value=11000.0)          # above the 50 SMA
    )

    assert result.verification_status.startswith(technical.UNVERIFIED)
    assert "does not support" in result.verification_status


def test_an_unknown_id_is_rejected():
    result = technical.validate(_item(evidence_id="tech_vibes_good"))

    assert result.verification_status.startswith(technical.UNVERIFIED)
    assert "unknown evidence id" in result.verification_status


def test_a_missing_source_or_timeframe_is_rejected():
    assert technical.validate(_item(source_refs=[])).verification_status.startswith(
        technical.UNVERIFIED
    )
    assert technical.validate(_item(timeframe="")).verification_status.startswith(
        technical.UNVERIFIED
    )


def test_the_block_is_removed_from_the_reader_facing_report():
    report = (
        "Trend is down.\n\n"
        "TECHNICAL_EVIDENCE: "
        + json.dumps([_item().to_dict()])
        + "\n"
    )

    text, items = technical.parse(report)

    assert "TECHNICAL_EVIDENCE" not in text
    assert text.strip() == "Trend is down."
    assert len(items) == 1
    assert items[0].verification_status == technical.VERIFIED


def test_only_verified_items_render_for_the_manager():
    report = (
        "Trend is down.\nTECHNICAL_EVIDENCE: "
        + json.dumps([
            _item().to_dict(),
            _item(evidence_id="tech_vibes_good").to_dict(),
        ])
        + "\n"
    )

    _text, items = technical.parse(report)
    block = technical.render(items)

    assert "tech_close_below_50sma" in block
    assert "tech_vibes_good" not in block

def test_a_close_that_differs_from_the_controlling_price_is_unverified():
    result = technical.validate(_item(), reference_price=4512.0)
    assert result.verification_status.startswith("UNVERIFIED")
    assert "controlling price" in result.verification_status


def test_a_close_at_the_controlling_price_is_verified():
    result = technical.validate(
        _item(observed_value=4512.0), reference_price=4512.0
    )
    assert result.verification_status == "VERIFIED"


def _relative_item(**overrides):
    base = {
        "evidence_id": "tech_excess_return_5d_above",
        "metric": "excess_return_5d",
        "observed_value": 17.31,
        "comparison_value": 1.89,
        "direction": "above",
        "timeframe": "5 sessions to 2026-11-26",
        "source_refs": ["market_data:2026-11-26"],
        "benchmark": "TWSE Index",
        "benchmark_return": 1.89,
    }
    base.update(overrides)
    return technical.TechnicalEvidence.from_dict(base)


def test_a_relative_excess_item_verifies_against_its_benchmark():
    result = technical.validate(_relative_item())

    assert result.verification_status == technical.VERIFIED
    assert "vs TWSE Index" in technical.render([result])


@pytest.mark.parametrize("window", ["1m", "3m", "6m"])
def test_every_relative_window_is_in_the_catalogue(window):
    result = technical.validate(
        _relative_item(
            evidence_id=f"tech_excess_return_{window}_above",
            metric=f"excess_return_{window}",
        )
    )

    assert result.verification_status == technical.VERIFIED


def test_a_beta_adjusted_item_must_reconcile_the_multiplication():
    item = _relative_item(
        evidence_id="tech_beta_adjusted_excess_5d_above",
        metric="beta_adjusted_excess_5d",
        comparison_value=2.93,
        beta=1.55,
        beta_observations=252,
        beta_r2=0.51,
    )
    assert technical.validate(item).verification_status == technical.VERIFIED

    broken = _relative_item(
        evidence_id="tech_beta_adjusted_excess_5d_above",
        metric="beta_adjusted_excess_5d",
        comparison_value=1.89,
        beta=1.55,
        beta_observations=252,
    )
    assert technical.validate(broken).verification_status.startswith(technical.UNVERIFIED)
    assert "reconcile" in technical.validate(broken).verification_status


def test_a_relative_item_without_a_benchmark_is_rejected():
    result = technical.validate(_relative_item(benchmark=""))

    assert result.verification_status.startswith(technical.UNVERIFIED)
    assert "benchmark" in result.verification_status


def test_a_beta_adjusted_item_with_too_few_observations_is_rejected():
    result = technical.validate(
        _relative_item(
            evidence_id="tech_beta_adjusted_excess_5d_above",
            metric="beta_adjusted_excess_5d",
            comparison_value=2.93,
            beta=1.55,
            beta_observations=30,
        )
    )

    assert result.verification_status.startswith(technical.UNVERIFIED)
    assert "60 observations" in result.verification_status


def test_the_reporting_summary_renders_the_relative_table():
    from tradingagents import reporting

    excess = technical.validate(_relative_item())
    adjusted = technical.validate(
        _relative_item(
            evidence_id="tech_beta_adjusted_excess_5d_above",
            metric="beta_adjusted_excess_5d",
            comparison_value=2.93,
            beta=1.55,
            beta_observations=252,
            beta_r2=0.51,
        )
    )
    state = {
        "technical_evidence": json.dumps(
            [excess.to_dict(), adjusted.to_dict()]
        )
    }

    block = reporting._relative_momentum_section(state)

    assert "Relative momentum" in block
    assert "TWSE Index" in block
    assert "5 sessions" in block
    assert "1.55" in block
