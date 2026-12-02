"""Fixed regression fixture for the publication-control failures.

The report in ``tests/fixtures/reports/2383.TW_20261124_105557`` is *test data*.
Every assertion here exercises a universal module; there is no ticker-specific
branch in production code. Nothing in this file needs a network or an LLM.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tradingagents import reporting
from tradingagents.research import (
    classification,
    model_integrity,
    publication_gate,
    recommendation,
    valuation_registry,
    values,
)
from tradingagents.research.schemas import ModelSpec

FIXTURE = Path(__file__).parent / "fixtures" / "reports" / "2383.TW_20261124_105557" / "claims.json"


def _spec(**overrides) -> ModelSpec:
    data = {
        "ticker": "TEST",
        "company": "Test Corp",
        "currency": "TWD",
        "unit": "TWD_bn",
        "fiscal_year_end_month": 12,
        "periods": [],
        "actuals": {},
        "guidance": {"FY2026": {"revenue": 212.8, "operating_profit": 61.3, "net_profit": 47.7}},
        "forecast": {"FY2026": {"revenue": 213.7}},
        "bridges": [],
        "share_bases": [],
        "valuation": {
            "price": 3395.0,
            "fair_value_multiple_low": 14.0,
            "fair_value_multiple_high": 24.0,
        },
        "consensus": {
            "source": "single broker note dated 2026-11-19",
            "periods": {"FY2026": {"revenue": 212.77}},
        },
    }
    data.update(overrides)
    return ModelSpec.from_dict(data)


def _claims() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_fixture_is_present():
    assert FIXTURE.is_file()
    assert _claims()["ticker"] == "2383.TW"


def test_derived_annual_figures_are_not_company_guidance():
    spec = _spec()
    rows, _ = classification.classify_spec(spec)

    guided_rows = [row for row in rows if row.period == "FY2026" and row.metric == "revenue"]
    assert guided_rows
    assert all(row.data_status != classification.COMPANY_GUIDANCE for row in guided_rows)
    assert all(not row.is_company_guidance for row in guided_rows)
    assert any(row.data_status == classification.DERIVED_ESTIMATE for row in guided_rows)
    statement = classification.benchmark_statement(spec)
    assert "Derived FY2026 estimate" in statement
    assert "company-issued guidance" not in statement


def test_a_cited_guidance_source_is_the_only_path_to_the_label():
    spec = _spec(guidance_meta={"FY2026": {
        "source_reference": "doc-filing p.3", "is_company_guidance": True,
    }})
    rows, _ = classification.classify_spec(spec)
    assert any(row.data_status == classification.COMPANY_GUIDANCE for row in rows)
    assert "company-issued guidance" in classification.benchmark_statement(spec).lower()


def test_a_single_broker_note_is_not_a_consensus():
    spec = _spec()
    _, estimate = classification.classify_spec(spec)

    assert estimate is not None
    assert estimate.estimate_type == "SINGLE_BROKER_ESTIMATE"
    assert estimate.contributor_count == 1
    assert estimate.is_consensus is False
    assert "Selected broker estimate" in classification.consensus_label(spec)
    assert "Consensus" not in classification.consensus_label(spec)


def test_a_named_provider_or_three_contributors_can_be_a_consensus():
    for consensus in (
        {"source": "Bloomberg", "consensus_provider": "Bloomberg", "periods": {}},
        {"source": "three brokers", "contributor_count": 3, "periods": {}},
    ):
        _, estimate = classification.classify_spec(_spec(consensus=consensus))
        assert estimate.is_consensus is True


def test_mislabelled_generated_sections_are_blocked():
    spec = _spec()
    reasons = classification.validate_controlled_labels(
        "Benchmark: company-issued guidance. External consensus (one note).", spec
    )
    assert any("company-issued guidance" in reason for reason in reasons)
    assert any("consensus" in reason for reason in reasons)


def test_displayed_actuals_must_round_from_the_locked_source_layer():
    claims = _claims()["reported_actuals"]["Q3 2026"]
    assert values.within_rounding_tolerance(60.9, claims["revenue"])
    assert values.within_rounding_tolerance(18.7, claims["operating_profit"])
    assert not values.within_rounding_tolerance(60.5, claims["revenue"])
    assert not values.within_rounding_tolerance(18.5, claims["operating_profit"])

    spec = _spec(
        quarterly={"Q3 2026": {"revenue": 60.5, "operating_profit": 18.5}},
        source_actuals={"Q3 2026": claims},
    )
    reasons = classification.validate_source_actuals(spec)
    assert len(reasons) == 2


def test_unit_conversion_is_normalised_before_comparison():
    claims = _claims()["unit_conversion"]
    assert values.to_base(claims["source_value"], claims["source_scale"]) == 764_000_000
    assert values.to_base(claims["correct_value"], claims["correct_scale"]) == 764_000_000
    assert values.Money(764, scale="million") == values.Money(0.764, scale="billion")
    assert values.Money(764, scale="million") != values.Money(7.64, scale="billion")
    reasons = values.check_conversion_claims(claims["stated"])
    assert reasons
    assert "not equivalent" in reasons[0]


def test_a_trading_volume_is_never_a_share_price():
    claims = _claims()["market_data"]
    volume = claims["trading_volume"]
    with pytest.raises(TypeError):
        values.expected_return(values.FairValue(claims["base_fair_value"]),
                               values.TradingVolume(volume))
    assert values.expected_return(
        values.FairValue(4_700), values.SharePrice(claims["current_price"])
    ) > 0
    text = ("A daily close above 3,540-3,560 that holds, explicitly not a "
            "one-price 92,721-share print; second close above 3,795-3,820.")
    assert values.find_volume(text) == volume
    trigger = values.parse_trigger_price(text, volume=volume)
    assert trigger == 3_540
    assert trigger != volume


def test_technical_trigger_does_not_pick_the_volume():
    from tradingagents.agents.managers import portfolio_manager

    class _Decision:
        fair_value_base = 7032.0
        entry_condition = (
            "A daily close above 3,540-3,560 that holds, explicitly not a "
            "one-price 92,721-share print."
        )
        new_investor_action = portfolio_manager.NewInvestorAction.INITIATE

    decision = _Decision()
    note = portfolio_manager._technical_trigger_gate(decision)
    assert note == ""
    assert "-92.4%" not in decision.entry_condition


def test_only_a_controlling_sensitivity_failure_blocks_publication():
    # A failed row that is not a controlling candidate is a qualification, even
    # if an older checkpoint marked it decision-eligible.
    state = {"sensitivity_items": json.dumps([
        {"sensitivity_id": "s1", "verification_status": "SENSITIVITY_PROPAGATION_FAILED",
         "decision_eligible": True, "controlling_candidate": False},
    ])}
    rolled = publication_gate.rollup(state)
    assert rolled["overall_model_status"] == "PASS_WITH_QUALIFICATION"
    assert rolled["decision_use"] == "QUALIFIED"
    assert rolled["blocking_count"] == 0
    assert rolled["qualification_count"] == 1

    # The same failure on a controlling candidate blocks the validated decision.
    state["sensitivity_items"] = json.dumps([
        {"sensitivity_id": "s1", "verification_status": "SENSITIVITY_PROPAGATION_FAILED",
         "decision_eligible": True, "controlling_candidate": True},
    ])
    rolled = publication_gate.rollup(state)
    assert rolled["overall_model_status"] == "FAILED"
    assert rolled["decision_use"] == "PROHIBITED"
    assert rolled["blocking_count"] == 1


def test_a_non_controlling_failure_next_to_a_passing_controlling_check_qualifies():
    state = {"sensitivity_items": json.dumps([
        {
            "sensitivity_id": "controlling_pass",
            "verification_status": "VERIFIED",
            "controlling_candidate": True,
            "net_income_impact": -4.0, "eps_impact": -10.0,
            "fair_value_impact": -200.0,
        },
        {
            "sensitivity_id": "non_controlling_fail",
            "verification_status": "SENSITIVITY_PROPAGATION_FAILED",
            "controlling_candidate": False,
        },
    ])}
    rolled = publication_gate.rollup(state)
    assert rolled["overall_model_status"] == "PASS_WITH_QUALIFICATION"
    assert rolled["weakest_controlling_check"] == "VERIFIED"
    assert rolled["decision_use"] == "QUALIFIED"
    assert rolled["blocking_count"] == 0
    assert rolled["qualification_count"] == 1


def test_a_controlling_failure_names_its_check():
    state = {
        "sensitivity_items": json.dumps([
            {"sensitivity_id": "operating_profit_fy2027_op_price",
             "verification_status": "SENSITIVITY_PROPAGATION_FAILED",
             "controlling_candidate": True},
        ]),
        "model_status": "VERIFIED",
    }
    rolled = publication_gate.rollup(state)
    assert rolled["overall_model_status"] == "FAILED"
    reasons = publication_gate.validate(state)
    assert any("SENSITIVITY_PROPAGATION" in reason for reason in reasons)
    assert any("controlling" in reason for reason in reasons)


def test_exactly_one_valuation_controls_and_rejected_ranges_are_labelled():
    claims = _claims()["valuations"]
    low, high = claims["controlling"]
    state = {
        "controlling_fair_value_low": low,
        "controlling_fair_value_high": high,
        "research_fair_value_low": low,
        "research_fair_value_high": high,
        "final_trade_decision": "**Rating**: Hold\n\nThe base case is rejected as a horizon anchor.",
    }
    registry = valuation_registry.build(state)
    assert valuation_registry.validate(registry) == []
    assert len([item for item in registry if item["status"] == "CONTROLLING"]) == 1

    state["research_fair_value_low"] = 4_200
    state["research_fair_value_high"] = 4_900
    registry = valuation_registry.build(state)
    assert any(item["status"] == "REJECTED" for item in registry)
    summary = "Upside to 4,200-4,900 is substantial."
    assert valuation_registry.rejected_in_summary(summary, registry)
    assert not valuation_registry.rejected_in_summary(
        "The rejected 4,200-4,900 model band is reference only.", registry
    )


def test_recommendation_conflict_requires_structured_reasons():
    state = {
        "published_decision": "HOLD",
        "research_price": 3395.0,
        "controlling_fair_value_low": 4923.0,
        "controlling_fair_value_high": 8439.0,
        "decision_basis": "fundamental",
    }
    result = recommendation.assess(state)
    assert result["implied_return"] is not None
    assert result["consistent"] is False
    assert result["blocked"] is True

    state["unresolved_material"] = 23
    result = recommendation.assess(state)
    assert result["override"] is True
    assert result["override_reasons"]
    assert result["blocked"] is False

    state["decision_basis"] = "technical"
    assert recommendation.assess(state)["blocked"] is False


def test_a_fair_value_above_price_is_not_downgrade_evidence():
    assert recommendation.validate_rating_change_evidence({
        "evidence_to_downgrade": {
            "direction": "DOWNGRADE", "metric": "fair_value",
            "threshold": 4923, "current_price": 3395,
        }
    })


def test_thousand_yen_is_not_relabelled_as_millions():
    from tradingagents.research import balance_sheet, input_probe

    units = [unit for pattern, unit in balance_sheet._UNIT if pattern.search("千円")]
    assert units == ["JPY_k"]
    assert "thousands" in input_probe._unit_ok("JPY_k", "JPY_bn")


def test_final_renderer_rejects_broken_markup():
    assert reporting.validate_rendered("A clean report.", "Another clean section.") == []
    problems = reporting.validate_rendered("Unmatched [[ mark", "A clean section.")
    assert any("[[ ]]" in problem for problem in problems)
    assert any("model marks remain" in problem for problem in problems)
    assert reporting.validate_rendered("{{unresolved}}")  # placeholder
    assert reporting.validate_rendered("TECHNICAL_EVIDENCE: []")


def test_appendix_material_claims_are_deduplicated():
    seen: set[str] = set()
    paragraph = "The strongest bull argument is that " + "high-end CCL mix " * 20
    first = reporting._deduplicate_paragraphs(paragraph, seen)
    second = reporting._deduplicate_paragraphs(paragraph, seen)
    assert first.strip()
    assert second.strip() == ""


def test_publication_gate_catches_the_fixture_failures_together():
    spec = _spec(
        quarterly={"Q3 2026": {"revenue": 60.5, "operating_profit": 18.5}},
        source_actuals={"Q3 2026": _claims()["reported_actuals"]["Q3 2026"]},
    )
    state = {
        "research_package_artifact": "Benchmark: company-issued guidance. External consensus (one note).",
        "benchmark_basis": "company-issued guidance for the guided period",
        "fundamentals_report": _claims()["unit_conversion"]["stated"],
        "final_trade_decision": "**Entry Condition**: A close above 3,540-3,560 on 92,721 shares.",
        "market_report": "one-price print on 92,721 shares",
        "research_price": 3395.0,
    }
    reasons = publication_gate.validate(state, spec=spec)
    assert any("LABEL" in reason for reason in reasons)
    assert any("ACTUAL" in reason for reason in reasons)
    assert any("not equivalent" in reason for reason in reasons)


def test_an_opaque_price_mix_bridge_is_a_qualification_not_a_failure():
    from tradingagents.research.schemas import Bridge, Line

    spec = _spec()
    spec.bridges = [Bridge("revenue", "FY2026", "FY2027", 213.7, [
        Line("AI-server price/mix", 64.07, price_mix=25.0),
    ])]
    result = model_integrity.assess_bridges(spec)
    assert result["status"] == "QUALIFIED"
    assert result["requires_decomposition"] is True
    assert result["issues"]

    spec.bridges[0].lines[0].driver = "like-for-like price effect"
    spec.bridges[0].lines[0].price_mix = None
    assert model_integrity.assess_bridges(spec)["status"] == "VERIFIED"


def test_contractual_language_cannot_exceed_stored_evidence():
    text = "Management says LTAs exceed planned capacity, so capacity is fully contracted."
    assert model_integrity.validate_contractual_language(text, {})
    evidence = [{"signed": "YES", "minimum_volume": 1000, "take_or_pay": "YES"}]
    assert model_integrity.validate_contractual_language(text, {"contract_evidence": evidence}) == []


def test_decision_summary_requires_a_controlling_assumption():
    state = {
        "model_status": "VERIFIED",
        "controlling_valuation_method": "pe",
    }
    summary = model_integrity.build_decision_summary(state, [{
        "name": "Published controlling range", "status": "CONTROLLING",
        "fair_value_low": 4200.0, "fair_value_high": 4900.0,
    }])
    assert summary["controlling_assumption"] == "pe"
    assert summary["base_fair_value"] == 4200.0
    assert model_integrity.validate_decision_summary(summary, state) == []


def test_vendor_precision_differences_are_not_actual_mismatches():
    """The 16:12 run was blocked by three of these false positives."""
    assert values.within_rounding_tolerance(12.734, 12.7398)
    assert values.within_rounding_tolerance(9.872, 9.8734)
    assert values.within_rounding_tolerance(18.6866, 18.6962)
    # A genuine misquote must still fail.
    assert not values.within_rounding_tolerance(60.5, 60.885)
    assert values.within_rounding_tolerance(60.9, 60.885)


def test_a_conjunction_is_not_a_conversion_claim():
    """'no splits, bonus issues or rights issues' is a list, not '764m i.e. 7.64bn'."""
    sentence = (
        "diluted weighted-average 358.55mn for Q3 FY2026; no splits, bonus issues "
        "or rights issues in the period (capital stock 3,583,211 thousand shares, "
        "unchanged since Dec-2025 after the 2025 convertible conversion)."
    )
    assert values.check_conversion_claims(sentence) == []
    # The real defect from the fixture must still be caught.
    assert values.check_conversion_claims("Q3 alone 764m... i.e. 7.64bn")


def test_scientific_notation_is_not_read_as_a_scaled_amount():
    assert values.check_conversion_claims(
        "358.55mn shares and 3.58321e+06 thousand shares are different figures"
    ) == []


def test_blocked_decision_note_does_not_refire_the_gate():
    decision = (
        "**Rating**: Hold\n\n**Publication blocked**: ACTUAL: Q2 FY2026 "
        "operating_profit displays 12.734 against source 12.7398; 358.55mn is "
        "not equivalent to 3.58321e+06thousand. No rating or fair value is published."
    )
    assert "**Publication blocked**" not in publication_gate._strip_blocked_note(decision)
    state = {
        "publication_status": "BLOCKED",
        "final_trade_decision": decision,
        "model_status": "VERIFIED",
        "controlling_fair_value_low": None,
        "controlling_fair_value_high": None,
    }
    reasons = publication_gate.validate(state, spec=None, executive_summary=decision)
    assert not any("not equivalent" in reason for reason in reasons)
    assert not any("controlling ranges" in reason for reason in reasons)


def test_legitimate_empty_brackets_are_not_empty_citations():
    assert reporting.validate_rendered(
        "guidance keys ([]) and quarterly keys (['Q1 FY2026']) do not match",
        '"evidence_required": []',
        "publication_qualifications: []",
        "- [ ] a checklist item",
    ) == []
    # A genuinely empty citation in prose is still rejected.
    assert reporting.validate_rendered("the filing shows [].")


def test_prepare_final_state_does_not_recompute_the_gate_on_a_blocked_state():
    """save_reports calls prepare_final_state a second time; it must be idempotent."""
    from tradingagents.graph.trading_graph import TradingAgentsGraph

    graph = TradingAgentsGraph.__new__(TradingAgentsGraph)
    graph.config = {}
    state = {
        "trade_date": "2026-11-24",
        "final_trade_decision": "**Rating**: Hold",
        "final_rating": "Hold",
        "overall_model_status": "DEGRADED",
        "publication_status": "BLOCKED",
        "publication_gate_reasons": ["EXISTING_BLOCKER"],
        "model_status": "NOT_APPLICABLE",
        "research_model_source": "unavailable",
        "research_model_path": "",
        "investment_debate_state": {},
        "risk_debate_state": {},
    }
    first = graph.prepare_final_state(state, "TEST")
    second = graph.prepare_final_state(first, "TEST")

    assert second["publication_gate_reasons"] == ["EXISTING_BLOCKER"]
    assert second["overall_model_status"] == "DEGRADED"


def test_a_failed_renderer_check_saves_with_a_qualification(tmp_path, monkeypatch):
    from tests.test_publication_renderer import _state

    monkeypatch.setattr(
        reporting, "validate_rendered", lambda *_args: ["boom at line 1: 'x'"]
    )
    target = tmp_path / "saved"
    path = reporting.write_report_tree(_state(), "TEST", target, html=False)
    main = path.read_text(encoding="utf-8")
    assert target.exists()
    assert "REPORT VALIDATION QUALIFICATIONS" in main
    assert "boom at line 1" in main


def test_golden_phrases_are_produced_deterministically():
    spec = _spec()
    rendered = " ".join((
        classification.benchmark_statement(spec),
        classification.guidance_label(spec),
        classification.consensus_label(spec),
    ))
    assert "Derived FY2026 estimate based on reported results and management outlook" in rendered
    assert "not company guidance" in rendered
    assert "Selected broker estimate" in rendered
    assert "External consensus" not in rendered
    assert "company-issued guidance" not in rendered
    assert "764m" not in rendered or "0.764bn" in rendered

def test_unresolved_placeholders_and_section_references_are_blocked():
    problems = reporting.validate_rendered("the base base not stated")
    assert any("duplicated placeholder" in problem for problem in problems)
    problems = reporting.validate_rendered("fair value not stated")
    assert any("unresolved placeholder" in problem for problem in problems)
    problems = reporting.validate_main_report("See Section 9 for the bridge.")
    assert any("unresolved section reference" in problem for problem in problems)

def test_a_duplicated_adjacent_figure_is_a_render_problem():
    problems = reporting.validate_rendered("reported EPS of 107.5 107.5")
    assert any("duplicated adjacent figure" in problem for problem in problems)

def test_a_section_reference_with_a_matching_heading_is_valid():
    text = "## 5. Independent forecast\n\nSee Section 5 for the bridge."
    problems = reporting.validate_main_report(text)
    assert not any("unresolved section reference" in problem for problem in problems)
