"""A shock must travel the whole chain, not stop at operating profit."""

from __future__ import annotations

import pytest

from tradingagents.research import sensitivity
from tradingagents.research.schemas import Bridge, Line

from .test_research_kernel import spec


@pytest.fixture(autouse=True)
def _enable_flag(monkeypatch):
    monkeypatch.setenv("TRADINGAGENTS_FEATURE_SENSITIVITY_INVARIANTS_V1", "1")


def _spec(bridges=None, **overrides):
    bridges = bridges or [
        Bridge(
            "revenue", "FY25", "FY26", 120.0,
            [Line("Growth", 10.0, driver="growth", alternative=4.0)],
            declared_total=130.0,
        ),
        Bridge(
            "operating_profit", "FY25", "FY26", 15.0,
            [Line("Leverage", 1.0, driver="leverage", alternative=0.0)],
            declared_total=16.0,
        ),
        Bridge(
            "net_profit", "FY25", "FY26", 9.0,
            [Line("Tax and minority", 1.0)],
            declared_total=10.0,
        ),
    ]
    return spec(bridges=bridges, **overrides)


def test_a_revenue_shock_reaches_net_income_eps_and_fair_value():
    items, gaps = sensitivity.rank(_spec(), top=5)
    item = next(entry for entry in items if entry.driver == "growth")

    assert item.operating_profit_impact == pytest.approx(-0.6)
    assert item.net_income_impact not in (None, 0.0)
    assert item.eps_impact not in (None, 0.0)
    assert item.fair_value_impact not in (None, 0.0)
    assert not any(
        gap.startswith("SENSITIVITY_PROPAGATION_FAILED") for gap in gaps
    ), gaps


def test_an_operating_profit_shock_reaches_eps_and_fair_value():
    items, _gaps = sensitivity.rank(_spec(), top=5)
    item = next(entry for entry in items if entry.driver == "leverage")

    assert item.operating_profit_impact == pytest.approx(-1.0)
    assert item.net_income_impact == pytest.approx(-0.75)
    assert item.eps_impact not in (None, 0.0)
    assert item.fair_value_impact not in (None, 0.0)


def test_every_material_shock_reaches_eps_and_fair_value():
    items, _gaps = sensitivity.rank(_spec(), top=5)
    material = [
        item for item in items
        if (item.operating_profit_impact not in (None, 0.0)
            or item.revenue_impact not in (None, 0.0))
    ]
    assert material
    for item in material:
        assert item.net_income_impact not in (None, 0.0), item
        assert item.eps_impact not in (None, 0.0), item
        assert item.fair_value_impact not in (None, 0.0), item


def test_a_chain_that_stops_at_operating_profit_is_a_named_failure():
    # The operating-profit bridge adds nothing, so a revenue shock cannot reach
    # profit. Without a declared zero pass-through this is a broken sensitivity.
    model_spec = _spec(bridges=[
        Bridge(
            "revenue", "FY25", "FY26", 120.0,
            [Line("Growth", 10.0, driver="growth", alternative=4.0)],
            declared_total=130.0,
        ),
        Bridge("operating_profit", "FY25", "FY26", 15.0, [], declared_total=15.0),
        Bridge(
            "net_profit", "FY25", "FY26", 9.0,
            [Line("Tax and minority", 1.0)],
            declared_total=10.0,
        ),
    ])

    items, gaps = sensitivity.rank(model_spec, top=5)
    item = next(entry for entry in items if entry.driver == "growth")

    # The row stays visible but is not a result: its zero is not published.
    assert item.verification_status == "UNVERIFIED"
    assert any(
        gap.startswith("SENSITIVITY_PROPAGATION_FAILED") and "growth" in gap
        for gap in gaps
    )
    table = sensitivity.render([item])
    assert "| unavailable | unavailable | unavailable |" in table


def test_propagation_does_not_depend_on_an_environment_flag(monkeypatch):
    monkeypatch.delenv("TRADINGAGENTS_FEATURE_SENSITIVITY_INVARIANTS_V1", raising=False)

    items, _gaps = sensitivity.rank(_spec(), top=5)
    item = next(entry for entry in items if entry.driver == "growth")

    assert item.operating_profit_impact == pytest.approx(-0.6)
    assert item.eps_impact not in (None, 0.0)
    assert item.fair_value_impact not in (None, 0.0)


