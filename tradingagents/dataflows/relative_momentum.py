"""Point-in-time relative momentum for the instrument under analysis.

The feature is deliberately narrow: one stock against its local benchmark, no
watchlist, no market-cap weighting. It answers one question the absolute chart
cannot: is the move stock-specific, or is the whole market moving?

Rules, in one place:

- both legs end on the same *completed* common session;
- both legs are split-adjusted price returns (no dividends, no FX conversion);
- 5 sessions is five common sessions, not five calendar days;
- 1 month is the last common close on or before the same calendar day one month
  earlier;
- beta is computed from 252 common daily returns, with R2 and observation count;
- Bloomberg's ``BETA_RAW_OVERRIDABLE`` and ``CHG_PCT_5D`` are cross-checks, never
  the controlling value.

A missing benchmark, a non-equity symbol or a non-Bloomberg price chain is not a
failure: the feature is simply not applicable, and the caller receives ``None``.
A benchmark that is mapped but has no usable data returns an ``UNAVAILABLE``
object, so the analyst can state the limitation without inventing a number.
"""

from __future__ import annotations

import calendar
import logging
from dataclasses import dataclass, field
from datetime import date, timedelta

import pandas as pd

from tradingagents.dataflows.config import get_config
from tradingagents.dataflows.symbols import canonical_ticker

logger = logging.getLogger(__name__)

VERIFIED = "VERIFIED"
PARTIAL = "PARTIAL"
UNAVAILABLE = "UNAVAILABLE"

BETA_WINDOW_DEFAULT = 252
MIN_BETA_OBSERVATIONS = 60

# Bloomberg index tickers, keyed by the Yahoo-style exchange suffix. Only
# verified tickers are listed; an unknown suffix returns None (no block) unless
# the run supplies ``relative_momentum_benchmark``. The existing
# ``benchmark_map`` is Yahoo notation for the reflection layer and must not be
# reused here: ^TWII is not a Bloomberg security.
BENCHMARK_MAP: dict[str, str] = {
    "": "SPX Index",             # US listing
    ".TW": "TWSE Index",         # Taiwan
    ".TWO": "TWSE Index",        # Taipei OTC; broad Taiwan benchmark
    ".T": "TPX Index",           # Japan, TOPIX
    ".HK": "HSI Index",          # Hong Kong
    ".L": "UKX Index",           # London
    ".DE": "DAX Index",          # Germany
    ".PA": "CAC Index",          # France
    ".AS": "AEX Index",          # Netherlands
    ".MI": "FTSEMIB Index",      # Italy
    ".MC": "IBEX Index",         # Spain
    ".SW": "SMI Index",          # Switzerland
    ".TO": "SPTSX Index",        # Canada
    ".V": "SPTSX Index",         # TSX Venture; broad Canada benchmark
    ".AX": "AS51 Index",         # Australia
    ".KS": "KOSPI Index",        # Korea
    ".KQ": "KOSDAQ Index",       # Korea, KOSDAQ
    ".SI": "STI Index",          # Singapore
    ".NZ": "NZSE50FG Index",     # New Zealand
    ".JK": "JCI Index",          # Indonesia
    ".BK": "SET Index",          # Thailand
    ".PS": "PCOMP Index",        # Philippines
    ".MX": "MEXBOL Index",       # Mexico
    ".SA": "IBOV Index",         # Brazil
    ".NS": "NIFTY Index",        # India, NSE
    ".BO": "SENSEX Index",       # India, BSE
    ".SS": "SHCOMP Index",       # Shanghai
    ".SZ": "SZCOMP Index",       # Shenzhen
    ".ST": "OMX Index",         # Sweden
    ".CO": "OMXC25 Index",       # Denmark
    ".HE": "OMXH25 Index",       # Finland
    ".VI": "ATX Index",          # Austria
    ".BR": "BEL20 Index",        # Belgium
    ".LS": "PSI20 Index",        # Portugal
    ".IR": "ISEQ Index",         # Ireland
    ".IS": "XU100 Index",        # Turkey
}

# US share classes (BRK.B, BF.B) are not exchange suffixes.
_US_SHARE_CLASSES = {".A", ".B", ".C"}

