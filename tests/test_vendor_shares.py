from types import SimpleNamespace

from tradingagents.research import capital, vendor_facts
from tradingagents.research.schemas import CapitalStructure


def _spec():
    return SimpleNamespace(
        share_bases=[
            SimpleNamespace(name="period_end_net", shares_m=358.60, cite=[], note=""),
            SimpleNamespace(name="diluted_average", shares_m=359.00, cite=[], note=""),
            SimpleNamespace(name="full_conversion", shares_m=370.00, cite=[], note=""),
        ],
        capital_structure=SimpleNamespace(current_net_shares=358.60),
        warnings=[],
    )


def test_bloomberg_current_shares_replace_the_current_net_basis_only():
    spec = _spec()

    changed = vendor_facts.attach_vendor_shares(spec, 358.3211, "2026-11-26")

    assert spec.share_bases[0].shares_m == 358.3211
    assert spec.share_bases[1].shares_m == 359.00
    assert spec.share_bases[2].shares_m == 370.00
    assert spec.capital_structure.current_net_shares == 358.3211
    assert "Bloomberg EQY_SH_OUT" in spec.share_bases[0].cite
    assert "current shares from Bloomberg" in spec.share_bases[0].note
    assert any("prior" in warning for warning in spec.warnings)
    assert "period_end_net shares" in changed
    assert "diluted_average shares" not in changed


def test_a_missing_vendor_count_leaves_the_corpus_count_untouched():
    spec = _spec()

    assert vendor_facts.attach_vendor_shares(spec, None, "2026-11-26") == []
    assert spec.share_bases[0].shares_m == 358.60
    assert spec.capital_structure.current_net_shares == 358.60
    assert spec.warnings == []


def test_the_bloomberg_overview_share_count_is_parsed(monkeypatch):
    monkeypatch.setattr(
        "tradingagents.dataflows.router.route_to_vendor",
        lambda *args, **kwargs: (
            "# Company Fundamentals for 2383 TT Equity (Bloomberg)\n\n"
            "Shares Outstanding (m): 358.3211\n"
        ),
    )

    assert vendor_facts.fetch_shares_outstanding("2383.TW", "2026-11-26") == 358.3211


def test_a_withheld_or_foreign_overview_returns_no_count(monkeypatch):
    monkeypatch.setattr(
        "tradingagents.dataflows.router.route_to_vendor",
        lambda *args, **kwargs: "Live profile withheld for a historical run.",
    )

    assert vendor_facts.fetch_shares_outstanding("2383.TW", "2025-01-01") is None

def test_an_identical_bloomberg_count_records_the_source_without_a_noisy_warning():
    spec = _spec()
    spec.share_bases[0].shares_m = 358.3211
    spec.capital_structure.current_net_shares = 358.3211

    vendor_facts.attach_vendor_shares(spec, 358.3211, "2026-11-26")

    assert spec.warnings == []
    assert "Bloomberg EQY_SH_OUT" in spec.share_bases[0].cite


def _ledger_spec(
    *, issued=None, treasury=None, current=None, events=None
) -> SimpleNamespace:
    return SimpleNamespace(
        share_bases=[
            SimpleNamespace(name="period_end_net", shares_m=current or 0.0, cite=[], note=""),
            SimpleNamespace(name="diluted_average", shares_m=592.5, cite=[], note=""),
            SimpleNamespace(name="full_conversion", shares_m=592.5, cite=[], note=""),
        ],
        capital_structure=CapitalStructure(
            issued_shares=issued,
            treasury_shares=treasury,
            current_net_shares=current,
            post_period_issuances=list(events or []),
            diluted_weighted_average={"FY3/27": 592.5},
            verification_status="PARTIAL_INFERRED_FROM_EPS",
        ),
        warnings=[],
    )


def test_a_vendor_current_count_is_reconciled_through_issued_and_treasury():
    spec = _ledger_spec(issued=566.3, treasury=0.0, current=566.3)

    vendor_facts.attach_vendor_shares(spec, 572.5145, "2026-11-27")

    structure = spec.capital_structure
    assert structure.issued_shares == 572.5145
    assert structure.current_net_shares == 572.5145
    assert structure.diluted_weighted_average["FY3/27"] == 592.5
    assert spec.share_bases[0].shares_m == 572.5145
    assert spec.share_bases[1].shares_m == 592.5
    assert spec.share_bases[2].shares_m == 592.5
    assert capital.validate(spec.capital_structure) == []
    assert "issued count was adjusted" in spec.warnings[-1]


def test_a_nonzero_treasury_is_added_back_to_issued():
    spec = _ledger_spec(issued=100.0, treasury=5.0, current=95.0)

    vendor_facts.attach_vendor_shares(spec, 96.0, "2026-11-27")

    assert spec.capital_structure.issued_shares == 101.0
    assert spec.capital_structure.current_net_shares == 96.0
    assert capital.validate(spec.capital_structure) == []


def test_an_unknown_treasury_is_not_fabricated_as_zero():
    spec = _ledger_spec(issued=566.3, treasury=None, current=566.3)

    vendor_facts.attach_vendor_shares(spec, 572.5145, "2026-11-27")

    assert spec.capital_structure.issued_shares == 566.3
    assert spec.capital_structure.current_net_shares == 572.5145
    assert capital.validate(spec.capital_structure) == []
    assert "treasury shares are not stated" in spec.warnings[-1].lower()


def test_a_current_vendor_count_supersedes_post_period_events():
    spec = _ledger_spec(
        issued=90.0,
        treasury=0.0,
        current=90.0,
        events=[{"shares_m": 5.0}],
    )

    vendor_facts.attach_vendor_shares(spec, 96.0, "2026-11-27")

    structure = spec.capital_structure
    assert structure.current_net_shares == 96.0
    assert structure.issued_shares == 96.0
    assert structure.post_period_issuances == []
    assert capital.validate(structure) == []
    assert "cleared" in spec.warnings[-1].lower()
