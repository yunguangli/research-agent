"""Point-in-time relative momentum: arithmetic, session rules and evidence."""

from __future__ import annotations

import pandas as pd
import pytest

from tradingagents.dataflows import relative_momentum as rm
from tradingagents.research import technical

AS_OF = "2026-11-26"
CONFIG = {
    "relative_momentum_enabled": True,
    "relative_momentum_benchmark_map": {".TW": "TWSE Index", "": "SPX Index"},
    "relative_momentum_beta_window": 252,
    "relative_momentum_cross_check": False,
    "data_vendors": {"core_stock_apis": "bloomberg"},
    "tool_vendors": {},
}


def _series(start: float, returns: list[float], dates: pd.DatetimeIndex) -> pd.Series:
    values = [start]
    for value in returns:
        values.append(values[-1] * (1 + value))
    return pd.Series(values, index=dates, dtype=float)


def _pair(periods: int = 300):
    dates = pd.bdate_range(end=AS_OF, periods=periods)
    count = periods - 1
    benchmark_returns = [
        0.0015 if index % 2 else 0.0005 for index in range(count)
    ]
    stock_returns = [
        2.0 * value + (0.0004 if index % 3 else -0.0003)
        for index, value in enumerate(benchmark_returns)
    ]
    stock = _series(100.0, stock_returns, dates)
    benchmark = _series(100.0, benchmark_returns, dates)
    return stock, benchmark


def _install(monkeypatch, stock: pd.Series, benchmark: pd.Series, as_of: str = AS_OF):
    monkeypatch.setattr(rm, "_effective_session", lambda symbol, day: as_of)

    def closes(symbol, day):
        return stock if symbol == "TEST.TW" else benchmark

    monkeypatch.setattr(rm, "_closes", closes)


def test_a_verified_block_reports_raw_and_beta_adjusted_excess(monkeypatch):
    stock, benchmark = _pair()
    _install(monkeypatch, stock, benchmark)

    result = rm.compute_relative_momentum("TEST.TW", AS_OF, CONFIG)

    assert result is not None
    assert result.status == rm.VERIFIED
    assert result.benchmark == "TWSE Index"
    joined = pd.concat({"stock": stock, "bench": benchmark}, axis=1).dropna()
    expected_5d = (joined["stock"].iloc[-1] / joined["stock"].iloc[-6] - 1) * 100
    assert result.stock_5d == pytest.approx(expected_5d)
    assert result.excess_5d == pytest.approx(result.stock_5d - result.benchmark_5d)
    assert result.beta == pytest.approx(2.0, abs=0.15)
    assert result.beta_observations == 252
    assert result.beta_r2 is not None
    assert result.stock_3m is not None
    assert result.stock_6m is not None


def test_the_block_names_the_benchmark_and_the_generated_ids(monkeypatch):
    stock, benchmark = _pair()
    _install(monkeypatch, stock, benchmark)
    result = rm.compute_relative_momentum("TEST.TW", AS_OF, CONFIG)

    block = result.prompt_block()

    assert "TWSE Index" in block
    assert "beta-adjusted" in block.lower()
    assert "tech_excess_return_5d_" in block


def test_evidence_items_verify_and_carry_the_beta_arithmetic(monkeypatch):
    stock, benchmark = _pair()
    _install(monkeypatch, stock, benchmark)
    result = rm.compute_relative_momentum("TEST.TW", AS_OF, CONFIG)

    items = {item.evidence_id: item for item in result.evidence_items()}

    assert len(items) == 8
    assert all(evidence_id in rm.RELATIVE_IDS for evidence_id in items)
    assert all(item.verification_status == technical.VERIFIED for item in items.values())
    adjusted = [
        item for item in items.values()
        if item.evidence_id.startswith("tech_beta_adjusted_excess_5d")
    ][0]
    assert adjusted.beta == pytest.approx(result.beta)
    assert adjusted.comparison_value == pytest.approx(
        result.beta * result.benchmark_5d, rel=0.01
    )


def test_short_history_keeps_raw_excess_and_withholds_beta(monkeypatch):
    dates = pd.bdate_range(end=AS_OF, periods=40)
    stock = _series(100.0, [0.001] * 39, dates)
    benchmark = _series(100.0, [0.0005] * 39, dates)
    _install(monkeypatch, stock, benchmark)

    result = rm.compute_relative_momentum("TEST.TW", AS_OF, CONFIG)

    assert result.status == rm.PARTIAL
    assert result.beta is None
    assert result.excess_5d is not None
    ids = {item.evidence_id for item in result.evidence_items()}
    assert all("beta_adjusted" not in evidence_id for evidence_id in ids)
    assert "Beta-adjusted excess: unavailable" in result.prompt_block()


def test_missing_data_is_unavailable_not_a_number(monkeypatch):
    monkeypatch.setattr(rm, "_effective_session", lambda symbol, day: AS_OF)

    def fail(symbol, day):
        raise ValueError("no common price history")

    monkeypatch.setattr(rm, "_closes", fail)

    result = rm.compute_relative_momentum("TEST.TW", AS_OF, CONFIG)

    assert result.status == rm.UNAVAILABLE
    assert "unavailable" in result.prompt_block().lower()
    assert result.evidence_items() == []


def test_an_unknown_suffix_does_not_guess_the_us_benchmark():
    assert rm.benchmark_for("ABCD.XX", CONFIG) is None


def test_us_share_classes_use_the_us_benchmark():
    assert rm.benchmark_for("BRK.B", CONFIG) == "SPX Index"


def test_crypto_and_forex_are_not_applicable():
    assert rm.benchmark_for("BTC-USD", CONFIG) is None
    assert rm.benchmark_for("EURUSD=X", CONFIG) is None


def test_the_benchmark_override_wins():
    config = {**CONFIG, "relative_momentum_benchmark": "NKY Index"}
    assert rm.benchmark_for("TEST.TW", config) == "NKY Index"


def test_the_feature_is_off_outside_a_bloomberg_first_chain(monkeypatch):
    monkeypatch.setenv("TRADINGAGENTS_BLOOMBERG_BACKEND", "blpapi")
    assert rm.enabled(CONFIG) is True
    assert rm.enabled({**CONFIG, "data_vendors": {"core_stock_apis": "yfinance"}}) is False
    assert rm.enabled({**CONFIG, "relative_momentum_enabled": False}) is False


def test_the_feature_is_off_without_the_desktop_backend(monkeypatch):
    monkeypatch.delenv("TRADINGAGENTS_BLOOMBERG_BACKEND", raising=False)
    assert rm.enabled(CONFIG) is False
