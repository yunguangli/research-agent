from types import SimpleNamespace

import pytest

from tradingagents.research import capacity, source_claims
from tradingagents.research.schemas import CapacityRow, ModelError


class _Record:
    def __init__(self, document_id):
        self.document_id = document_id


class _Store:
    def __init__(self, text):
        self.records = [_Record("doc-test")]
        self._text = text

    def list_documents(self, as_of=None):
        return list(self.records)

    def text_of(self, document_id):
        assert document_id == "doc-test"
        return SimpleNamespace(text=self._text)


def _spec(*rows, rationale="", refs=None, controlling_method="pe"):
    return SimpleNamespace(
        fiscal_year_end_month=12,
        capacity_schedule=list(rows),
        valuation=SimpleNamespace(
            ev_ebitda_multiple_rationale=rationale,
            ev_ebitda_multiple_refs=list(refs or []),
            controlling_valuation_method=controlling_method,
        ),
    )


def test_a_capacity_row_whose_year_the_source_does_not_name_is_contradicted():
    store = _Store(
        "--- page 1 ---\n"
        "Laminate (SHTs/month)\n"
        "Total (2026) 5.85 M\n"
        "Total (2027) 8.70 M\n"
    )
    spec = _spec(CapacityRow(
        period="2025-12-31",
        value=5.85,
        basis="YEAR_END",
        source_refs=["doc-test page 1"],
    ))

    findings = source_claims.check_capacity_schedule(spec, store, "2026-11-26")

    assert len(findings) == 1
    assert findings[0]["status"] == source_claims.CONTRADICTED
    assert findings[0]["controlling"] is True
    assert "2025" in findings[0]["reason"]


def test_a_capacity_row_whose_year_is_named_beside_the_value_verifies():
    store = _Store(
        "--- page 1 ---\n"
        "Total (2026) 5.85 M\n"
        "Total (2027) 8.70 M\n"
    )
    spec = _spec(CapacityRow(
        period="2026-12-31",
        value=5.85,
        basis="YEAR_END",
        source_refs=["doc-test page 1"],
    ))

    findings = source_claims.check_capacity_schedule(spec, store, "2026-11-26")

    assert findings[0]["status"] == source_claims.VERIFIED
    assert findings[0]["controlling"] is False


def test_a_capacity_row_with_no_source_is_a_visible_assumption_not_a_block():
    spec = _spec(CapacityRow(
        period="2026-12-31",
        value=5.85,
        basis="YEAR_END",
        source_refs=[],
    ))

    findings = source_claims.check_capacity_schedule(spec, _Store(""), "2026-11-26")

    assert findings[0]["status"] == source_claims.UNVERIFIED
    assert findings[0]["controlling"] is False


def test_a_numeric_citation_beside_no_document_states_is_unsupported():
    spec = _spec(
        rationale=(
            "The 10-15x range is an analyst assumption. "
            "No document states an EV/EBITDA multiple."
        ),
        refs=["doc-test page 1"],
    )

    findings = source_claims.check_valuation_note(spec)

    assert len(findings) == 1
    assert findings[0]["status"] == source_claims.CONTRADICTED
    assert findings[0]["controlling"] is False
    assert findings[0]["check_id"] == "VALUATION_SOURCE"
    assert source_claims.strip_unsupported_refs(
        spec.valuation.ev_ebitda_multiple_rationale,
        spec.valuation.ev_ebitda_multiple_refs,
    ) == []


def test_the_valuation_citation_is_controlling_only_when_ev_ebitda_controls():
    spec = _spec(
        rationale="No document states a peer multiple.",
        refs=["doc-test page 1"],
        controlling_method="ev_ebitda",
    )

    findings = source_claims.check_valuation_note(spec)

    assert findings[0]["controlling"] is True


