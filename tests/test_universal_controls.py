"""Universal, deterministic controls: no ticker, market, currency or sector branch.

Past reports are used only as inert fixtures. Every assertion here exercises a
pure function over a synthetic spec/state/config; nothing needs a network or an
LLM. The 21 sentences in the 17:01 fixture are legitimate prose that must not
appear as evidence-classification problems in 1c_audit.
"""

from __future__ import annotations

import json
from pathlib import Path

from tradingagents.dataflows.config import set_config
from tradingagents.research import (
    classification,
    contracts,
    evidence,
    numeric_claims,
)
from tradingagents.research.schemas import ModelSpec

FIXTURE = (
    Path(__file__).parent / "fixtures" / "reports"
    / "2383.TW_20261124_170101" / "claims.json"
)


def _spec(**overrides) -> ModelSpec:
    data = {
        "ticker": "TEST",
        "company": "Test Corp",
        "currency": "CCY",
        "unit": "CCY_bn",
        "fiscal_year_end_month": 12,
        "periods": [],
        "actuals": {"FY2025": {"revenue": 141.2, "operating_profit": 30.0}},
        # No structured full-year guidance: quarterly guidance lives in the
        # corpus, which is NOT the same as "the company issued no guidance".
        "guidance": {},
        "guidance_meta": {},
        "forecast": {
            "FY2026": {"revenue": 212.8, "operating_profit": 61.69, "net_profit": 47.46},
            "FY2027": {"revenue": 292.6, "operating_profit": 101.0},
        },
        "quarterly": {"Q3 FY2026": {"revenue": 60.5}},
        "source_actuals": {"Q3 FY2026": {"revenue": 60.5}},
        "bridges": [],
        "share_bases": [],
        "valuation": {
            "price": 100.0,
            "fair_value_multiple_low": 14.0,
            "fair_value_multiple_high": 24.0,
            "price_source": "VERIFIED_CLOSE",
        },
    }
    data.update(overrides)
    return ModelSpec.from_dict(data)


# ---------------------------------------------------------------------------
# A1 / 1c_audit cleanliness
# ---------------------------------------------------------------------------

def test_every_legitimate_guidance_sentence_is_clean():
    """The 21 false-positive rows from the clean run produce no findings."""
    sentences = json.loads(FIXTURE.read_text(encoding="utf-8"))["sentences"]
    spec = _spec()

    assert len(sentences) >= 20
    for sentence in sentences:
        assert evidence.claim_findings(sentence, spec) == [], sentence


def test_the_whole_prose_block_is_clean_in_one_pass():
    sentences = json.loads(FIXTURE.read_text(encoding="utf-8"))["sentences"]
    text = "\n".join(sentences)
    assert evidence.claim_findings(text, _spec()) == []


def test_a_forecast_presented_as_company_guidance_is_still_flagged():
    """A model forecast figure attributed to full-year guidance is a real defect."""
    spec = _spec()
    sentence = "The company's FY2026 guidance of 212.8 is our own forecast for revenue."
    findings = evidence.claim_findings(sentence, spec)

    assert any("company guidance" in finding for finding in findings), findings


def test_a_negated_disclosure_is_never_rewritten():
    """enforce_forecast_labels must leave a denial byte-identical."""
    spec = _spec()
    text = (
        "There is no full-year company guidance. "
        "For FY2027 there is no company guidance, so the model is an internal "
        "forecast rather than a guidance match."
    )
    rewritten, findings = evidence.enforce_forecast_labels(text, spec)

    assert findings == []
    assert rewritten == text


def test_quarterly_and_exposure_guidance_are_not_company_claims():
    spec = _spec()
    assert evidence.claim_findings("Q4 guidance of +15-20% QoQ revenue.", spec) == []
    assert evidence.claim_findings("Exposure guidance is qualitative.", spec) == []
    assert evidence.claim_findings("Guidance actually given (Q4 only):", spec) == []
    assert evidence.claim_findings("2027 capex guidance >40bn.", spec) == []


