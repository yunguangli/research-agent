"""The PM completes its structured decision instead of publishing blanks."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

from tradingagents.agents.managers.portfolio_manager import (
    _complete_fair_value_base,
    _merge_completed_fields,
    _missing_decision_fields,
    _normalize_actions,
    create_portfolio_manager,
)
from tradingagents.agents.schemas import (
    DecisionCompletion,
    DecisionConfidence,
    DecisionTrigger,
    FundamentalView,
    HolderAction,
    NewInvestorAction,
    PortfolioDecision,
    PortfolioRating,
    TimingView,
    ValuationView,
    render_pm_decision,
)


def _decision(**overrides) -> PortfolioDecision:
    values = {
        "rating": PortfolioRating.BUY,
        "executive_summary": (
            "Initiate with a starter tranche; existing holders should add; "
            "size is capped by ATR and beta; earnings are accelerating."
        ),
        "investment_thesis": "Valuation is at the floor of the modelled band.",
        "fair_value_low": 100.0,
        "fair_value_high": 200.0,
        "controlling_low_source_id": "pe_model_band_v1",
        "controlling_high_source_id": "pe_model_band_v1",
    }
    values.update(overrides)
    return PortfolioDecision(**values)


def test_missing_fields_are_recovered_from_the_narrative_and_plan():
    state = {
        "investment_plan": (
            "**Forecast revision triggers**: Q4 revenue below guide.\n"
            "**Rating review triggers**: a close above the 200-day average.\n"
            "**Thesis invalidation**: a Q4 gross-margin break.\n"
        )
    }
    decision = _decision()

    fields = _missing_decision_fields(
        decision,
        state,
        f"{decision.executive_summary} {decision.investment_thesis}",
    )

    assert "fair_value_base" in fields
    assert "new_investor_action" in fields
    assert "existing_holder_action" in fields
    assert "technical_timing" in fields
    assert "earnings_revision_view" in fields
    assert "position_size_constraint" in fields
    assert "forecast_revision_triggers" in fields
    assert "rating_review_triggers" in fields
    assert "thesis_invalidation_triggers" in fields
    assert "upgrade_evidence" in fields
    assert "downgrade_evidence" in fields


def test_a_completion_retry_cannot_change_the_rating_or_the_range():
    original = _decision()
    corrected = _decision(
        rating=PortfolioRating.SELL,
        fair_value_low=1.0,
        fair_value_base=150.0,
        fair_value_high=2.0,
        new_investor_action=NewInvestorAction.INITIATE,
        existing_holder_action=HolderAction.ADD,
        technical_timing=TimingView.UNFAVORABLE,
        earnings_revision_view="Rising",
        position_size_constraint="ATR and beta",
        fundamental_view=FundamentalView.POSITIVE,
        valuation_view=ValuationView.ATTRACTIVE,
        confidence=DecisionConfidence.MEDIUM,
        forecast_revision_triggers=[
            DecisionTrigger(
                trigger_type="FORECAST_REVISION_TRIGGER",
                description="Q4 revenue below guide.",
            )
        ],
    )

    merged = _merge_completed_fields(
        original,
        corrected,
        [
            "fair_value_base",
            "new_investor_action",
            "existing_holder_action",
            "technical_timing",
            "earnings_revision_view",
            "position_size_constraint",
            "fundamental_view",
            "valuation_view",
            "confidence",
            "forecast_revision_triggers",
        ],
    )

    assert merged.rating == PortfolioRating.BUY
    assert merged.fair_value_low == 100.0
    assert merged.fair_value_high == 200.0
    assert merged.fair_value_base == 150.0
    assert merged.new_investor_action == NewInvestorAction.INITIATE
    assert merged.existing_holder_action == HolderAction.ADD
    assert merged.technical_timing == TimingView.UNFAVORABLE
    assert merged.earnings_revision_view == "Rising"
    assert merged.position_size_constraint == "ATR and beta"
    assert merged.forecast_revision_triggers


def test_actions_are_derived_from_the_rating_when_the_pm_left_them_empty():
    buy = _decision()
    buy_notes = _normalize_actions(buy)
    assert buy.new_investor_action == NewInvestorAction.INITIATE
    assert buy.existing_holder_action == HolderAction.ADD
    assert buy_notes

    hold = _decision(rating=PortfolioRating.HOLD)
    hold_notes = _normalize_actions(hold)
    assert hold.new_investor_action == NewInvestorAction.WAIT
    assert hold.existing_holder_action == HolderAction.HOLD
    assert hold_notes

    sell = _decision(rating=PortfolioRating.SELL)
    sell_notes = _normalize_actions(sell)
    assert sell.new_investor_action == NewInvestorAction.AVOID
    assert sell.existing_holder_action == HolderAction.REDUCE
    assert sell_notes


def test_a_missing_base_uses_the_band_midpoint_and_its_source():
    decision = _decision()

    notes = _complete_fair_value_base(decision)

    assert decision.fair_value_base == 150.0
    assert decision.controlling_base_source_id == "pe_model_band_v1"
    assert notes


def test_the_renderer_never_publishes_base_not_stated_for_a_range():
    text = render_pm_decision(_decision())

    assert "**Fair Value**: 100\u2013200 (base 150)" in text
    assert "not stated" not in text


def test_a_zero_range_is_unavailable_not_a_zero_fair_value():
    decision = _decision(fair_value_low=0.0, fair_value_high=0.0)

    text = render_pm_decision(decision)
    notes = _complete_fair_value_base(decision)

    assert "0\u20130" not in text
    assert "**Price Target**: not provided" in text
    assert "**Valuation status**: unavailable" in text
    assert decision.fair_value_base is None
    assert notes == []


def test_a_malformed_field_does_not_discard_the_fields_that_validated(caplog):
    original = _decision()

    class Completion:
        def model_dump(self):
            return {
                "new_investor_action": "Initiate",
                # Not a trigger object at all: this field must be rejected
                # without discarding the action that validated.
                "forecast_revision_triggers": ["revenue below guide"],
            }

    merged = _merge_completed_fields(
        original,
        Completion(),
        ["new_investor_action", "forecast_revision_triggers"],
    )

    # The action validates and is kept; the trigger is rejected and logged.
    assert merged.new_investor_action == NewInvestorAction.INITIATE
    assert merged.forecast_revision_triggers == []
    assert "completion field forecast_revision_triggers rejected" in caplog.text


def test_an_existing_base_inside_the_band_takes_the_band_source():
    decision = _decision(fair_value_base=150.0)

    notes = _complete_fair_value_base(decision)

    assert decision.controlling_base_source_id == "pe_model_band_v1"
    assert notes


def test_a_base_outside_the_band_is_replaced_by_the_midpoint():
    decision = _decision(fair_value_base=500.0)

    _complete_fair_value_base(decision)

    assert decision.fair_value_base == 150.0


def test_the_completion_schema_holds_only_the_fillable_fields():
    assert set(DecisionCompletion.model_fields) == {
        "fair_value_base",
        "earnings_revision_view",
        "position_size_constraint",
        "technical_timing",
        "new_investor_action",
        "existing_holder_action",
        "forecast_revision_triggers",
        "rating_review_triggers",
        "thesis_invalidation_triggers",
        "upgrade_evidence",
        "downgrade_evidence",
    }


def test_the_pm_completes_its_schema_from_the_decision_and_plan():
    original = _decision()
    corrected = _decision(
        fair_value_base=150.0,
        new_investor_action=NewInvestorAction.INITIATE,
        existing_holder_action=HolderAction.ADD,
        technical_timing=TimingView.UNFAVORABLE,
        earnings_revision_view="Rising",
        position_size_constraint="ATR and beta",
        confidence=DecisionConfidence.MEDIUM,
        forecast_revision_triggers=[
            DecisionTrigger(
                trigger_type="FORECAST_REVISION_TRIGGER",
                description="Q4 revenue below guide.",
            )
        ],
        rating_review_triggers=[
            DecisionTrigger(
                trigger_type="RATING_REVIEW_TRIGGER",
                description="A close above the 200-day average.",
            )
        ],
        thesis_invalidation_triggers=[
            DecisionTrigger(
                trigger_type="THESIS_INVALIDATION_TRIGGER",
                description="A Q4 gross-margin break.",
            )
        ],
    )
    calls = {"count": 0}

    def invoke(_prompt):
        calls["count"] += 1
        return original if calls["count"] == 1 else corrected

    structured = MagicMock()
    structured.invoke.side_effect = invoke
    llm = MagicMock()
    llm.with_structured_output.return_value = structured
    state = {
        "company_of_interest": "TEST",
        "trade_date": "2026-01-01",
        "market_report": "m",
        "sentiment_report": "",
        "news_report": "",
        "fundamentals_report": "f",
        "investment_debate_state": {"challenge_history": "", "history": ""},
        "investment_plan": (
            "**Forecast revision triggers**: Q4 revenue below guide.\n"
            "**Rating review triggers**: a close above the 200-day average.\n"
            "**Thesis invalidation**: a Q4 gross-margin break.\n"
        ),
        "trader_investment_plan": "trade",
        "risk_debate_state": {
            "history": "",
            "aggressive_history": "",
            "conservative_history": "",
            "neutral_history": "",
            "count": 1,
            "latest_speaker": "Judge",
            "current_aggressive_response": "",
            "current_conservative_response": "",
            "current_neutral_response": "",
        },
        "portfolio_context": "",
        "decision_horizon": "3-6 months",
        "model_status": "VERIFIED",
        "research_model_source": "built",
        "research_fair_value_verified": True,
        "valuation_method_statuses": json.dumps(
            {"pe": "VERIFIED", "ev_ebitda": "VERIFIED"}
        ),
    }

    result = create_portfolio_manager(llm)(state)
    text = result["final_trade_decision"]

    assert "**Rating**: Buy" in text
    assert "**Fair Value**: 100\u2013200 (base 150)" in text
    assert "| New investor | Initiate |" in text
    assert "| Existing holder | Add |" in text
    assert "| Earnings revision | Rising |" in text
    assert "| Position size | ATR and beta |" in text
    assert "**Forecast revision triggers**" in text
    assert "**Thesis invalidation**" in text
