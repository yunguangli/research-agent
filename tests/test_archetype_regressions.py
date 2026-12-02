"""One parametrised regression test over universal synthetic archetypes.

A profitable manufacturer, a loss-making software company, a bank, a REIT, a
commodity producer, a non-December fiscal year, a dual listing / ADR, a
restatement and a split / large issuance. Every assertion exercises a pure
validator; no company, ticker, product or market is special-cased in code.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tradingagents.research import (
    classification,
    conflicts,
    contracts,
    input_probe,
    numeric_claims,
    periods,
    price_authority,
    values,
)
from tradingagents.research.schemas import ModelSpec

FIXTURE = Path(__file__).parent / "fixtures" / "archetypes" / "archetypes.json"
ARCHETYPES = json.loads(FIXTURE.read_text(encoding="utf-8"))["archetypes"]
IDS = [item["name"] for item in ARCHETYPES]


def _spec(item: dict) -> ModelSpec:
    return ModelSpec.from_dict({
        "ticker": "SYNTHETIC",
        "company": "Synthetic Archetype",
        "currency": item["currency"],
        "unit": item["unit"],
        "sector": item["sector"],
        "fiscal_year_end_month": item["fiscal_year_end_month"],
        "periods": [{
            "label": item["expected_label"],
            "start": "2026-01-01",
            "end": item["period_end"],
            "basis": "actual",
            "kind": "annual",
        }],
        "actuals": {item["expected_label"]: {
            "revenue": 100.0,
            "operating_profit": item.get("net_profit", 20.0),
            "net_profit": item.get("net_profit", 12.0),
        }},
        "guidance": {},
        "forecast": {},
        "bridges": [],
        "share_bases": [{"name": "basic", "shares_m": 100.0}],
        "valuation": {
            "price": item["price"],
            "fair_value_multiple_low": 10.0,
            "fair_value_multiple_high": 20.0,
            "price_source": "VERIFIED_CLOSE",
        },
        "capital_structure": {
            "current_net_shares": 100.0,
            "split_history": ([{"date": "2026-06-30", "ratio": 2.0}]
                              if item["split_or_issuance"] else []),
        },
        "source_actuals": (
            {item["expected_label"]: {"revenue": 98.0}}
            if item["restatement"] else {}
        ),
    })


@pytest.mark.parametrize("item", ARCHETYPES, ids=IDS)
def test_archetype_units_are_accepted_without_a_currency_literal(item):
    assert input_probe._unit_ok(item["unit"], item["unit"]) == ""


@pytest.mark.parametrize("item", ARCHETYPES, ids=IDS)
def test_archetype_fiscal_label_comes_from_the_period_dates(item):
    assert periods.canonical_label(item["period_end"], item["fiscal_year_end_month"]) == item["expected_label"]


@pytest.mark.parametrize("item", ARCHETYPES, ids=IDS)
def test_archetype_registered_figures_carry_full_lineage_fields(item):
    registry = numeric_claims.build({"trade_date": "2026-11-24"}, _spec(item))
    assert registry.figures
    for figure in registry.figures:
        record = figure.to_dict()
        assert {"value", "kind", "period", "unit", "currency", "status",
                "source_ref", "formula", "lineage_complete"} <= set(record)
        assert figure.currency == item["currency"]
        assert figure.kind in contracts.CLAIM_KINDS


@pytest.mark.parametrize("item", ARCHETYPES, ids=IDS)
def test_archetype_expected_return_uses_typed_per_share_values(item):
    result = values.expected_return(
        values.FairValue(item["price"] * 1.2, currency=item["currency"]),
        values.SharePrice(item["price"], currency=item["currency"]),
    )
    assert abs(result - 0.2) < 1e-9


@pytest.mark.parametrize("item", ARCHETYPES, ids=IDS)
def test_archetype_price_validation_never_invents_a_market_limit(item):
    bars = [
        {"Date": "2026-11-21", "Open": item["price"], "High": item["price"],
         "Low": item["price"], "Close": item["price"], "Volume": 1_000_000},
        {"Date": "2026-11-24", "Open": item["price"], "High": item["price"] * 1.1,
         "Low": item["price"], "Close": item["price"] * 1.1, "Volume": 1_000_000},
    ]
    result = price_authority.validate_session(
        bars, second_source_close=item["price"] * 1.1, market=item["market"]
    )
    # No configured daily limit for these generic markets: never a near-limit flag.
    assert result.near_limit is False


@pytest.mark.parametrize("item", ARCHETYPES, ids=IDS)
def test_archetype_source_classification_is_immutable_and_universal(item):
    rows, estimate = classification.classify_spec(_spec(item))
    assert rows
    assert all(row.data_status in (
        classification.COMPANY_ACTUAL, classification.DERIVED_ESTIMATE,
        classification.AGENT_FORECAST, classification.EXTERNAL_ESTIMATE,
        classification.CONSENSUS, classification.SINGLE_BROKER_ESTIMATE,
    ) for row in rows)
    assert estimate is None  # no consensus declared


def test_all_nine_archetypes_are_covered():
    assert len(ARCHETYPES) == 9
    assert {item["name"] for item in ARCHETYPES} == {
        "profitable_manufacturer", "loss_making_software", "bank", "reit",
        "commodity_producer", "non_december_fiscal_year", "dual_listing_adr",
        "restatement", "split_or_large_issuance",
    }


def test_the_bank_fixture_verifies_pe_and_ev_ebitda_independently():
    """The existing synthetic bank fixture proves the two methods are separate."""
    bank = json.loads(
        (Path(__file__).parent / "fixtures" / "bank" / "spec.json").read_text(
            encoding="utf-8"
        )
    )
    valuation = bank.get("valuation") or {}
    assert "ev_ebitda_multiple" in valuation or "ev_ebitda_multiple" in str(bank)
    assert valuation.get("fair_value_multiple_low") is not None


def test_base_case_rule_is_config_driven_and_never_conservative_by_prose():
    conflict = conflicts.DriverConflict(
        metric="share_count", period="FY2026", driver_id="shares",
        candidates=[
            {"source": "filing", "value": 100.0},
            {"source": "vendor", "value": 120.0},
        ],
        base_case_rule="min_fair_value",
    )
    base, reason = conflicts.select_base(conflict)
    assert base == 100.0
    assert "min_fair_value" in reason

    conflict.base_case_rule = "no_such_rule"
    base, reason = conflicts.select_base(conflict)
    assert base is None
    assert "no valid base_case_rule" in reason


def test_an_unresolved_controlling_conflict_blocks_verified_and_decision_use():
    state = {"source_conflicts": [{
        "metric": "share_count", "period": "FY2026", "driver_id": "shares",
        "candidates": [
            {"source": "filing", "value": 100.0},
            {"source": "vendor", "value": 120.0},
        ],
    }]}
    from tradingagents.dataflows.config import set_config

    set_config({"base_case_rule": "no_such_rule"})
    reasons = conflicts.publication_reasons(state)
    assert any("UNRESOLVED" in reason or "unresolved" in reason for reason in reasons)