def test_a_non_controlling_source_contradiction_qualifies_the_model():
    import json

    from tradingagents.research import decision_checks

    state = {
        "model_status": "VERIFIED",
        "research_model_source": "built",
        "operating_model_status": "VERIFIED",
        "eps_model_status": "VERIFIED",
        "valuation_status": "VERIFIED",
        "source_claim_findings": json.dumps([{
            "check_id": "VALUATION_SOURCE",
            "component": "source",
            "controlling": False,
            "status": "CONTRADICTED",
            "reason": "a non-controlling citation defect",
            "item_ids": ["valuation"],
        }]),
    }

    status, reasons = decision_checks.model_rollup(state)

    assert status == decision_checks.QUALIFIED
    assert any("non-controlling source claim" in reason for reason in reasons)

def test_a_controlling_source_claim_fails_the_model_rollup():
    import json

    from tradingagents.research import decision_checks

    state = {
        "model_status": "VERIFIED",
        "research_model_source": "built",
        "operating_model_status": "VERIFIED",
        "eps_model_status": "VERIFIED",
        "valuation_status": "VERIFIED",
        "source_claim_findings": json.dumps([{
            "check_id": "CAPACITY_SOURCE",
            "component": "source",
            "controlling": True,
            "status": "CONTRADICTED",
            "reason": "the cited source names a different period",
            "item_ids": ["capacity"],
        }]),
    }

    status, reasons = decision_checks.model_rollup(state)

    assert status == decision_checks.MODEL_FAILED
    assert any("source claims" in reason for reason in reasons)


def test_a_repaired_computed_fact_is_a_qualification_not_a_failure():
    import json

    from tradingagents.research import decision_checks

    state = {
        "model_status": "VERIFIED",
        "research_model_source": "built",
        "operating_model_status": "VERIFIED",
        "eps_model_status": "VERIFIED",
        "valuation_status": "VERIFIED",
        "computed_fact_findings": json.dumps([{
            "check_id": "COMPUTED_FACT",
            "component": "computed",
            "metric": "ebitda_margin",
            "controlling": True,
            "repaired": True,
            "status": "REPAIRED",
            "reason": "the rationale was repaired",
        }]),
    }

    status, reasons = decision_checks.model_rollup(state)

    assert status == decision_checks.QUALIFIED
    assert any("repaired" in reason for reason in reasons)

def test_a_march_fiscal_label_is_parsed_from_its_own_year():
    assert source_claims._period_year("FY3/27") == 2027
    assert source_claims._period_year("FY3/2031") == 2031
    assert source_claims._period_year("FY2027") == 2027

def test_source_years_include_march_fiscal_labels():
    years = source_claims._source_years("capacity at FY3/27 and FY3/31, compared with 2026")
    assert 2027 in years
    assert 2031 in years
    assert 2026 in years


def _growth_spec(rate: str = "17%", value: float = 36.5):
    line = SimpleNamespace(
        label=f"Effective capacity +{rate}",
        formula=f"214.7 x {rate} effective capacity growth",
        driver="sheet capacity",
        basis="volume",
        value=value,
        shocked_input="effective capacity growth",
    )
    bridge = SimpleNamespace(
        metric="revenue",
        base_period="FY2026",
        target_period="FY2027",
        base_value=214.7,
        lines=[line],
    )
    return SimpleNamespace(bridges=[bridge], capacity_schedule=[])


def test_a_capacity_growth_sequence_maps_each_rate_to_its_year():
    store = _Store(
        "Effective(average) capacity growth vs previous year is "
        "30%, 17%, 9%, 34% for 2027-2030."
    )

    assert capacity.growth_map(store, "2026-12-01") == {
        2027: 30.0,
        2028: 17.0,
        2029: 9.0,
        2030: 34.0,
    }