def test_a_multi_year_model_without_a_net_profit_bridge_carries_the_level():
    """A later forecast year must move even when the spec has no net-profit bridge.

    This is the shape that produced the false "non-controlling" FY2027 rows:
    revenue and operating-profit bridges existed, but no net-profit bridge, so
    the later year's net profit, EPS and fair value stayed frozen.
    """
    from tradingagents.research.schemas import (
        Financials,
        ModelSpec,
        Period,
        ShareBase,
        ValuationSpec,
    )

    model_spec = ModelSpec(
        ticker="TEST", company="Test Corp", currency="USD", unit="USD_m",
        fiscal_year_end_month=12,
        periods=[
            Period("FY25", "2025-01-01", "2025-12-31", "actual"),
            Period("FY26", "2026-01-01", "2026-12-31", "forecast"),
            Period("FY27", "2027-01-01", "2027-12-31", "forecast"),
        ],
        actuals={"FY25": Financials(revenue=120.0, operating_profit=15.0, net_profit=9.0)},
        guidance={},
        forecast={
            "FY26": Financials(revenue=130.0, operating_profit=16.0, net_profit=10.0),
            "FY27": Financials(revenue=143.0, operating_profit=18.0, net_profit=12.0),
        },
        bridges=[
            Bridge("revenue", "FY25", "FY26", 120.0,
                   [Line("Growth", 10.0, driver="growth", alternative=4.0)],
                   declared_total=130.0),
            Bridge("revenue", "FY26", "FY27", 130.0,
                   [Line("Growth", 13.0)], declared_total=143.0),
            Bridge("operating_profit", "FY25", "FY26", 15.0,
                   [Line("Leverage", 1.0, driver="leverage", alternative=0.0)],
                   declared_total=16.0),
            Bridge("operating_profit", "FY26", "FY27", 16.0,
                   [Line("Leverage", 2.0)], declared_total=18.0),
        ],
        share_bases=[ShareBase("basic", 10.0)],
        effective_tax_rate=0.25,
        valuation=ValuationSpec(
            price=20.0, fair_value_multiple_low=10.0, fair_value_multiple_high=12.0,
        ),
    )

    items, gaps = sensitivity.rank(model_spec, top=5)
    item = next(entry for entry in items if entry.driver == "growth")

    assert item.operating_profit_impact not in (None, 0.0)
    assert item.net_income_impact not in (None, 0.0)
    assert item.eps_impact not in (None, 0.0)
    assert item.fair_value_impact not in (None, 0.0)
    assert item.verification_status == "VERIFIED"
    assert not any("SENSITIVITY_PROPAGATION_FAILED" in gap for gap in gaps), gaps


def test_revenue_and_operating_profit_lines_for_one_driver_publish_once():
    """The same economic driver on two statements is one sensitivity, not two."""
    from tradingagents.research.schemas import (
        Financials,
        ModelSpec,
        Period,
        ShareBase,
        ValuationSpec,
    )

    model_spec = ModelSpec(
        ticker="TEST", company="Test Corp", currency="USD", unit="USD_m",
        fiscal_year_end_month=12,
        periods=[
            Period("FY25", "2025-01-01", "2025-12-31", "actual"),
            Period("FY26", "2026-01-01", "2026-12-31", "forecast"),
        ],
        actuals={"FY25": Financials(revenue=120.0, operating_profit=15.0, net_profit=9.0)},
        guidance={},
        forecast={"FY26": Financials(revenue=130.0, operating_profit=16.0, net_profit=10.0)},
        bridges=[
            Bridge("revenue", "FY25", "FY26", 120.0,
                   [Line("Price/mix", 10.0, driver="price", driver_id="rev_price",
                         alternative=4.0)], declared_total=130.0),
            Bridge("operating_profit", "FY25", "FY26", 15.0,
                   [Line("Price/mix flow", 1.0, driver="price", driver_id="op_price",
                         alternative=0.0)], declared_total=16.0),
        ],
        share_bases=[ShareBase("basic", 10.0)],
        effective_tax_rate=0.25,
        valuation=ValuationSpec(
            price=20.0, fair_value_multiple_low=10.0, fair_value_multiple_high=12.0,
        ),
    )

    items, _gaps = sensitivity.rank(model_spec, top=5)
    ids = [item.sensitivity_id for item in items]
    operating = [item for item in items if item.sensitivity_id.startswith("operating_profit_")]
    assert len(operating) == 1
    assert operating[0].operating_profit_impact == pytest.approx(-1.0)
    assert not any(item_id.startswith("revenue_") for item_id in ids)
    aliases = sensitivity.alias_map(items)
    revenue_id = next(
        alias for alias, target in aliases.items()
        if target == operating[0].sensitivity_id and alias.startswith("revenue_")
    )
    assert revenue_id


def test_a_declared_zero_pass_through_is_accepted():
    model_spec = _spec(bridges=[
        Bridge(
            "revenue", "FY25", "FY26", 120.0,
            [Line("Growth", 10.0, driver="growth", alternative=4.0,
                  formula="zero pass-through: volume only")],
            declared_total=130.0,
        ),
        Bridge("operating_profit", "FY25", "FY26", 15.0, [], declared_total=15.0),
        Bridge(
            "net_profit", "FY25", "FY26", 9.0,
            [Line("Tax and minority", 1.0)],
            declared_total=10.0,
        ),
    ])

    _items, gaps = sensitivity.rank(model_spec, top=5)

    assert not any(
        "no operating-profit effect" in gap for gap in gaps
    ), gaps
