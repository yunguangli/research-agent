from types import SimpleNamespace

from tradingagents.research import computed


class _Model:
    def __init__(self, revenue=332.0):
        self._revenue = revenue

    def row(self, label):
        return SimpleNamespace(revenue=self._revenue)


def _valuation():
    return SimpleNamespace(
        ebitda=117.2,
        period="FY2027",
        ev_per_share=4210.0,
    )


def _spec(rationale="", quarterly=None, forecast=None, guidance=None):
    return SimpleNamespace(
        unit="TWD_bn",
        currency="TWD",
        quarterly_fy="FY2026",
        quarterly=quarterly or {},
        forecast=forecast or {},
        guidance=guidance or {},
        valuation=SimpleNamespace(
            ev_ebitda_multiple_rationale=rationale,
            ev_ebitda_multiple_refs=[],
            equity_value_share_basis="period_end_net",
        ),
        share_base=lambda name: SimpleNamespace(shares_m=358.32),
    )


def test_ebitda_margin_is_computed_from_the_model():
    assert computed.ebitda_margin_value(_Model(), _valuation()) == 117.2 / 332.0 * 100


def test_a_wrong_ebitda_margin_in_the_rationale_is_repaired():
    spec = _spec(rationale="reflecting ~45% EBITDA margin")
    model = _Model()
    model.spec = spec

    facts, findings = computed.build(model, _valuation())
    margin = next(fact for fact in facts if fact.key == "ebitda_margin")

    assert margin.display == "35.3%"
    assert findings[0]["status"] == computed.REPAIRED
    assert findings[0]["controlling"] is True
    assert "45" in str(findings[0]["claimed"])
    assert "35.3% EBITDA margin" in computed.sanitize_ebitda_margin(
        "reflecting ~45% EBITDA margin", margin.value
    )


def test_a_prose_ev_per_share_mismatch_is_flagged_as_a_qualification():
    fact = computed.ComputedFact(
        key="ev_per_share",
        label="EV/EBITDA per share",
        value=4210.0,
        display="4,210 TWD",
        basis="equity value / period_end_net 358.32m shares",
        formula="equity / shares",
        controlling=False,
    )

    findings = computed.text_findings(
        "EV/EBITDA cross-check ... ~4,206/share", [fact], location="decision"
    )

    assert len(findings) == 1
    assert findings[0]["metric"] == "ev_per_share"
    assert findings[0]["controlling"] is False


def test_a_guidance_quarterly_allocation_names_its_model_difference():
    quarterly = {
        "Q1 FY2026": {"net_profit": 5.34},
        "Q2 FY2026": {"net_profit": 9.87},
        "Q3 FY2026": {"net_profit": 14.20356},
        "Q4 FY2026": {"net_profit": 17.78644},
    }
    spec = _spec(
        quarterly=quarterly,
        forecast={"FY2026": {"net_profit": 47.7}},
        guidance={"FY2026": {"net_profit": 47.2}},
    )

    facts, findings = computed.quarterly_tie_out(spec)
    net = next(fact for fact in facts if fact.key == "quarterly_net_profit")

    assert "sum 47.2 vs model 47.7" in net.display
    assert "guidance" in net.basis
    assert findings == []
