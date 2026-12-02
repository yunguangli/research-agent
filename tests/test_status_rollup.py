"""One roll-up: the weakest controlling check decides the published status."""

from __future__ import annotations

from tradingagents.research import decision_checks


def _state(**overrides) -> dict:
    state = {
        "model_status": "VERIFIED",
        "research_model_source": "reused",
        "run_purpose": "production",
        "operating_model_status": "VERIFIED",
        "eps_model_status": "VERIFIED",
        "valuation_status": "VERIFIED",
        "operating_model_confidence": "VERIFIED",
        "sensitivity_model_status": "VERIFIED",
        "model_node_sensitivity_status": "VERIFIED",
        "economic_driver_mapping_status": "COMPLETE",
        "failed_driver_mappings": 0,
        "segment_reconciliation_status": "NOT_REQUIRED",
        "decision_integrity": "validated",
        "decision_status": "FINAL",
        "publication_status": "OK",
        "final_rating": "Hold",
        "action_status": "controlling",
    }
    state.update(overrides)
    return state


def test_a_clean_controlling_set_is_verified_and_production_ready():
    overall, reasons = decision_checks.model_rollup(_state())
    assert overall == "VERIFIED"
    assert reasons == []
    checks = decision_checks.assess(_state())
    assert checks["verified_label_allowed"] is True
    assert checks["production_decision_allowed"] is True


def test_an_unverified_sensitivity_qualifies_the_model():
    state = _state(sensitivity_model_status="UNVERIFIED")
    overall, reasons = decision_checks.model_rollup(state)
    assert overall == "PASS_WITH_QUALIFICATION"
    assert any("sensitivity" in reason for reason in reasons)
    checks = decision_checks.assess(state)
    assert checks["verified_label_allowed"] is False
    assert checks["production_decision_allowed"] is False
    assert checks["decision_integrity"] == "validated"


def test_a_trader_fallback_blocks_production_but_not_the_model_rollup():
    state = _state(trader_status="advisory", action_status="controlling")
    overall, _ = decision_checks.model_rollup(state)
    assert overall == "VERIFIED"
    checks = decision_checks.assess(state)
    assert checks["production_ready"] is False
    assert checks["production_decision_allowed"] is False
    assert checks["non_controlling_fallbacks"] == ["Trader"]
    # The Trader is appendix-only: it does not degrade the PM's process check.
    assert checks["decision_process_check"] == "PASS"


def test_a_controlling_component_failure_blocks_the_model():
    state = _state(operating_model_status="UNVERIFIED")
    overall, reasons = decision_checks.model_rollup(state)
    assert overall == "FAILED"
    assert any("operating model" in reason for reason in reasons)


def test_qualification_reasons_are_named_once_per_flag():
    state = _state(
        operating_model_confidence="DEGRADED",
        driver_metadata_status="MATERIAL_GAPS",
        driver_metadata_gaps=10,
        trader_status="advisory",
    )
    checks = decision_checks.assess(state)
    assert checks["overall_model_status"] == "PASS_WITH_QUALIFICATION"
    assert checks["production_ready"] is False
    reasons = "; ".join(checks["production_reasons"])
    assert "operating-model confidence" in reasons
    assert "driver metadata" in reasons
    assert "Trader output is advisory" in reasons
    assert checks["decision_process_check"] == "PASS"
    assert checks["non_controlling_fallbacks"] == ["Trader"]


def test_non_controlling_failures_publish_with_a_qualification():
    """The 2383 pattern: later-period rows and mappings fail, control passes."""
    state = _state(
        sensitivity_model_status="UNVERIFIED",
        controlling_sensitivity_status="VERIFIED",
        economic_driver_mapping_status="PARTIAL",
        failed_driver_mappings=3,
        segment_reconciliation_status="INCOMPLETE",
    )
    overall, reasons = decision_checks.model_rollup(state)
    assert overall == "PASS_WITH_QUALIFICATION"
    assert not any("blocking" in reason.lower() for reason in reasons)
    assert decision_checks.failing_controls(state) == []
    checks = decision_checks.assess(state)
    assert checks["overall_model_status"] == "PASS_WITH_QUALIFICATION"
    assert checks["production_decision_allowed"] is False


def test_a_stored_status_is_an_output_not_an_input():
    state = _state(overall_model_status="PASS_WITH_QUALIFICATION")
    overall, _ = decision_checks.effective_rollup(state)
    assert overall == "VERIFIED"
    checks = decision_checks.assess(state)
    assert checks["production_ready"] is True

