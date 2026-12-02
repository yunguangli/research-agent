"""Currency + scale parsing is generic; a listing currency is not a code branch."""

from __future__ import annotations

from tradingagents.research import balance_sheet, input_probe


def test_major_financial_centre_currencies_round_trip_against_themselves():
    for unit in (
        "USD_bn", "EUR_m", "GBP_bn", "JPY_bn", "CHF_m", "CAD_m",
        "AUD_m", "NZD_m", "HKD_bn", "SGD_m", "CNY_mm", "TWD_bn",
        "KRW_m", "INR_m", "BRL_m", "MXN_m", "ZAR_m", "SEK_m",
    ):
        assert input_probe._unit_ok(unit, unit) == "", unit
    assert "TWD" in input_probe.MAJOR_CURRENCIES
    assert "KRW" in input_probe.MAJOR_CURRENCIES


def test_a_currency_mismatch_is_still_reported():
    assert "not in the model's currency" in input_probe._unit_ok("TWD_bn", "USD_bn")


def test_a_scale_mismatch_is_reported_as_thousands():
    assert "thousands" in input_probe._unit_ok("JPY_k", "JPY_bn")


def test_an_unparseable_unit_is_reported():
    assert "not a known currency unit" in input_probe._unit_ok("bananas", "TWD_bn")


def test_thousand_yen_is_kiloyen_not_million_yen():
    units = [unit for pattern, unit in balance_sheet._UNIT if pattern.search("千円")]
    assert units == ["JPY_k"]


def test_a_vendor_statement_eps_is_not_scaled_by_the_reporting_unit():
    from tradingagents.research import vendor_facts

    text = (
        ",2024-12-31\n"
        "Total Revenue,100\n"
        "Operating Income,20\n"
        "Net Income,10\n"
        "Diluted EPS,14.86\n"
    )
    years = vendor_facts.parse_annual_statement(text, "USD_bn")
    assert years["2024-12-31"].eps == 14.86


def test_a_reported_actual_eps_is_retained_and_shown():
    from tradingagents.research import kernel, report, valuation
    from tradingagents.research.schemas import (
        Financials,
        ModelSpec,
        Period,
        ShareBase,
        ValuationSpec,
    )

    spec = ModelSpec(
        ticker="TEST", company="Test Corp", currency="TWD", unit="TWD_bn",
        fiscal_year_end_month=12,
        periods=[
            Period("FY24", "2024-01-01", "2024-12-31", "actual"),
            Period("FY25", "2025-01-01", "2025-12-31", "forecast"),
        ],
        actuals={"FY24": Financials(
            revenue=100.0, operating_profit=10.0, net_profit=5.1, eps=14.86,
        )},
        guidance={},
        forecast={"FY25": Financials(
            revenue=110.0, operating_profit=11.0, net_profit=5.5,
        )},
        bridges=[],
        quarterly={},
        share_bases=[ShareBase("basic", 358.3)],
        valuation=ValuationSpec(
            price=100.0, fair_value_multiple_low=10.0, fair_value_multiple_high=12.0,
        ),
    )
    model = kernel.run(spec)
    row = model.row("FY24")
    assert row.reported_eps == 14.86
    assert any("REPORTED EPS" in warning for warning in model.warnings)
    text = report.compact_summary(model, valuation.value(model))
    assert "reported EPS 14.9" in text


def test_a_reused_spec_gets_a_reported_eps_without_changing_the_forecast():
    from tradingagents.research import vendor_facts
    from tradingagents.research.schemas import Financials, Period

    spec = type("Spec", (), {
        "periods": [
            Period("FY24", "2024-01-01", "2024-12-31", "actual"),
            Period("FY25", "2025-01-01", "2025-12-31", "forecast"),
        ],
        "actuals": {"FY24": Financials(revenue=100.0, net_profit=5.1)},
        "warnings": [],
    })()
    years = {
        "2024-12-31": vendor_facts.ReportedYear(
            period_end="2024-12-31", eps=14.86
        )
    }
    changed = vendor_facts.attach_reported_eps(spec, years, "2026-11-25")
    assert changed == ["FY24 reported EPS"]
    assert spec.actuals["FY24"].eps == 14.86
    assert spec.actuals["FY24"].net_profit == 5.1


def test_a_bridge_base_kind_round_trips_and_is_validated():
    import pytest

    from tradingagents.research import contracts, kernel
    from tradingagents.research.schemas import Bridge, Line

    from .test_research_kernel import spec

    bridge = Bridge(
        "revenue", "FY25", "FY26", 120.0, [Line("Growth", 10.0)],
        declared_total=130.0, base_kind=contracts.BASE_MANAGEMENT_GUIDANCE,
    )
    assert Bridge.from_dict(bridge.to_dict()).base_kind == contracts.BASE_MANAGEMENT_GUIDANCE

    bad = spec(bridges=[
        Bridge("revenue", "FY25", "FY26", 120.0, [Line("Growth", 10.0)],
               declared_total=130.0, base_kind="A_MADE_UP"),
        Bridge("operating_profit", "FY25", "FY26", 15.0, [Line("Leverage", 1.0)],
               declared_total=16.0, base_kind=contracts.BASE_MANAGEMENT_GUIDANCE),
    ])
    with pytest.raises(kernel.ModelError, match="base_kind"):
        kernel.run(bad)

    mismatched = spec(bridges=[
        Bridge("revenue", "FY25", "FY26", 120.0, [Line("Growth", 10.0)],
               declared_total=130.0, base_kind=contracts.BASE_SOURCE_ACTUAL),
        Bridge("operating_profit", "FY25", "FY26", 15.0, [Line("Leverage", 1.0)],
               declared_total=16.0, base_kind=contracts.BASE_MANAGEMENT_GUIDANCE),
    ])
    with pytest.raises(kernel.ModelError, match="not an actual period"):
        kernel.run(mismatched)