def test_consensus_rule_is_config_driven_not_hardcoded():
    """A configurable contributor count or provider decides 'consensus'."""
    spec = _spec(consensus={
        "source": "broker note",
        "periods": {"FY2026": {"revenue": 210.0}},
        "contributor_count": 2,
        "consensus_provider": "",
    })
    _, default_estimate = classification.classify_spec(spec)
    assert default_estimate is not None
    assert default_estimate.is_consensus is False

    set_config({"consensus_min_contributors": 2})
    _, relaxed = classification.classify_spec(spec)
    assert relaxed.is_consensus is True

    spec_provider = _spec(consensus={
        "source": "aggregator",
        "periods": {"FY2026": {"revenue": 210.0}},
        "contributor_count": 1,
        "consensus_provider": "some-recognised-provider",
    })
    set_config({
        "consensus_min_contributors": 99,
        "consensus_providers": ["some-recognised-provider"],
    })
    _, by_provider = classification.classify_spec(spec_provider)
    assert by_provider.is_consensus is True


# ---------------------------------------------------------------------------
# Numeric claim registry: only registered figures are checked
# ---------------------------------------------------------------------------

def test_unmarked_prose_numbers_are_never_checked():
    state = {"trade_date": "2026-11-24", "final_trade_decision": "Revenue was 987.6 and volume 1,234."}
    registry = numeric_claims.build(state, _spec())

    # The prose has numbers, but no [[...]] mark => nothing to validate.
    assert numeric_claims.unmarked_numbers(state["final_trade_decision"])
    assert registry.mark_findings(state["final_trade_decision"]) == []
    assert numeric_claims.validate_marks(state, _spec()) == []


def test_a_marked_figure_not_in_the_registry_is_a_defect():
    state = {
        "trade_date": "2026-11-24",
        "final_trade_decision": "The model target is [[9999.5]].",
    }
    assert numeric_claims.validate_marks(state, _spec())


def test_a_marked_figure_that_is_registered_is_clean():
    state = {
        "trade_date": "2026-11-24",
        "final_trade_decision": "The forecast revenue is [[212.8]].",
    }
    assert numeric_claims.validate_marks(state, _spec()) == []


def test_every_registered_figure_carries_the_required_fields():
    registry = numeric_claims.build(
        {"research_price": 100.0, "trade_date": "2026-11-24"}, _spec()
    )
    assert registry.figures
    for figure in registry.figures:
        record = figure.to_dict()
        for key in ("value", "kind", "period", "unit", "currency", "status",
                    "source_ref", "formula", "lineage_complete"):
            assert key in record
        assert figure.kind in contracts.CLAIM_KINDS


def test_registry_render_is_clean_when_lineage_is_complete():
    registry = numeric_claims.build({}, _spec())
    text = registry.render()
    assert "registered figure" in text
    assert "problem" not in text.lower()


def test_a_single_broker_cannot_be_labelled_consensus_in_the_registry():
    spec = _spec(consensus={
        "source": "one broker",
        "periods": {"FY2026": {"revenue": 210.0}},
        "contributor_count": 1,
    })
    registry = numeric_claims.build({}, spec)
    statuses = {figure.status for figure in registry.figures}
    assert contracts.SINGLE_BROKER_ESTIMATE in statuses
    assert contracts.CONSENSUS not in statuses


# ---------------------------------------------------------------------------
# A3: typed fields and scale-suffixed units for every currency
# ---------------------------------------------------------------------------

def test_scale_suffixed_units_work_for_every_currency():
    from tradingagents.research import input_probe

    for unit in ("CCY_bn", "KRW_m", "HKD_bn", "CNY_mm", "JPY_bn", "EUR_m", "USD"):
        assert input_probe._unit_ok(unit, unit) == "", unit


def test_the_original_thousands_gap_is_still_reported():
    from tradingagents.research import input_probe

    assert "thousands" in input_probe._unit_ok("JPY_k", "JPY_bn")


def test_a_currency_mismatch_is_still_reported():
    from tradingagents.research import input_probe

    assert "not in the model's currency" in input_probe._unit_ok("JPY_bn", "USD_bn")


def test_an_unparseable_unit_is_reported():
    from tradingagents.research import input_probe

    assert "not a known currency unit" in input_probe._unit_ok("bananas", "CCY_bn")