# The evidence vocabulary this module generates. The market analyst may cite
# these ids but does not re-emit them; the node appends the items itself.
RELATIVE_IDS = {
    "tech_excess_return_5d_above",
    "tech_excess_return_5d_below",
    "tech_excess_return_1m_above",
    "tech_excess_return_1m_below",
    "tech_excess_return_3m_above",
    "tech_excess_return_3m_below",
    "tech_excess_return_6m_above",
    "tech_excess_return_6m_below",
    "tech_beta_adjusted_excess_5d_above",
    "tech_beta_adjusted_excess_5d_below",
    "tech_beta_adjusted_excess_1m_above",
    "tech_beta_adjusted_excess_1m_below",
    "tech_beta_adjusted_excess_3m_above",
    "tech_beta_adjusted_excess_3m_below",
    "tech_beta_adjusted_excess_6m_above",
    "tech_beta_adjusted_excess_6m_below",
}


def _config_chain(config: dict) -> str:
    tool = (config.get("tool_vendors") or {}).get("get_stock_data")
    if tool:
        return str(tool)
    return str((config.get("data_vendors") or {}).get("core_stock_apis") or "default")


def _bloomberg_ready(config: dict) -> bool:
    """Whether the price chain puts Bloomberg first, so both legs share a source."""
    from tradingagents.dataflows.router import VENDOR_METHODS

    chain = [v.strip() for v in _config_chain(config).split(",") if v.strip()]
    if not chain or chain == ["default"]:
        return "bloomberg" in VENDOR_METHODS["get_stock_data"]
    return chain[0] == "bloomberg"


def enabled(config: dict | None = None) -> bool:
    """Feature flag plus a usable price chain; False means no block at all.

    The price path is the desktop BLPAPI backend. A different Bloomberg transport
    or a vanilla install is simply not applicable, not an error.
    """
    import os

    config = config or get_config()
    if not bool(config.get("relative_momentum_enabled", True)):
        return False
    if os.environ.get("TRADINGAGENTS_BLOOMBERG_BACKEND", "").strip().lower() != "blpapi":
        return False
    return _bloomberg_ready(config)


def benchmark_for(symbol: str, config: dict | None = None) -> str | None:
    """The local Bloomberg index for a symbol, or None when not applicable.

    Unknown suffixes deliberately return None rather than guessing SPX: a Hong
    Kong stock measured against the S&P would be a wrong answer dressed as data.
    A run-level override is the escape hatch.
    """
    config = config or get_config()
    override = str(config.get("relative_momentum_benchmark") or "").strip()
    if override:
        return override

    raw = canonical_ticker(str(symbol or "").strip())
    if not raw:
        return None
    upper = raw.upper()
    if (
        raw.startswith("^")
        or upper.endswith("=X")
        or upper.endswith("=F")
        or "-USD" in upper
        or upper.endswith(" EQUITY")
        or upper.endswith(" INDEX")
    ):
        return None

    suffix = ""
    if "." in raw:
        head, _, tail = raw.rpartition(".")
        if head:
            suffix = "." + tail.upper()
    if suffix in _US_SHARE_CLASSES:
        suffix = ""

    mapping = config.get("relative_momentum_benchmark_map") or BENCHMARK_MAP
    mapping = {
        str(key).upper(): str(value)
        for key, value in mapping.items()
        if str(value).strip()
    }
    return mapping.get(suffix)


def _effective_session(symbol: str, as_of_date: str) -> str:
    """The last completed session for an intraday run; the requested date otherwise."""
    from tradingagents.dataflows.prices import session_closed

    as_of = str(as_of_date or "").strip()[:10]
    try:
        date.fromisoformat(as_of)
    except ValueError as exc:
        raise ValueError(f"invalid analysis date {as_of_date!r}") from exc
    if session_closed(symbol, as_of) is False:
        return (date.fromisoformat(as_of) - timedelta(days=1)).isoformat()
    return as_of