def test_a_neighbouring_years_capacity_growth_is_contradicted():
    store = _Store(
        "Effective(average) capacity growth vs previous year is "
        "30%, 17%, 9%, 34% for 2027-2030."
    )

    findings = source_claims.check_capacity_growth(
        _growth_spec(), store, "2026-12-01"
    )

    assert len(findings) == 1
    assert findings[0]["status"] == source_claims.CONTRADICTED
    assert findings[0]["controlling"] is True
    assert "30%" in findings[0]["reason"]
    assert "2028" in findings[0]["reason"]


def test_the_matching_capacity_growth_is_not_a_finding():
    store = _Store(
        "Effective(average) capacity growth vs previous year is "
        "30%, 17%, 9%, 34% for 2027-2030."
    )
    spec = _growth_spec(rate="30%", value=64.4)

    assert source_claims.check_capacity_growth(spec, store, "2026-12-01") == []
    capacity.validate_growth(spec, capacity.growth_map(store))


def test_conflicting_capacity_growth_sources_are_recorded_not_silently_overwritten():
    class _MultiStore:
        def __init__(self, texts):
            self.records = [_Record(f"doc-{index}") for index, _ in enumerate(texts)]
            self._texts = {
                f"doc-{index}": text for index, text in enumerate(texts)
            }

        def list_documents(self, as_of=None):
            return list(self.records)

        def text_of(self, document_id):
            return SimpleNamespace(text=self._texts[document_id])

    store = _MultiStore([
        "Effective capacity growth is 30%, 17%, 9%, 34% for 2027-2030.",
        "Effective capacity growth is 25%, 17%, 9%, 34% for 2027-2030.",
    ])
    conflicts: list[str] = []

    year_map = capacity.growth_map(store, "2026-12-01", conflicts=conflicts)

    assert year_map[2027] == 30.0
    assert conflicts
    assert "2027" in conflicts[0]
    assert "30%" in conflicts[0]
    assert "25%" in conflicts[0]


def test_a_price_mix_line_is_not_a_capacity_growth_line():
    line = SimpleNamespace(
        label="Price/mix: M7+ to 70-80% plus hike rounds",
        formula="350.0 - 277.9 post-capacity base",
        driver="M9/M10 mix and price hikes",
        basis="price_mix",
        value=72.1,
        shocked_input="ASP uplift",
    )
    bridge = SimpleNamespace(
        metric="revenue",
        base_period="FY2026",
        target_period="FY2027",
        base_value=213.8,
        lines=[line],
    )
    spec = SimpleNamespace(bridges=[bridge], capacity_schedule=[])
    store = _Store(
        "Effective(average) capacity growth vs previous year is "
        "30%, 17%, 9%, 34% for 2027-2030."
    )

    assert capacity.line_growth_rate(line, 213.8) is None
    capacity.validate_growth(spec, capacity.growth_map(store))
    assert source_claims.check_capacity_growth(spec, store, "2026-12-01") == []


def test_a_substrate_ramp_is_not_a_capacity_growth_line():
    line = SimpleNamespace(
        label="Substrate/ABF CCL first full year",
        formula="50% of the 1.2M-sheet capacity",
        driver="substrate ramp",
        basis="revenue",
        value=20.0,
        shocked_input="substrate volume",
    )

    assert capacity.line_growth_rate(line, 350.0) is None


def test_a_capacity_utilisation_line_is_not_a_growth_rate():
    line = SimpleNamespace(
        label="Capacity utilisation 80%",
        formula="80% of installed capacity",
        driver="utilisation",
        basis="capacity",
        value=80.0,
        shocked_input="utilisation",
    )

    assert capacity.line_growth_rate(line, 100.0) is None


def test_the_builder_rejects_a_capacity_year_mismatch():
    store = _Store(
        "Effective(average) capacity growth vs previous year is "
        "30%, 17%, 9%, 34% for 2027-2030."
    )
    spec = _growth_spec()

    with pytest.raises(ModelError, match="CAPACITY_YEAR_MISMATCH"):
        capacity.validate_growth(spec, capacity.growth_map(store))