def test_incompatible_typed_division_is_a_hard_error():
    import pytest

    from tradingagents.research import values

    with pytest.raises(TypeError, match="not a defined operation"):
        _ = values.FairValue(3904.0) / values.TradingVolume(92721)
    with pytest.raises(TypeError, match="trading volume is not a per-share value"):
        values.expected_return(values.FairValue(3904.0), values.TradingVolume(92721))


def test_percentage_and_basis_points_are_distinct_types():
    from tradingagents.research import values

    assert values.Percentage(12.5).fraction == 0.125
    assert values.BasisPoints(300).fraction == 0.03
    assert isinstance(values.MarketCap(1e9), values.MarketCap)
    assert abs(values.expected_return(values.FairValue(120.0), values.SharePrice(100.0)) - 0.2) < 1e-9


def test_an_explicit_conversion_claim_is_checked():
    from tradingagents.research import values

    # A wrong "X million, i.e. Y billion" claim is caught.
    assert values.check_conversion_claims("764m, i.e. 7.64bn")
    # A correct conversion passes; a range is not a conversion claim.
    assert values.check_conversion_claims("764m, i.e. 0.764bn") == []
    assert values.check_conversion_claims("28bn or 30bn") == []


# ---------------------------------------------------------------------------
# C1: status roll-up derived from the weakest controlling check
# ---------------------------------------------------------------------------

def _clean_state(**overrides) -> dict:
    state = {
        "model_status": "VERIFIED",
        "overall_model_status": "VERIFIED",
        "decision_status": "FINAL",
        "decision_integrity": "validated",
        "publication_status": "OK",
        "run_purpose": "production",
        "final_rating": "Hold",
        "research_model_source": "reused",
    }
    state.update(overrides)
    return state


def test_a_clean_state_allows_a_production_decision():
    from tradingagents.research import decision_checks

    checks = decision_checks.assess(_clean_state())
    assert checks["decision_safety_check"] == "PASS"
    assert checks["decision_process_check"] == "PASS"
    assert checks["production_decision_allowed"] is True


def test_a_failed_controlling_check_forbids_a_production_decision():
    from tradingagents.research import decision_checks

    checks = decision_checks.assess(_clean_state(
        operating_model_status="FAILED",
    ))
    assert checks["production_decision_allowed"] is False
    assert checks["decision_process_check"] == "DEGRADED"
    assert str(checks["decision_integrity"]).startswith("DEGRADED")


def test_the_do_not_use_warning_is_an_output_not_an_input():
    """A stale banner cannot change a clean run's status in either direction."""
    from tradingagents.research import decision_checks

    checks = decision_checks.assess(_clean_state(
        model_disclosure="these outputs should not be used for investment decisions",
    ))
    assert checks["decision_process_check"] == "PASS"
    assert checks["production_decision_allowed"] is True


def test_a_qualified_check_forbids_the_verified_label():
    from tradingagents.research import decision_checks

    checks = decision_checks.assess(_clean_state(
        overall_model_status="PASS_WITH_QUALIFICATION",
    ))
    assert checks["verified_label_allowed"] is False
    assert checks["production_decision_allowed"] is False


def test_unverified_labels_are_scrubbed_from_the_main_report():
    from tradingagents import reporting

    state = _clean_state(overall_model_status="DEGRADED")
    text = reporting._scrub_unverified_labels(
        "Verified band 3,904-5,639; a verified fair value of 4,772.", state
    )
    assert "Verified band" not in text
    assert "verified fair value" not in text
    assert "Modelled band" in text

    clean = reporting._scrub_unverified_labels("Verified band 10-12.", _clean_state())
    assert "Verified band" in clean


# ---------------------------------------------------------------------------
# A4: market-data validation / price session status
# ---------------------------------------------------------------------------

def _bars(*rows):
    return [dict(zip(("Date", "Open", "High", "Low", "Close", "Volume"), row, strict=False)) for row in rows]


