"""A numeric last close for valuation, without parsing a report by eye.

The model's valuation needs one market input — the share price on the run date.
It is read through the configured vendor chain like any other price, so the
valuation moves with the run rather than with a number someone typed once.
"""

from __future__ import annotations

import csv
from datetime import UTC, date, datetime, time, timedelta

import pandas as pd
import pytz

from tradingagents.dataflows.bars import load_bars
from tradingagents.dataflows.errors import NoMarketDataError
from tradingagents.dataflows.router import route_to_vendor


def parse_last_close(text: str) -> float | None:
    """The last ``Close`` in the CSV a stock-data vendor returns."""
    if not text or text.startswith(("DATA_UNAVAILABLE", "NO_DATA_AVAILABLE")):
        return None
    rows = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if len(rows) < 2:
        return None
    try:
        reader = csv.DictReader(rows)
        fields = {name.lower(): name for name in (reader.fieldnames or [])}
        close_key = fields.get("close")
        date_key = fields.get("date") or fields.get("timestamp")
        if close_key is None:
            return None
        dated: list[tuple[str, str]] = []
        undated: list[str] = []
        for row in reader:
            value = row.get(close_key)
            if not value:
                continue
            stamp = row.get(date_key) if date_key else ""
            if stamp:
                dated.append((str(stamp), value))
            else:
                undated.append(value)
        # Vendors disagree on row order (Alpha Vantage is newest-first), so the
        # latest close is the greatest date, not the last row.
        if dated:
            return float(max(dated, key=lambda item: item[0])[1])
        return float(undated[-1]) if undated else None
    except (csv.Error, KeyError, TypeError, ValueError):
        return None


def parse_last_bars(text: str) -> list[dict]:
    """The vendor CSV as normalised BAR dicts, oldest last (same order as sent)."""
    if not text or text.startswith(("DATA_UNAVAILABLE", "NO_DATA_AVAILABLE")):
        return []
    rows = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if len(rows) < 2:
        return []
    try:
        reader = csv.DictReader(rows)
        fields = {name.lower(): name for name in (reader.fieldnames or [])}
        wanted = {
            "date": fields.get("date") or fields.get("timestamp"),
            "open": fields.get("open"),
            "high": fields.get("high"),
            "low": fields.get("low"),
            "close": fields.get("close"),
            "volume": fields.get("volume"),
        }
        if not wanted["close"]:
            return []
        bars: list[dict] = []
        for row in reader:
            if not row.get(wanted["close"]):
                continue
            item = {"Date": row.get(wanted["date"], "") if wanted["date"] else ""}
            for key in ("open", "high", "low", "close", "volume"):
                item[key.capitalize()] = row.get(wanted[key], "") if wanted[key] else ""
            bars.append(item)
        return bars
    except (csv.Error, KeyError, TypeError, ValueError):
        return []


def completed_bars(bars: list[dict], as_of: str) -> list[dict]:
    """Bars from sessions strictly before ``as_of`` (excludes an intraday print)."""
    target = str(as_of or "")[:10]
    return [
        bar for bar in (bars or [])
        if str(bar.get("Date") or "")[:10] < target
    ]


def last_completed_bar(bars: list[dict], as_of: str) -> dict | None:
    completed = completed_bars(bars, as_of)
    if not completed:
        return None
    return max(completed, key=lambda bar: str(bar.get("Date") or ""))


def last_bars(symbol: str, as_of: str, lookback_days: int = 15) -> list[dict]:
    """Bars on or before ``as_of`` for session validation; empty on failure."""
    try:
        as_of_date = date.fromisoformat(str(as_of)[:10])
    except ValueError:
        return []
    start = (as_of_date - timedelta(days=lookback_days)).isoformat()
    try:
        text = route_to_vendor("get_stock_data", symbol, start, as_of_date.isoformat())
    except Exception:  # noqa: BLE001 - a session probe must never end a run
        return []
    return parse_last_bars(text)


# The regular-session close by listing suffix. The table is configuration, not
# a company branch: an unknown venue returns None and never claims a close.
_SESSIONS = {
    ".TW": ("Asia/Taipei", time(13, 30)),
    ".T": ("Asia/Tokyo", time(15, 0)),
    ".HK": ("Asia/Hong_Kong", time(16, 0)),
    ".KS": ("Asia/Seoul", time(15, 30)),
    ".KQ": ("Asia/Seoul", time(15, 30)),
    ".SI": ("Asia/Singapore", time(17, 0)),
    ".NS": ("Asia/Kolkata", time(15, 30)),
    ".BO": ("Asia/Kolkata", time(15, 30)),
    ".AX": ("Australia/Sydney", time(16, 0)),
    "": ("America/New_York", time(16, 0)),
}


def session_closed(
    symbol: str, as_of: str, now: datetime | None = None,
) -> bool | None:
    """Whether the regular session for ``as_of`` has closed.

    ``None`` means the venue is unknown: the caller must not turn an intraday
    print into a verified close. A historical date is closed by definition.
    """
    try:
        target = date.fromisoformat(str(as_of)[:10])
    except ValueError:
        return None
    current = (now or datetime.now(UTC)).astimezone(UTC)
    if target < current.date():
        return True
    if target > current.date():
        return False
    suffix = ""
    text = str(symbol or "").upper()
    for candidate in sorted(_SESSIONS, key=len, reverse=True):
        if candidate and text.endswith(candidate):
            suffix = candidate
            break
    if suffix not in _SESSIONS:
        return None
    tz_name, close = _SESSIONS[suffix]
    local = current.astimezone(pytz.timezone(tz_name))
    return local.time() >= close


def last_close(symbol: str, as_of: str, lookback_days: int = 15) -> float | None:
    """Latest close on or before ``as_of``, or ``None`` if no vendor could serve it.

    A valuation that cannot get a price is a degraded valuation, not a failed
    run: the caller falls back to its own price and says so.
    """
    try:
        as_of_date = date.fromisoformat(str(as_of)[:10])
    except ValueError:
        return None
    start = (as_of_date - timedelta(days=lookback_days)).isoformat()
    try:
        text = route_to_vendor("get_stock_data", symbol, start, as_of_date.isoformat())
    except Exception:  # noqa: BLE001 - a price lookup must never end a run
        return None
    return parse_last_close(text)


def _empty_closes() -> pd.Series:
    """No prices: an empty *dated* series, so callers can slice it like any other."""
    return pd.Series(dtype="float64", index=pd.DatetimeIndex([]))


def closes(symbol: str, start_date: str, end_date: str) -> pd.Series:
    """Daily closes over ``[start_date, end_date]`` from the configured price chain.

    Scoring a past decision follows the same chain as the analysis itself —
    Bloomberg first, Yahoo only where it is a configured fallback — so the memory
    log never reads from a source the run would refuse to use.

    No rows for the symbol returns an empty series: the caller leaves the
    decision pending, as it always has. A vendor outage or a configuration
    problem raises, so it is reported instead of retried silently forever.
    """
    try:
        frame = load_bars(symbol, end_date, fill_gaps=False)
    except NoMarketDataError:
        return _empty_closes()
    if frame is None or frame.empty:
        return _empty_closes()

    dates = pd.to_datetime(frame["Date"])
    window = frame[(dates >= pd.to_datetime(start_date)) & (dates <= pd.to_datetime(end_date))]
    if window.empty:
        return _empty_closes()
    return pd.Series(
        pd.to_numeric(window["Close"], errors="coerce").to_numpy(),
        index=pd.DatetimeIndex(pd.to_datetime(window["Date"])),
        dtype="float64",
    )