def _closes(symbol: str, as_of_date: str) -> pd.Series:
    """Split-adjusted daily closes for a stock or Bloomberg index."""
    from tradingagents.dataflows.bars import prepare_bars
    from tradingagents.dataflows.vendors.bloomberg.blpapi_backend import price_series
    from tradingagents.dataflows.vendors.bloomberg.symbols import to_bloomberg

    start = (pd.to_datetime(as_of_date) - pd.DateOffset(years=5)).strftime("%Y-%m-%d")
    frame = price_series(to_bloomberg(symbol), start, as_of_date, adjustment_split=True)
    prepared = prepare_bars(
        frame[["Date", "Close"]], symbol, as_of_date, fill_gaps=False
    )
    prepared = prepared.copy()
    prepared["Date"] = pd.to_datetime(prepared["Date"]).dt.normalize()
    prepared = prepared.dropna(subset=["Date", "Close"]).sort_values("Date")
    prepared = prepared.drop_duplicates("Date", keep="last")
    return prepared.set_index("Date")["Close"].astype(float)


def _common_closes(stock: pd.Series, benchmark: pd.Series) -> pd.DataFrame:
    joined = pd.concat({"stock": stock, "bench": benchmark}, axis=1).dropna()
    return joined.sort_index()


def _months_before(day: date, months: int) -> date:
    total = day.year * 12 + (day.month - 1) - months
    year, month_zero = divmod(total, 12)
    month = month_zero + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last_day))


def _session_return(closes: pd.Series, sessions: int) -> float | None:
    if len(closes) <= sessions:
        return None
    return float((closes.iloc[-1] / closes.iloc[-1 - sessions] - 1.0) * 100.0)


def _return_since(closes: pd.Series, start) -> tuple[float | None, str]:
    subset = closes[closes.index <= pd.Timestamp(start)]
    if subset.empty:
        return None, ""
    start_date = subset.index[-1]
    return float((closes.iloc[-1] / subset.iloc[-1] - 1.0) * 100.0), start_date.date().isoformat()


def _beta_stats(
    joined: pd.DataFrame, window: int, min_observations: int
) -> tuple[float | None, float | None, int]:
    returns = joined.pct_change(fill_method=None).dropna()
    if len(returns) < min_observations:
        return None, None, len(returns)
    sample = returns.tail(window)
    variance = sample["bench"].var()
    if variance is None or pd.isna(variance) or float(variance) <= 0:
        return None, None, len(sample)
    beta = float(sample["stock"].cov(sample["bench"]) / variance)
    correlation = float(sample["stock"].corr(sample["bench"]))
    if pd.isna(beta) or pd.isna(correlation):
        return None, None, len(sample)
    return beta, correlation ** 2, len(sample)


def _latest_field(frame: pd.DataFrame, column: str, as_of: str) -> tuple[float | None, str]:
    if frame is None or frame.empty or column not in frame.columns:
        return None, ""
    data = frame.copy()
    data["Date"] = pd.to_datetime(data["Date"]).dt.normalize()
    data = data[data["Date"] <= pd.Timestamp(as_of)].sort_values("Date")
    data = data.dropna(subset=[column])
    if data.empty:
        return None, ""
    row = data.iloc[-1]
    return float(row[column]), row["Date"].date().isoformat()