def test_a_clean_session_with_a_second_source_is_a_verified_close():
    from tradingagents.research import price_authority

    bars = _bars(
        ("2026-11-20", 100, 101, 99, 100, 1_000_000),
        ("2026-11-21", 100, 102, 99, 101, 1_100_000),
        ("2026-11-24", 101, 103, 100, 102, 1_200_000),
    )
    result = price_authority.validate_session(
        bars, second_source_close=102.0, daily_limit_pct=10.0
    )
    assert result.verified is True
    assert result.status == contracts.COMPLETE_OFFICIAL_CLOSE
    assert result.technical_reliable is True


def test_a_zero_volume_single_print_is_not_a_verified_close():
    from tradingagents.research import price_authority

    bars = _bars(
        ("2026-11-21", 100, 102, 99, 101, 1_100_000),
        ("2026-11-24", 111, 111, 111, 111, 0),
    )
    result = price_authority.validate_session(bars, second_source_close=111.0)
    assert result.verified is False
    assert result.technical_reliable is False
    assert result.zero_volume or result.single_print
    assert any("unreliable" in line for line in [result.render()])


def test_a_move_near_the_configured_daily_limit_is_flagged():
    from tradingagents.research import price_authority

    bars = _bars(
        ("2026-11-21", 100, 100, 100, 100, 1_000_000),
        ("2026-11-24", 100, 109.6, 100, 109.6, 1_000_000),
    )
    result = price_authority.validate_session(
        bars, second_source_close=109.6, daily_limit_pct=10.0
    )
    assert result.near_limit is True
    assert result.technical_reliable is False


def test_an_unknown_market_never_invents_a_daily_limit():
    from tradingagents.research import price_authority

    bars = _bars(
        ("2026-11-21", 100, 100, 100, 100, 1_000_000),
        ("2026-11-24", 100, 110, 100, 110, 1_000_000),
    )
    result = price_authority.validate_session(bars, second_source_close=110.0)
    assert result.near_limit is False


def test_two_disagreeing_sources_are_unresolved():
    from tradingagents.research import price_authority

    bars = _bars(("2026-11-24", 100, 101, 99, 100, 1_000_000))
    result = price_authority.validate_session(bars, second_source_close=120.0)
    assert result.second_source_agrees is False
    assert result.verified is False
    assert result.technical_reliable is False


def test_a_failed_session_downgrades_the_price_source_label():
    from tradingagents.research import price_authority

    resolution = price_authority.PriceResolution(value=3395.0, source="VERIFIED_CLOSE")
    failed = price_authority.PriceValidation(
        status=contracts.INCOMPLETE, reasons=("zero volume",), zero_volume=True
    )
    downgraded = resolution.with_session(failed)
    assert downgraded.source == "REPORT_PRICE"
    assert downgraded.verified is False
    assert "INCOMPLETE" in price_authority.describe(downgraded)


def test_a_technical_return_is_not_computed_from_an_unreliable_price():
    """The typed per-share check still refuses a volume as a price."""
    from tradingagents.research import price_authority, values

    validation = price_authority.PriceValidation(zero_volume=True)
    assert validation.technical_reliable is False
    with __import__("pytest").raises(TypeError):
        values.expected_return(values.FairValue(3904.0), values.TradingVolume(92721))


# ---------------------------------------------------------------------------
# B2: structured bridge base_kind (never parsed from narrative)
# ---------------------------------------------------------------------------

def _bridge_spec(**overrides) -> ModelSpec:
    data = {
        "ticker": "TEST", "company": "Test", "currency": "CCY", "unit": "CCY_bn",
        "fiscal_year_end_month": 12,
        "periods": [
            {"label": "FY2025", "start": "2025-01-01", "end": "2025-12-31",
             "basis": "actual", "kind": "annual"},
            {"label": "FY2026", "start": "2026-01-01", "end": "2026-12-31",
             "basis": "forecast", "kind": "annual"},
        ],
        "actuals": {"FY2025": {"revenue": 100.0, "operating_profit": 20.0,
                               "net_profit": 12.0}},
        "guidance": {}, "forecast": {}, "quarterly": {},
        "bridges": [{
            "metric": "revenue", "base_period": "FY2025", "target_period": "FY2026",
            "base_value": 100.0, "lines": [{"label": "growth", "value": 12.0}],
            "declared_total": 112.0,
        }],
        "share_bases": [{"name": "basic", "shares_m": 100.0}],
        "valuation": {"price": 100.0, "fair_value_multiple_low": 10.0,
                      "fair_value_multiple_high": 20.0},
    }
    data.update(overrides)
    return ModelSpec.from_dict(data)


