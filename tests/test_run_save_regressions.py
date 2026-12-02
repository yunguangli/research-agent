"""Regressions for the 2026-11-25 2383.TW run: a blocked report must still save.

Three defects combined to produce "model marks remain in the rendered report"
and two false-positive publication blockers. Every assertion is universal; the
fixtures are inert past-report strings, never a ticker branch in production code.
"""

from __future__ import annotations

from tradingagents import reporting
from tradingagents.graph.trading_graph import downgrade_blocking_corrections
from tradingagents.research import evidence, publication_gate, verification
from tradingagents.research.schemas import ModelSpec

# The exact sentence that triggered the false-positive benchmark finding.
CADENCE = (
    "Monitoring cadence: monthly revenue releases (October, November, December) "
    "against the ~23.8bn/month implied by the model's [[71.5]] Q4 build; "
    "FY2026 results for operating cash flow and a beat/miss read-through."
)


def _spec() -> ModelSpec:
    return ModelSpec.from_dict({
        "ticker": "TEST", "company": "Test", "currency": "CCY", "unit": "CCY_bn",
        "fiscal_year_end_month": 12, "periods": [], "actuals": {}, "guidance": {},
        "forecast": {"FY2026": {"revenue": 212.8}}, "bridges": [], "share_bases": [],
        "valuation": {"price": 100.0, "fair_value_multiple_low": 10.0,
                      "fair_value_multiple_high": 20.0},
    })


def test_a_monitoring_cadence_mention_does_not_block_publication():
    """'beat/miss' in a plan is not a claim that a beat occurred."""
    state = {
        "investment_plan": CADENCE,
        "final_trade_decision": "**Rating**: Hold",
        "benchmark_records": "[]",
        "publication_status": "OK",
    }
    reasons = publication_gate.validate(state, spec=_spec(), executive_summary="")
    assert not any("BENCHMARK" in reason for reason in reasons), reasons


def test_a_finding_never_quotes_raw_model_marks():
    findings = evidence.claim_findings(
        "The company guidance of 212.8 is our own [[71.5]] Q4 build.", _spec()
    )
    for finding in findings:
        assert "[[" not in finding and "]]" not in finding, finding


def test_a_blocked_report_with_marks_in_its_reasons_still_saves(tmp_path):
    """The exact renderer failure: a finding quoted a [[...]] model mark."""
    state = {
        "trade_date": "2026-11-25",
        "publication_status": "BLOCKED",
        "publication_reasons": [
            'BENCHMARK: a beat/miss claim has no stored, source-referenced benchmark: '
            '"Monitoring cadence: monthly revenue releases (October, November, '
            'December) against the ~23.8bn/month implied by the model\'s [[71.5]] '
            'Q4 build; FY2026 results for operating cash flo"',
            "MODEL_STATUS: a controlling validation failed; publication is blocked",
        ],
        "final_trade_decision": "**Rating**: Hold",
        "fundamentals_report": "Reported revenue.",
    }
    path = reporting.write_report_tree(state, "TEST", tmp_path / "report", html=False)
    assert path.exists()
    main = (tmp_path / "report" / "complete_report.md").read_text(encoding="utf-8")
    assert "[[" not in main and "]]" not in main
    assert "Validation status" in main
    assert "VALIDATION_STATUS: FAILED" in main


def test_the_header_never_prints_raw_model_marks():
    state = {
        "publication_status": "BLOCKED",
        "publication_reasons": ["a finding quoting the model's [[71.5]] Q4 build"],
        "final_trade_decision": "**Rating**: Hold",
    }
    header = reporting._header("TEST", state, None)
    assert "[[" not in header and "]]" not in header


def test_an_unverified_blocking_correction_is_downgraded_to_material():
    corrections = [{
        "challenge_type": "period_mapping",
        "severity": "blocking",
        "status": "UNRESOLVED",
    }]
    assert downgrade_blocking_corrections(corrections) == 1
    assert corrections[0]["severity"] == "material"


def test_a_verified_or_non_blocking_correction_is_not_touched():
    corrections = [
        {"severity": "blocking", "status": "ACCEPTED"},
        {"severity": "material", "status": "UNRESOLVED"},
    ]
    assert downgrade_blocking_corrections(corrections) == 0
    assert corrections[0]["severity"] == "blocking"


def test_a_material_correction_qualifies_source_check_instead_of_failing_it():
    result = verification.source_check(
        model_status="VERIFIED",
        unresolved=[{"severity": "material", "challenge_type": "period_mapping"}],
    )
    assert result.outcome != verification.FAIL
    result = verification.source_check(
        model_status="VERIFIED",
        unresolved=[{"severity": "blocking", "challenge_type": "period_mapping"}],
    )
    assert result.outcome == verification.FAIL
