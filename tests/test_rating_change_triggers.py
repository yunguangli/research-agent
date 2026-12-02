"""Rating-change triggers are structured inputs; valuation outputs are rejected."""

from __future__ import annotations

from types import SimpleNamespace

from tradingagents.agents.schemas import (
    PortfolioDecision,
    PortfolioRating,
    RatingChangeTrigger,
    render_pm_decision,
)
from tradingagents.research import triggers


def test_a_valuation_output_is_not_a_trigger_metric():
    for metric in ("fair_value", "Modelled band floor 3,081", "price target", "P/E"):
        assert triggers.is_valuation_output(metric) is True, metric
    for metric in ("revenue", "operating margin", "DSO", "inventory days"):
        assert triggers.is_valuation_output(metric) is False, metric


def test_structured_triggers_split_into_kept_and_rejected():
    kept, rejected = triggers.clean_rating_change_triggers([
        SimpleNamespace(metric="revenue"),
        SimpleNamespace(metric="fair_value"),
        SimpleNamespace(metric="DSO"),
    ])
    assert [item.metric for item in kept] == ["revenue", "DSO"]
    assert [item.metric for item in rejected] == ["fair_value"]


def test_a_structured_trigger_renders_with_its_comparator_and_threshold():
    decision = PortfolioDecision(
        rating=PortfolioRating.HOLD,
        executive_summary="Wait for evidence.",
        investment_thesis="The range is an output, not a trigger.",
        rating_change_triggers=[
            RatingChangeTrigger(
                direction="DOWNGRADE",
                metric="revenue",
                comparator="FALLS_BELOW",
                threshold=70.0,
                unit="USD_bn",
                period="FY2027",
            )
        ],
    )
    text = render_pm_decision(decision)
    assert "Rating-change triggers" in text
    assert "revenue FALLS_BELOW 70" in text