def test_a_valid_structured_base_kind_reconciles():
    from tradingagents.research import kernel

    spec = _bridge_spec()
    spec.bridges[0].base_kind = contracts.BASE_SOURCE_ACTUAL
    result = kernel.run(spec)
    assert result.rows


def test_an_unknown_base_kind_is_rejected():
    from tradingagents.research import kernel

    spec = _bridge_spec()
    spec.bridges[0].base_kind = "A_MADE_UP_BASE"
    with __import__("pytest").raises(kernel.ModelError):
        kernel.run(spec)


def test_a_base_value_that_disagrees_with_its_structured_anchor_is_rejected():
    from tradingagents.research import kernel

    spec = _bridge_spec()
    spec.bridges[0].base_kind = contracts.BASE_SOURCE_ACTUAL
    spec.bridges[0].base_value = 292.6
    spec.bridges[0].declared_total = 304.6
    with __import__("pytest").raises(kernel.ModelError):
        kernel.run(spec)


def test_the_bridge_base_sentence_is_rendered_from_structured_fields():
    from tradingagents.research import render

    spec = _bridge_spec()
    spec.bridges[0].base_kind = contracts.BASE_SOURCE_ACTUAL
    text = render.render_bridge_base(spec.bridges[0], spec.unit)
    assert "SOURCE_ACTUAL" in text
    assert "100" in text
    assert "structured base" in text


def test_base_kind_round_trips_through_the_spec_schema():
    from tradingagents.research.schemas import Bridge

    original = _bridge_spec().bridges[0]
    original.base_kind = contracts.BASE_LTM
    restored = Bridge.from_dict(original.to_dict())
    assert restored.base_kind == contracts.BASE_LTM


# ---------------------------------------------------------------------------
# B1: sensitivity propagation reaches expected return
# ---------------------------------------------------------------------------

def test_a_material_shock_must_move_every_downstream_node():
    from tradingagents.research import sensitivity

    good = sensitivity.Sensitivity(
        sensitivity_id="s1", driver="pricing", model_field="op bridge",
        base_assumption=1.0, alternative_assumption=1.2,
        operating_profit_impact=10.0, net_income_impact=6.0, eps_impact=0.6,
        fair_value_impact=12.0, expected_return_impact=0.12,
    )
    assert sensitivity.validate_propagation(good) == []

    broken = sensitivity.Sensitivity(
        sensitivity_id="s2", driver="pricing", model_field="op bridge",
        base_assumption=1.0, alternative_assumption=1.2,
        operating_profit_impact=10.0, net_income_impact=6.0, eps_impact=0.6,
        fair_value_impact=0.0,
    )
    reasons = sensitivity.validate_propagation(broken)
    assert any("fair value" in reason for reason in reasons)


def test_a_failed_propagation_row_blocks_the_decision():
    from tradingagents.research import publication_gate

    state = {"sensitivity_items": json.dumps([{
        "sensitivity_id": "s1", "operating_profit_impact": 10.0,
        "net_income_impact": 6.0, "eps_impact": 0.6, "fair_value_impact": 0.0,
        "decision_eligible": True, "controlling_candidate": True,
    }])}
    rolled = publication_gate.rollup(state)
    assert rolled["decision_use"] == "PROHIBITED"


# ---------------------------------------------------------------------------
# C2 / C3: valuation, rating, renderer completeness, stored benchmark
# ---------------------------------------------------------------------------

def test_only_the_controlling_range_reaches_the_summary():
    from tradingagents.research import valuation_registry

    registry = [
        {"name": "controlling", "status": valuation_registry.CONTROLLING,
         "fair_value_low": 3904.0, "fair_value_high": 5639.0},
        {"name": "rejected", "status": valuation_registry.REJECTED,
         "fair_value_low": 1000.0, "fair_value_high": 2000.0},
    ]
    text = valuation_registry.scrub_summary(
        "Published 3,904-5,639 versus the rejected 1,000-2,000 range.", registry
    )
    assert "3,904-5,639" in text
    assert "1,000-2,000" not in text