def test_a_decision_check_failure_qualifies_the_model_not_fails_it():
    """A failed decision audit is a decision qualification, not a model failure.

    The 2383.TW run had SOURCE=PASS, MODEL=PASS_WITH_QUALIFICATION and
    DECISION=FAIL; the aggregate verdict then failed the model and withheld a
    verified rating. The model checks are the only ones that may do that.
    """
    import json

    state = _state(
        sensitivity_model_status="UNVERIFIED",
        verification_status="FAIL",
        verification_checks=json.dumps({
            "checks": [
                {"name": "SOURCE_CHECK", "outcome": "PASS", "reasons": []},
                {
                    "name": "MODEL_CHECK",
                    "outcome": "PASS_WITH_QUALIFICATION",
                    "reasons": ["dependent outputs suppressed: sensitivity"],
                },
                {
                    "name": "DECISION_CHECK",
                    "outcome": "FAIL",
                    "reasons": [
                        "the decision audit failed: no confirmation condition is stated"
                    ],
                },
            ],
            "overall": "FAIL",
        }),
    )
    overall, reasons = decision_checks.model_rollup(state)
    assert overall == "PASS_WITH_QUALIFICATION"
    assert any("decision check failed" in reason for reason in reasons)
    checks = decision_checks.assess(state)
    assert checks["overall_model_status"] == "PASS_WITH_QUALIFICATION"
    assert checks["decision_process_check"] == "DEGRADED"
    assert checks["production_decision_allowed"] is False


def test_a_model_check_failure_still_fails_the_model():
    """A real model-verification failure remains fail-closed."""
    import json

    state = _state(
        verification_status="FAIL",
        verification_checks=json.dumps({
            "checks": [
                {"name": "SOURCE_CHECK", "outcome": "PASS", "reasons": []},
                {
                    "name": "MODEL_CHECK",
                    "outcome": "FAIL",
                    "reasons": ["an accepted correction did not reach the model"],
                },
                {"name": "DECISION_CHECK", "outcome": "PASS", "reasons": []},
            ],
            "overall": "FAIL",
        }),
    )
    overall, reasons = decision_checks.model_rollup(state)
    assert overall == "FAILED"
    assert any("verification failed" in reason for reason in reasons)

def test_a_documentation_only_decision_audit_is_not_a_failed_audit():
    import json

    from tradingagents.graph.trading_graph import _audit_failed

    documentation_only = {
        "decision_audit_result": json.dumps({
            "validation_passed": False,
            "substantive_failures": [],
            "documentation_failures": ["no confirmation condition is stated"],
            "documentation_blocking": False,
        })
    }
    assert _audit_failed(documentation_only) is False
    substantive = {
        "decision_audit_result": json.dumps({
            "validation_passed": False,
            "substantive_failures": ["the reasoning uses suppressed figures"],
            "documentation_failures": [],
        })
    }
    assert _audit_failed(substantive) is True

def test_a_decisive_decision_check_failure_withholds_the_model():
    import json

    state = _state(
        verification_status="FAIL",
        verification_checks=json.dumps({
            "checks": [{
                "name": "DECISION_CHECK",
                "outcome": "FAIL",
                "reasons": ["eps_fy28: plausible variation changes the HOLD decision"],
                "details": {"decisive": True, "blocking": False},
            }],
            "overall": "FAIL",
        }),
    )
    overall, reasons = decision_checks.model_rollup(state)
    assert overall == "FAILED"
    assert any("decision check failed" in reason for reason in reasons)

def test_a_configured_band_floor_policy_can_fail_a_long_call():
    from tradingagents.dataflows.config import set_config
    from tradingagents.research import verification

    set_config({"buy_min_band_floor_pct": 0.0})
    result = verification.decision_check(
        action="Buy",
        fair_value_low=90.0,
        fair_value_mid=100.0,
        fair_value_high=110.0,
        price=100.0,
    )

    assert result.outcome == verification.FAIL
    assert result.details["blocking"] is True


def test_the_band_floor_policy_is_a_qualification_when_not_configured():
    from tradingagents.dataflows.config import set_config
    from tradingagents.research import verification

    set_config({"buy_min_band_floor_pct": None})
    result = verification.decision_check(
        action="Buy",
        fair_value_low=90.0,
        fair_value_mid=100.0,
        fair_value_high=110.0,
        price=100.0,
    )

    assert result.outcome == verification.QUALIFIED
    assert result.details["blocking"] is False
