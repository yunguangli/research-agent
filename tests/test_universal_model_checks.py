"""Universal model checks: capacity, residual plugs, seasonality, actual EPS.

Every test uses a synthetic spec; no fixture, ticker, market or sector branch
exists in the production code.
"""

from __future__ import annotations

from tradingagents.research import issues, kernel, rounding
from tradingagents.research.schemas import Bridge, Financials, Line, ShareBase

from .test_research_kernel import spec


def test_volume_above_capacity_times_utilisation_is_named():
    bridge = Bridge(
        "revenue", "FY25", "FY26", 100.0,
        [Line(
            "Volume growth", 50.0, driver="volume", alternative=40.0,
            basis="volume", volume_units=120.0, capacity_units=100.0, utilization=1.0,
        )],
        declared_total=150.0,
    )
    found = [issue for issue in issues.collect(spec(bridges=[bridge]))
             if issue.kind == "capacity_utilisation"]
    assert any("VOLUME_EXCEEDS_CAPACITY" in issue.detail for issue in found), found


def test_volume_within_capacity_passes_and_missing_numbers_are_unverified():
    bridge = Bridge(
        "revenue", "FY25", "FY26", 100.0,
        [Line(
            "Volume growth", 50.0, driver="volume", alternative=40.0,
            basis="volume", volume_units=80.0, capacity_units=100.0, utilization=0.9,
        )],
        declared_total=150.0,
    )
    found = [issue for issue in issues.collect(spec(bridges=[bridge]))
             if issue.kind == "capacity_utilisation"]
    assert not any("VOLUME_EXCEEDS_CAPACITY" in issue.detail for issue in found), found

    bridge.lines[0].capacity_units = None
    found = [issue for issue in issues.collect(spec(bridges=[bridge]))
             if issue.kind == "capacity_utilisation"]
    assert any("CAPACITY_UTILISATION_UNVERIFIED" in issue.detail for issue in found), found


def test_residual_plug_is_labelled_and_capped():
    bridge = Bridge(
        "operating_profit", "FY25", "FY26", 100.0,
        [Line("Residual", 40.0, formula="residual to declared total", residual=True)],
        declared_total=140.0,
    )
    found = [issue for issue in issues.collect(spec(bridges=[bridge]))
             if issue.kind == "residual_plug"]
    assert any("RESIDUAL_PLUG_TOO_LARGE" in issue.detail for issue in found), found


def test_a_small_residual_plug_is_labelled_but_not_capped():
    bridge = Bridge(
        "operating_profit", "FY25", "FY26", 100.0,
        [Line("Residual", 5.0, formula="residual to declared total", residual=True)],
        declared_total=105.0,
    )
    found = [issue for issue in issues.collect(spec(bridges=[bridge]))
             if issue.kind == "residual_plug"]
    assert any("RESIDUAL_PLUG:" in issue.detail for issue in found), found
    assert not any("TOO_LARGE" in issue.detail for issue in found), found


def test_default_seasonality_is_flagged_and_a_source_clears_it():
    found = [issue for issue in issues.collect(spec())
             if issue.kind == "seasonality"]
    assert any("DEFAULT_SEASONALITY_UNVALIDATED" in issue.detail for issue in found), found

    found = [issue for issue in issues.collect(spec(seasonality_source="company H1 split"))
             if issue.kind == "seasonality"]
    assert not found


def test_actual_period_uses_the_reported_eps_not_a_rederived_one():
    model_spec = spec(
        actuals={"FY24": Financials(
            revenue=100.0, operating_profit=10.0, net_profit=6.0, eps=0.7,
        )},
        share_bases=[ShareBase("basic", 10.0)],
    )
    model = kernel.run(model_spec)
    row = next(item for item in model.rows if item.label == "FY24")
    assert row.eps["basic"] == 0.7
    assert row.reported_eps == 0.7


def test_a_rounded_bridge_total_within_tolerance_ties():
    # 47.46 vs 47.50 is display rounding, not an arithmetic failure.
    bridge = Bridge(
        "net_profit", "FY25", "FY26", 0.0,
        [Line("Tax and minority", 47.46)], declared_total=47.5,
    )
    assert bridge.arithmetic.reconciliation_status == "VERIFIED", bridge.arithmetic


def test_one_rounding_policy_keeps_small_effects_visible():
    assert rounding.changed(0.004, 47.46) is True
    assert rounding.changed(0.0, 47.46) is False
    assert rounding.fmt(0.004) == "+0.00"
    assert rounding.round_display(1.005) == 1.0