def _vendor_cross_check(
    symbol: str,
    benchmark: str,
    as_of: str,
    stock_5d: float | None,
    bench_5d: float | None,
    beta: float | None,
    beta_window: int,
) -> tuple[float | None, float | None, list[str]]:
    """Bloomberg's own 5D and beta, pinned to the same session and benchmark.

    The beta field's default window is not documented (our live check puts it
    near two years), so the request also sets START_DT/END_DT/REL_INDEX. The
    values are a sanity check only; the bar-derived figures stay controlling.
    """
    from tradingagents.dataflows.vendors.bloomberg.blpapi_backend import (
        historical_fields,
        reference_fields,
    )
    from tradingagents.dataflows.vendors.bloomberg.symbols import to_bloomberg

    warnings: list[str] = []
    vendor_5d: float | None = None
    vendor_beta: float | None = None
    try:
        target_key = to_bloomberg(symbol)
        benchmark_key = to_bloomberg(benchmark)
        start = (date.fromisoformat(as_of) - timedelta(days=10)).isoformat()
        target_hist = historical_fields(target_key, start, as_of, ("CHG_PCT_5D",))
        benchmark_hist = historical_fields(benchmark_key, start, as_of, ("CHG_PCT_5D",))
        target_5d, target_date = _latest_field(target_hist, "CHG_PCT_5D", as_of)
        benchmark_5d, benchmark_date = _latest_field(benchmark_hist, "CHG_PCT_5D", as_of)
        if target_date == as_of:
            vendor_5d = target_5d
        if stock_5d is not None and vendor_5d is not None and abs(stock_5d - vendor_5d) > 0.10:
            warnings.append(
                f"Bloomberg CHG_PCT_5D ({vendor_5d:+.2f}%) differs from the "
                f"bar-derived 5-session return ({stock_5d:+.2f}%)."
            )
        if bench_5d is not None and benchmark_5d is not None and abs(bench_5d - benchmark_5d) > 0.10:
            warnings.append(
                f"Bloomberg CHG_PCT_5D for {benchmark} ({benchmark_5d:+.2f}%) "
                f"differs from the bar-derived 5-session return ({bench_5d:+.2f}%)."
            )
        if benchmark_date != as_of:
            warnings.append(
                f"Bloomberg's benchmark 5D row is {benchmark_date or 'missing'}, "
                f"not the common session {as_of}; the cross-check is partial."
            )

        beta_start = (date.fromisoformat(as_of) - timedelta(days=365)).isoformat()
        overrides = {
            "BETA_OVERRIDE_PERIOD": "D",
            "BETA_OVERRIDE_START_DT": beta_start.replace("-", ""),
            "BETA_OVERRIDE_END_DT": as_of.replace("-", ""),
            "BETA_OVERRIDE_REL_INDEX": benchmark_key,
        }
        values = reference_fields(
            target_key, ("BETA_RAW_OVERRIDABLE",), overrides=overrides
        )
        raw_beta = values.get("BETA_RAW_OVERRIDABLE")
        if raw_beta is not None:
            vendor_beta = float(raw_beta)
        if beta is not None and vendor_beta is not None:
            tolerance = max(0.15, abs(beta) * 0.15)
            if abs(beta - vendor_beta) > tolerance:
                warnings.append(
                    f"Bloomberg BETA_RAW_OVERRIDABLE ({vendor_beta:.2f}) differs "
                    f"from the {beta_window}-session bar beta ({beta:.2f}); the "
                    "bar-derived value is controlling."
                )
    except Exception as exc:  # noqa: BLE001 - a cross-check must never sink the block
        logger.info("Relative-momentum vendor cross-check unavailable: %s", exc)
    return vendor_5d, vendor_beta, warnings