def test_a_failed_method_withholds_its_per_share_comparison():
    from tradingagents.research import valuation_registry

    text = valuation_registry.scrub_summary(
        "EV per-share comparison: 120 versus 100.", [],
        {"valuation_method_statuses": {"ev_ebitda": "UNAVAILABLE"}},
    )
    assert "withheld" in text


def test_rating_and_expected_return_band_are_separate_fields():
    from tradingagents.research import recommendation

    result = recommendation.assess({
        "final_rating": "Hold", "decision_basis": "fundamental",
        "new_investor_action": "Wait", "research_price": 100.0,
        "controlling_fair_value_low": 130.0,
        "controlling_fair_value_high": 150.0,
        "decision_integrity": "DEGRADED: unresolved material challenges",
        "unresolved_material": 1,
    })
    assert result["fundamental_view"] == "fundamental"
    assert result["trading_action"] == "Wait"
    assert result["expected_return_band"] == "LONG"
    assert result["override"] is True
    assert result["override_source"] == "SYSTEM_DERIVED"


def test_a_free_text_override_reason_is_rejected():
    from tradingagents.research import recommendation

    assert recommendation.validate_structured_override({
        "override_reasons": "because the thesis is strong"
    })
    assert recommendation.validate_structured_override({
        "override_reasons": ["material unresolved model challenges remain"]
    }) == []


def test_a_bare_verified_fair_value_is_rejected_without_the_qualification():
    from tradingagents.research import assumptions

    assert assumptions.validate_wording("The verified fair value is 4,772.")
    assert assumptions.validate_wording(
        "Mechanically verified; valuation multiple is an analyst assumption."
    ) == []


def test_renderer_blocks_an_unresolved_citation_link():
    from tradingagents import reporting

    reasons = reporting.validate_main_report(
        "## Summary\n\nSee [doc-missing] and [doc-known].\n",
        {"research_model_path": ""},
        document_ids={"doc-known"},
    )
    assert any("unresolved citation link" in reason for reason in reasons)


def test_renderer_blocks_a_raw_internal_label():
    from tradingagents import reporting

    reasons = reporting.validate_main_report(
        "## Summary\n\nTECHNICAL_EVIDENCE: {\"items\": []}\n", {}
    )
    assert any("raw internal label" in reason for reason in reasons)


def test_renderer_required_sections_are_config_driven_not_ticker_specific():
    from tradingagents import config, reporting

    # The mechanism is config-driven; enforcement is a deployment switch.
    assert config.controls()["renderer"]["required_sections_when_model"] == [
        "Assumptions", "Latest-quarter results"
    ]
    clean = reporting.validate_main_report(
        "## Assumptions\n\nStated.\n\n## Latest-quarter results\n\nReported.\n",
        {"research_model_path": "some.json"},
    )
    assert not any("required section" in reason for reason in clean)


def test_a_beat_claim_without_a_stored_benchmark_is_flagged():
    from tradingagents.research import evidence

    assert evidence.benchmark_findings(
        "Revenue of 212.8 beat the benchmark by 15%.",
        {"benchmark_records": []},
    )
    assert evidence.benchmark_findings(
        "A consensus beat cannot be established.",
        {"benchmark_records": []},
    ) == []
    assert evidence.benchmark_findings(
        "Revenue of 212.8 beat the benchmark.",
        {"benchmark_records": None},
    ) == []


def test_a_stored_benchmark_satisfies_the_beat_claim():
    from tradingagents.research import evidence

    records = [{
        "benchmark_type": "CONSENSUS", "value": 210.0, "period": "FY2026",
        "unit": "CCY_bn", "currency": "CCY", "source_ref": "aggregator",
    }]
    assert evidence.benchmark_findings(
        "FY2026 revenue of 212.8 beat the consensus.", {"benchmark_records": records}
    ) == []