def test_the_package_computes_incremental_margin_in_code():
    from tradingagents.research import kernel, report, valuation

    from .test_research_kernel import spec

    model = kernel.run(spec())
    text = report.compact_summary(model, valuation.value(model))
    assert "Derived metrics" in text
    assert "Incremental operating margin" in text


def test_a_bridge_flow_through_is_not_called_an_incremental_margin():
    from tradingagents.research.audit import terminology_findings
    from tradingagents.research.metrics import PeriodMetrics

    metrics = [PeriodMetrics("FY2027", "FY2026", 0.578, 0.724, 0.361)]
    findings = terminology_findings(
        "The incremental operating margins are ~16% (FY27) and ~14% (FY28).",
        metrics, "Fundamentals", 2, flow_throughs=[16.0, 14.0],
    )
    assert any(finding.kind == "definition" for finding in findings)
    clean = terminology_findings(
        "The volume-leg flow-through is ~16%.", metrics, "Fundamentals", 2,
        flow_throughs=[16.0],
    )
    assert clean == []


def test_the_kernel_and_vendor_scales_understand_major_currency_scales():
    from tradingagents.research import kernel, vendor_facts

    assert kernel._unit_scale("TWD_bn") == (1000.0, 0.001)
    assert kernel._unit_scale("KRW_m") == (1.0, 1.0)
    assert kernel._unit_scale("JPY_k") == (0.001, 1000.0)
    assert vendor_facts._scale("TWD_bn") == 1e-9
    assert vendor_facts._scale("HKD_m") == 1e-6
    assert vendor_facts._scale("INR_k") == 1e-3


def test_a_statement_unit_keeps_its_scale_in_reader_text():
    from tradingagents.research.render import unit_label

    assert unit_label("TWD_bn") == "TWD bn"
    assert unit_label("USD_m") == "USD m"
    assert unit_label("JPY") == "JPY"


def test_the_annual_table_uses_reported_eps_for_actuals():
    from tradingagents.research import kernel, render
    from tradingagents.research.schemas import (
        Financials,
        ModelSpec,
        Period,
        ShareBase,
        ValuationSpec,
    )

    spec = ModelSpec(
        ticker="TEST", company="Test Corp", currency="TWD", unit="TWD_bn",
        fiscal_year_end_month=12,
        periods=[
            Period("FY24", "2024-01-01", "2024-12-31", "actual"),
            Period("FY25", "2025-01-01", "2025-12-31", "forecast"),
        ],
        actuals={"FY24": Financials(
            revenue=100.0, operating_profit=10.0, net_profit=5.1, eps=14.86,
        )},
        guidance={},
        forecast={"FY25": Financials(
            revenue=110.0, operating_profit=11.0, net_profit=5.5,
        )},
        bridges=[],
        quarterly={},
        share_bases=[ShareBase("basic", 358.3)],
        valuation=ValuationSpec(
            price=100.0, fair_value_multiple_low=10.0, fair_value_multiple_high=12.0,
        ),
    )
    model = kernel.run(spec)
    headers, rows = render.annual_table(model)
    eps_row = next(row for row in rows if row[0].startswith("EPS (reported"))
    assert eps_row[1] == "14.9"
    assert any(row[0].startswith("EPS model") for row in rows)


def test_reader_text_uses_one_money_scale():
    from tradingagents import reporting

    state = {"research_unit": "TWD_bn", "research_currency": "TWD"}
    text = reporting._sanitize_public_text(
        "Operating profit TWD 38,548,717 thousand and revenue TWD 141,227m.",
        state,
    )
    assert "TWD 38.5bn" in text
    assert "TWD 141.2bn" in text
    assert "thousand" not in text
    assert "141,227m" not in text


def test_a_capacity_average_without_a_basis_is_labelled():
    from tradingagents import reporting

    text = "Capacity: average 5.85m sheets/month in 2026, rising to 7.7m in 2027."
    labelled = reporting._mark_capacity_basis(
        text, {"capacity_schedule_status": "NOT_ESTABLISHED"}
    )
    assert "capacity basis not established" in labelled


def test_a_capacity_average_is_derived_by_its_declared_basis():
    from tradingagents.research import capacity
    from tradingagents.research.schemas import CapacityRow, ModelSpec, Period, ValuationSpec

    spec = ModelSpec(
        ticker="TEST", company="Test Corp", currency="TWD", unit="TWD_bn",
        fiscal_year_end_month=12,
        periods=[
            Period("FY24", "2024-01-01", "2024-12-31", "actual"),
            Period("FY25", "2025-01-01", "2025-12-31", "forecast"),
        ],
        actuals={}, guidance={}, forecast={}, bridges=[], share_bases=[],
        valuation=ValuationSpec(
            price=100.0, fair_value_multiple_low=10.0, fair_value_multiple_high=12.0,
        ),
        capacity_schedule=[
            CapacityRow("FY24", 5.85, "m", "YEAR_END"),
            CapacityRow("FY25", 8.70, "m", "YEAR_END"),
        ],
    )
    assert capacity.annual_average(spec, "FY25") == (5.85 + 8.70) / 2

    spec.capacity_schedule.append(CapacityRow("FY25", 7.7, "m", "AVERAGE"))
    assert capacity.annual_average(spec, "FY25") == 7.7

    spec.capacity_schedule = [CapacityRow("FY25", 7.7, "m", "LATEST_QUARTER_RUN_RATE")]
    assert capacity.annual_average(spec, "FY25") is None