@dataclass
class RelativeMomentum:
    symbol: str
    benchmark: str
    as_of: str
    status: str
    stock_5d: float | None = None
    benchmark_5d: float | None = None
    excess_5d: float | None = None
    stock_1m: float | None = None
    benchmark_1m: float | None = None
    excess_1m: float | None = None
    start_1m: str = ""
    stock_3m: float | None = None
    benchmark_3m: float | None = None
    excess_3m: float | None = None
    start_3m: str = ""
    stock_6m: float | None = None
    benchmark_6m: float | None = None
    excess_6m: float | None = None
    start_6m: str = ""
    beta: float | None = None
    beta_observations: int = 0
    beta_r2: float | None = None
    beta_adjusted_excess_5d: float | None = None
    beta_adjusted_excess_1m: float | None = None
    beta_adjusted_excess_3m: float | None = None
    beta_adjusted_excess_6m: float | None = None
    beta_window: int = BETA_WINDOW_DEFAULT
    vendor_5d: float | None = None
    vendor_beta: float | None = None
    warnings: list[str] = field(default_factory=list)
    source_refs: list[str] = field(default_factory=list)
    reason: str = ""

    @property
    def beta_available(self) -> bool:
        return self.beta is not None and self.beta_observations >= MIN_BETA_OBSERVATIONS

    def prompt_block(self) -> str:
        if self.status == UNAVAILABLE:
            return (
                "RELATIVE MOMENTUM: unavailable"
                + (f" ({self.reason})" if self.reason else "")
                + ". Do not fabricate a benchmark return or beta; use the absolute "
                "chart only."
            )

        lines = [
            f"RELATIVE MOMENTUM (deterministic, completed session {self.as_of}; "
            f"benchmark {self.benchmark})",
            "",
            "| Window | Stock | Benchmark | Raw excess | Beta | Beta-adjusted excess | Evidence |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]

        def ids_for(window: str, raw_excess: float | None, adjusted: float | None) -> str:
            ids: list[str] = []
            if raw_excess is not None and abs(raw_excess) > 1e-9:
                ids.append(
                    f"tech_excess_return_{window}_{'above' if raw_excess > 0 else 'below'}"
                )
            if (
                self.beta_available
                and adjusted is not None
                and abs(adjusted) > 1e-9
            ):
                ids.append(
                    "tech_beta_adjusted_excess_"
                    f"{window}_{'above' if adjusted > 0 else 'below'}"
                )
            return ", ".join(ids) or "n/a"

        beta_text = f"{self.beta:.2f}" if self.beta_available else "n/a"
        rows = (
            ("5 sessions", "5d", self.stock_5d, self.benchmark_5d,
             self.excess_5d, self.beta_adjusted_excess_5d, ""),
            ("1 month", "1m", self.stock_1m, self.benchmark_1m,
             self.excess_1m, self.beta_adjusted_excess_1m, self.start_1m),
            ("3 months", "3m", self.stock_3m, self.benchmark_3m,
             self.excess_3m, self.beta_adjusted_excess_3m, self.start_3m),
            ("6 months", "6m", self.stock_6m, self.benchmark_6m,
             self.excess_6m, self.beta_adjusted_excess_6m, self.start_6m),
        )
        for label, key, stock, bench, excess, adjusted, start in rows:
            if stock is None or bench is None:
                continue
            window = f"{label} ({start} to {self.as_of})" if start else label
            adjusted_text = (
                f"{adjusted:+.2f}pp"
                if self.beta_available and adjusted is not None
                else "n/a"
            )
            lines.append(
                f"| {window} | {stock:+.2f}% | {bench:+.2f}% | "
                f"{excess:+.2f}pp | {beta_text} | {adjusted_text} | "
                f"{ids_for(key, excess, adjusted)} |"
            )
        lines.append("")
        if self.beta_available:
            lines.append(
                f"Beta: {self.beta:.2f} over {self.beta_observations} common daily "
                f"returns (R2 {self.beta_r2:.2f})."
            )
        else:
            lines.append(
                "Beta-adjusted excess: unavailable"
                + (f" ({self.reason})" if self.reason else "")
                + "."
            )
        lines.append(
            "Beta-adjusted excess is the heuristic sometimes called beta-adjusted "
            "alpha; it is not a regression intercept. Price returns are split-adjusted; "
            "no dividends and no FX conversion. This block is advisory timing/context "
            "only; it never changes the rating, fair value or target."
        )
        for warning in self.warnings:
            lines.append(f"Data quality: {warning}")
        return "\n".join(lines)

    def evidence_items(self) -> list:
        """The verified technical-evidence items, generated deterministically."""
        from tradingagents.research import technical

        items = []
        base_refs = [f"market_data:{self.as_of}", f"benchmark:{self.benchmark}"]
        if self.beta_available:
            base_refs.append(f"beta:computed:{self.beta_window}_sessions")
        if self.vendor_5d is not None:
            base_refs.append(f"bloomberg:CHG_PCT_5D:{self.as_of}")
        if self.vendor_beta is not None:
            base_refs.append(f"bloomberg:BETA_RAW_OVERRIDABLE:{self.as_of}")

        def add(
            evidence_id: str,
            metric: str,
            observed: float,
            comparison: float,
            direction: str,
            timeframe: str,
            *,
            beta: float | None = None,
            benchmark_return: float | None = None,
        ) -> None:
            item = technical.TechnicalEvidence(
                evidence_id=evidence_id,
                metric=metric,
                observed_value=round(float(observed), 4),
                comparison_value=round(float(comparison), 4),
                direction=direction,
                timeframe=timeframe,
                source_refs=list(base_refs),
                supports_action=False,
                benchmark=self.benchmark,
                benchmark_return=(
                    None if benchmark_return is None else round(float(benchmark_return), 4)
                ),
                beta=beta,
                beta_observations=self.beta_observations if beta is not None else None,
                beta_r2=self.beta_r2 if beta is not None else None,
            )
            validated = technical.validate(item)
            if validated.verification_status != technical.VERIFIED:
                logger.warning(
                    "Relative-momentum evidence %s did not verify: %s",
                    evidence_id,
                    validated.verification_status,
                )
            items.append(validated)

        windows = (
            ("5d", self.stock_5d, self.benchmark_5d, self.excess_5d,
             self.beta_adjusted_excess_5d, f"5 sessions to {self.as_of}"),
            ("1m", self.stock_1m, self.benchmark_1m, self.excess_1m,
             self.beta_adjusted_excess_1m,
             f"1 month to {self.as_of} from {self.start_1m}"),
            ("3m", self.stock_3m, self.benchmark_3m, self.excess_3m,
             self.beta_adjusted_excess_3m,
             f"3 months to {self.as_of} from {self.start_3m}"),
            ("6m", self.stock_6m, self.benchmark_6m, self.excess_6m,
             self.beta_adjusted_excess_6m,
             f"6 months to {self.as_of} from {self.start_6m}"),
        )
        for key, stock, bench, excess, adjusted, timeframe in windows:
            if stock is None or bench is None:
                continue
            if excess is not None and abs(excess) > 1e-9:
                above = excess > 0
                add(
                    f"tech_excess_return_{key}_{'above' if above else 'below'}",
                    f"excess_return_{key}",
                    stock,
                    bench,
                    "above" if above else "below",
                    timeframe,
                    benchmark_return=bench,
                )
            if (
                self.beta_available
                and adjusted is not None
                and abs(adjusted) > 1e-9
            ):
                comparison = self.beta * bench
                add(
                    f"tech_beta_adjusted_excess_{key}_"
                    f"{'above' if adjusted > 0 else 'below'}",
                    f"beta_adjusted_excess_{key}",
                    stock,
                    comparison,
                    "above" if adjusted > 0 else "below",
                    timeframe,
                    beta=self.beta,
                    benchmark_return=bench,
                )
        return items


def compute_relative_momentum(
    symbol: str, as_of_date: str, config: dict | None = None
) -> RelativeMomentum | None:
    """Build the point-in-time block, or None when the feature is not applicable."""
    config = config or get_config()
    benchmark = benchmark_for(symbol, config)
    if not benchmark:
        return None
    if not _bloomberg_ready(config):
        return None

    symbol = str(symbol or "").strip()
    beta_window = int(config.get("relative_momentum_beta_window") or BETA_WINDOW_DEFAULT)
    cross_check = bool(config.get("relative_momentum_cross_check", True))
    try:
        as_of = _effective_session(symbol, as_of_date)
        stock = _closes(symbol, as_of)
        bench = _closes(benchmark, as_of)
        joined = _common_closes(stock, bench)
        if joined.empty:
            raise ValueError("no common trading sessions between the stock and benchmark")
        as_of = joined.index[-1].date().isoformat()
        stock_5d = _session_return(joined["stock"], 5)
        bench_5d = _session_return(joined["bench"], 5)
        last_day = joined.index[-1].date()
        month_windows: dict[str, tuple[float | None, float | None, str]] = {}
        for label, months in (("1m", 1), ("3m", 3), ("6m", 6)):
            target = _months_before(last_day, months)
            stock_return, actual_start = _return_since(joined["stock"], target)
            bench_return, _ = _return_since(joined["bench"], target)
            month_windows[label] = (stock_return, bench_return, actual_start)
        stock_1m, bench_1m, actual_start_1m = month_windows["1m"]
        stock_3m, bench_3m, actual_start_3m = month_windows["3m"]
        stock_6m, bench_6m, actual_start_6m = month_windows["6m"]
        beta, r2, observations = _beta_stats(
            joined, beta_window, MIN_BETA_OBSERVATIONS
        )
        warnings: list[str] = []
        reason = ""
        if stock_5d is None:
            warnings.append("five-session return unavailable: fewer than six common sessions")
        if stock_1m is None:
            warnings.append(
                f"one-month return unavailable: no common close on or before "
                f"{_months_before(last_day, 1)}"
            )
        if stock_3m is None:
            warnings.append("three-month return unavailable: no common close in range")
        if stock_6m is None:
            warnings.append("six-month return unavailable: no common close in range")
        if beta is None:
            reason = f"beta needs {MIN_BETA_OBSERVATIONS} common daily returns"
            warnings.append(f"{reason}; only {observations} available")
        else:
            if observations < beta_window:
                warnings.append(
                    f"beta uses {observations} common daily returns, short of the "
                    f"{beta_window}-session target"
                )
            if beta < 0:
                warnings.append(
                    "beta is negative; the beta-adjusted excess reverses the sign of "
                    "the market move and is weak evidence"
                )
            if r2 is not None and r2 < 0.20:
                warnings.append(
                    f"beta R2 is low ({r2:.2f}); the beta-adjusted figure is weak evidence"
                )

        vendor_5d = vendor_beta = None
        if cross_check:
            vendor_5d, vendor_beta, cross_warnings = _vendor_cross_check(
                symbol, benchmark, as_of, stock_5d, bench_5d, beta, beta_window
            )
            warnings.extend(cross_warnings)

        raw_available = any(
            value is not None
            for value in (stock_5d, stock_1m, stock_3m, stock_6m)
        )
        full = (
            raw_available
            and stock_5d is not None
            and stock_1m is not None
            and stock_3m is not None
            and stock_6m is not None
            and beta is not None
            and r2 is not None
        )
        status = UNAVAILABLE if not raw_available else (VERIFIED if full else PARTIAL)
        if status == UNAVAILABLE:
            reason = reason or "no usable common price history"

        result = RelativeMomentum(
            symbol=symbol,
            benchmark=benchmark,
            as_of=as_of,
            status=status,
            stock_5d=stock_5d,
            benchmark_5d=bench_5d,
            excess_5d=(stock_5d - bench_5d) if stock_5d is not None and bench_5d is not None else None,
            stock_1m=stock_1m,
            benchmark_1m=bench_1m,
            excess_1m=(stock_1m - bench_1m) if stock_1m is not None and bench_1m is not None else None,
            start_1m=actual_start_1m,
            stock_3m=stock_3m,
            benchmark_3m=bench_3m,
            excess_3m=(stock_3m - bench_3m) if stock_3m is not None and bench_3m is not None else None,
            start_3m=actual_start_3m,
            stock_6m=stock_6m,
            benchmark_6m=bench_6m,
            excess_6m=(stock_6m - bench_6m) if stock_6m is not None and bench_6m is not None else None,
            start_6m=actual_start_6m,
            beta=beta,
            beta_observations=observations,
            beta_r2=r2,
            beta_adjusted_excess_5d=(
                stock_5d - beta * bench_5d
                if beta is not None and stock_5d is not None and bench_5d is not None
                else None
            ),
            beta_adjusted_excess_1m=(
                stock_1m - beta * bench_1m
                if beta is not None and stock_1m is not None and bench_1m is not None
                else None
            ),
            beta_adjusted_excess_3m=(
                stock_3m - beta * bench_3m
                if beta is not None and stock_3m is not None and bench_3m is not None
                else None
            ),
            beta_adjusted_excess_6m=(
                stock_6m - beta * bench_6m
                if beta is not None and stock_6m is not None and bench_6m is not None
                else None
            ),
            beta_window=beta_window,
            vendor_5d=vendor_5d,
            vendor_beta=vendor_beta,
            warnings=warnings,
            source_refs=[f"market_data:{as_of}", f"benchmark:{benchmark}"],
            reason=reason,
        )
        return result
    except Exception as exc:  # noqa: BLE001 - optional context must not end the run
        logger.info("Relative momentum unavailable for %s: %s", symbol, exc)
        return RelativeMomentum(
            symbol=symbol,
            benchmark=benchmark,
            as_of=str(as_of_date or "")[:10],
            status=UNAVAILABLE,
            reason=str(exc) or type(exc).__name__,
        )
