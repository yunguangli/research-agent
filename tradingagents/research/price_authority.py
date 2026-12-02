"""Which share price may control the valuation, and when two values conflict.

A price is not just a number: it has an authority. A price the caller supplied for
this run, or the verified close of the analysis date, outranks a price quoted in an
older research note, which in turn outranks a value stored in the model spec. A
price reverse-derived from a market capitalisation is the weakest candidate of all:
it must never displace a verified close, and it is normally a consistency check
rather than an input.

The point of the ranking is that the kernel cannot catch a wrong price. In the
6857.T run the market close was 29,485 and a four-day-old note implied 32,980; both
reconcile with their own market capitalisation, so every arithmetic identity passed
while the repair silently replaced the session close with the older value. Only the
source class distinguishes them.

The module is deliberately data-only. It does not fetch a price, read a state or
write a report; callers resolve a price once and carry a ``PriceResolution``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from . import contracts

USER_EXPLICIT = "USER_EXPLICIT"
VERIFIED_CLOSE = "VERIFIED_CLOSE"
REPORT_PRICE = "REPORT_PRICE"
SPEC_PRICE = "SPEC_PRICE"
DERIVED = "DERIVED_FROM_MARKET_CAP"
UNKNOWN = ""

SOURCES = (USER_EXPLICIT, VERIFIED_CLOSE, REPORT_PRICE, SPEC_PRICE, DERIVED)

_RANK = {
    USER_EXPLICIT: 4,
    VERIFIED_CLOSE: 3,
    REPORT_PRICE: 2,
    SPEC_PRICE: 1,
    DERIVED: 0,
    UNKNOWN: -1,
}

# The tolerance used everywhere a price is compared: one percent, matching the
# existing price-conflict snapshot. It absorbs display rounding without letting a
# real move through.
TOLERANCE = 0.01


@dataclass(frozen=True)
class PriceResolution:
    """One controlling price with the class of evidence behind it."""

    value: float | None = None
    source: str = UNKNOWN
    as_of: str = ""
    ref: str = ""
    ticker: str = ""
    currency: str = ""
    note: str = ""
    # The session behind the value: a close is not the same evidence as an
    # intraday print or a single locked trade.
    session: str = ""
    session_status: str = ""
    session_reasons: tuple[str, ...] = ()
    # While the exchange is open the valuation uses the last completed close;
    # the intraday print is carried separately as timing evidence.
    intraday_value: float | None = None
    intraday_as_of: str = ""
    intraday_ref: str = ""

    @property
    def rank(self) -> int:
        return rank_of(self.source)

    @property
    def verified(self) -> bool:
        """Whether the price is usable as a controlling input."""
        return self.rank >= _RANK[VERIFIED_CLOSE]

    @property
    def explicit(self) -> bool:
        return self.source == USER_EXPLICIT

    def to_dict(self) -> dict:
        return {
            "value": self.value,
            "source": self.source,
            "as_of": self.as_of,
            "ref": self.ref,
            "ticker": self.ticker,
            "currency": self.currency,
            "note": self.note,
            "session": self.session,
            "session_status": self.session_status,
            "session_reasons": list(self.session_reasons),
            "intraday_value": self.intraday_value,
            "intraday_as_of": self.intraday_as_of,
            "intraday_ref": self.intraday_ref,
        }

    @classmethod
    def from_dict(cls, data: dict | None) -> PriceResolution:
        data = data if isinstance(data, dict) else {}
        try:
            value = float(data.get("value")) if data.get("value") is not None else None
        except (TypeError, ValueError):
            value = None
        return cls(
            value=value,
            source=str(data.get("source") or UNKNOWN),
            as_of=str(data.get("as_of") or ""),
            ref=str(data.get("ref") or ""),
            ticker=str(data.get("ticker") or ""),
            currency=str(data.get("currency") or ""),
            note=str(data.get("note") or ""),
            session=str(data.get("session") or ""),
            session_status=str(data.get("session_status") or ""),
            session_reasons=tuple(
                str(reason) for reason in (data.get("session_reasons") or [])
            ),
            intraday_value=(
                float(data["intraday_value"])
                if data.get("intraday_value") is not None else None
            ),
            intraday_as_of=str(data.get("intraday_as_of") or ""),
            intraday_ref=str(data.get("intraday_ref") or ""),
        )

    @classmethod
    def from_state(cls, state: dict) -> PriceResolution:
        """The resolution a run recorded, for a later step that must not re-pick it."""
        try:
            value = float(state.get("research_price") or 0) or None
        except (TypeError, ValueError):
            value = None
        return cls(
            value=value,
            source=str(state.get("price_source") or UNKNOWN),
            as_of=str(state.get("price_as_of") or ""),
            ref=str(state.get("price_ref") or ""),
            ticker=str(state.get("company_of_interest") or ""),
            currency=str(state.get("currency") or ""),
            note=str(state.get("price_note") or ""),
            session=str(state.get("price_session") or ""),
            session_status=str(state.get("price_session_status") or ""),
            session_reasons=tuple(
                str(reason) for reason in (state.get("price_session_reasons") or [])
            ),
            intraday_value=(
                float(state["intraday_price"])
                if state.get("intraday_price") is not None else None
            ),
            intraday_as_of=str(state.get("intraday_as_of") or ""),
            intraday_ref=str(state.get("intraday_ref") or ""),
        )

    @classmethod
    def from_spec(cls, spec) -> PriceResolution:
        """The resolution stored on a model spec, if the spec carries one."""
        valuation = getattr(spec, "valuation", None)
        if valuation is None:
            return cls()
        try:
            value = float(getattr(valuation, "price", None) or 0) or None
        except (TypeError, ValueError):
            value = None
        return cls(
            value=value,
            source=str(getattr(valuation, "price_source", "") or UNKNOWN),
            as_of=str(getattr(valuation, "price_as_of", "") or ""),
            ref=str(getattr(valuation, "price_ref", "") or ""),
            ticker=str(getattr(spec, "ticker", "") or ""),
            currency=str(getattr(spec, "currency", "") or ""),
            session=str(getattr(valuation, "price_session", "") or ""),
            session_status=str(getattr(valuation, "price_session_status", "") or ""),
        )

    def with_context(self, *, ticker: str = "", currency: str = "") -> PriceResolution:
        return replace(
            self,
            ticker=ticker or self.ticker,
            currency=currency or self.currency,
        )

    def with_intraday(
        self, value: float | None, as_of: str = "", ref: str = "",
    ) -> PriceResolution:
        if value is None:
            return self
        return replace(
            self, intraday_value=float(value), intraday_as_of=str(as_of or ""),
            intraday_ref=str(ref or ""),
        )

    def with_session(
        self, validation: PriceValidation, *, session: str = "",
    ) -> PriceResolution:
        """Attach the session verdict; a failed close loses its close authority."""
        source = self.source
        if not validation.verified and source == VERIFIED_CLOSE:
            source = REPORT_PRICE
        note = self.note
        rendered = validation.render()
        if rendered and rendered not in note:
            note = (note + " " + rendered).strip()
        return replace(
            self,
            source=source,
            note=note,
            session=session or self.session,
            session_status=validation.status,
            session_reasons=tuple(validation.reasons),
        )


@dataclass(frozen=True)
class PriceValidation:
    """Whether a market session can support a verified close."""

    status: str = contracts.INCOMPLETE
    reasons: tuple[str, ...] = ()
    zero_volume: bool = False
    single_print: bool = False
    near_limit: bool = False
    second_source_agrees: bool | None = None
    session_closed: bool | None = None

    @property
    def verified(self) -> bool:
        return bool(
            self.status == contracts.COMPLETE_OFFICIAL_CLOSE
            and not self.zero_volume
            and not self.single_print
            and not self.near_limit
            and self.second_source_agrees is not False
            and self.session_closed is not False
        )

    @property
    def technical_reliable(self) -> bool:
        return self.verified

    def render(self) -> str:
        parts = [self.status or contracts.INCOMPLETE]
        if self.reasons:
            parts.append("; ".join(self.reasons))
        text = "session " + ": ".join(parts)
        return text if self.verified else text + " (unreliable)"


def _row_value(row, *names: str):
    for name in names:
        if isinstance(row, dict):
            if name in row:
                return row[name]
            lower = {str(key).lower(): value for key, value in row.items()}
            if name.lower() in lower:
                return lower[name.lower()]
        else:
            value = getattr(row, name, None)
            if value is not None:
                return value
    return None


def validate_session(
    bars,
    *,
    second_source_close: float | None = None,
    daily_limit_pct: float | None = None,
    tolerance: float = TOLERANCE,
    session_closed: bool | None = None,
    market: str = "",
) -> PriceValidation:
    """Validate the last bar as a usable close.

    The checks are deliberately conservative and exchange-agnostic: a zero
    volume, a single locked print, a second source that disagrees, or a session
    that has not closed is not a verified close. A daily limit is only applied
    when the caller supplies one, or when the named market has a configured
    limit; an unknown market never invents one.
    """
    near_limit_fraction = 0.9
    if daily_limit_pct is None and market:
        # The packaged market rules are the only source of a daily limit: an
        # unlisted market resolves to the neutral default (no limit), so the
        # validator never invents a cap from the ticker's exchange suffix.
        try:
            from tradingagents import config as _config

            rules = _config.market_rules(market)
            configured = rules.get("daily_limit_pct")
            if configured not in (None, ""):
                daily_limit_pct = float(configured)
            fraction = rules.get("limit_move_near_fraction")
            if fraction not in (None, ""):
                near_limit_fraction = float(fraction)
        except (ImportError, TypeError, ValueError):
            daily_limit_pct = None
    rows = list(bars or [])
    reasons: list[str] = []
    if not rows:
        # A vendor may return only a close. That is acceptable only when the
        # caller has established that the session is complete; otherwise it is
        # an unverified print.
        if session_closed is True:
            return PriceValidation(
                status=contracts.COMPLETE_OFFICIAL_CLOSE,
                reasons=("no session bars; the completed close is accepted",),
                session_closed=True,
            )
        return PriceValidation(
            status=contracts.INCOMPLETE, reasons=("no price bars",),
            session_closed=session_closed,
        )
    last = rows[-1]
    try:
        close = float(_row_value(last, "Close", "close") or 0)
    except (TypeError, ValueError):
        close = 0.0
    try:
        volume = float(_row_value(last, "Volume", "volume") or 0)
    except (TypeError, ValueError):
        volume = 0.0
    zero_volume = volume <= 0
    if zero_volume:
        reasons.append("zero volume")
    single_print = len(rows) < 2
    if not single_print:
        high = _row_value(last, "High", "high")
        low = _row_value(last, "Low", "low")
        try:
            single_print = bool(
                high is not None and low is not None
                and abs(float(high) - float(low)) <= 1e-9
                and abs(float(high) - close) <= 1e-9
            )
        except (TypeError, ValueError):
            single_print = False
    if single_print:
        reasons.append("single print")

    second_source_agrees: bool | None = None
    if second_source_close is not None and close:
        try:
            second = float(second_source_close)
        except (TypeError, ValueError):
            second = 0.0
        if second:
            second_source_agrees = abs(close - second) / max(abs(close), abs(second)) <= tolerance
            if not second_source_agrees:
                reasons.append("a second source disagrees")

    near_limit = False
    if daily_limit_pct and daily_limit_pct > 0 and len(rows) >= 2:
        try:
            previous = float(_row_value(rows[-2], "Close", "close") or 0)
        except (TypeError, ValueError):
            previous = 0.0
        if previous:
            move_pct = abs(close / previous - 1.0) * 100.0
            near_limit = move_pct >= float(daily_limit_pct) * near_limit_fraction
            if near_limit:
                reasons.append("near the daily price limit")

    if session_closed is False:
        reasons.append("the exchange session has not closed")

    if zero_volume or single_print or second_source_agrees is False:
        status = contracts.SINGLE_PRINT if single_print and not zero_volume else contracts.INCOMPLETE
    elif near_limit or session_closed is False:
        status = contracts.PROVISIONAL
    else:
        status = contracts.COMPLETE_OFFICIAL_CLOSE
    return PriceValidation(
        status=status,
        reasons=tuple(reasons),
        zero_volume=zero_volume,
        single_print=single_print,
        near_limit=near_limit,
        second_source_agrees=second_source_agrees,
        session_closed=session_closed,
    )


def rank_of(source: str) -> int:
    return _RANK.get(str(source or UNKNOWN), _RANK[UNKNOWN])


def same_security(a: PriceResolution, b: PriceResolution) -> bool:
    """Whether two resolutions claim the same instrument and currency.

    An unstated side is not a mismatch: older checkpoints do not carry either, and
    refusing to compare would hide a real conflict.
    """
    if a.ticker and b.ticker and a.ticker != b.ticker:
        return False
    return not (a.currency and b.currency and a.currency != b.currency)


def differs(a: float | None, b: float | None, tolerance: float = TOLERANCE) -> bool:
    if a is None or b is None:
        return False
    if not a or not b:
        return False
    return abs(float(a) - float(b)) / max(abs(float(a)), abs(float(b))) > tolerance


def authority_rejection(
    current: PriceResolution | None,
    proposed: PriceResolution | None,
) -> str:
    """Why ``proposed`` may not replace ``current``; empty when it may.

    Two outcomes are distinguished: a lower source class (rejected outright) and
    two values at the same class (a conflict that blocks publication, because no
    deterministic rule can choose between them).
    """
    if current is None or proposed is None:
        return ""
    if not current.value or not proposed.value:
        return ""
    if not same_security(current, proposed):
        return "SECURITY_MISMATCH: the proposed price names a different instrument"
    if proposed.rank < current.rank:
        return (
            f"LOWER_AUTHORITY_SOURCE: a {proposed.source or 'UNCLASSIFIED'} price "
            f"of {proposed.value:,.0f} cannot replace the {current.source} price of "
            f"{current.value:,.0f}"
        )
    if proposed.rank > current.rank:
        return ""
    if differs(current.value, proposed.value):
        return (
            f"AUTHORITY_CONFLICT: two {current.source} prices disagree "
            f"({current.value:,.0f} from {current.ref or 'unstated source'} vs "
            f"{proposed.value:,.0f} from {proposed.ref or 'unstated source'})"
        )
    return ""


def conflict_reason(
    a: PriceResolution, b: PriceResolution, tolerance: float = TOLERANCE
) -> str:
    """A same-authority disagreement, or empty when the two can be reconciled."""
    if not same_security(a, b):
        return (
            "the controlling prices name different instruments "
            f"({a.ticker or 'unstated'} vs {b.ticker or 'unstated'})"
        )
    if a.rank != b.rank:
        return ""
    if not differs(a.value, b.value, tolerance):
        return ""
    return (
        f"two {a.source or 'unclassified'} prices disagree: "
        f"{float(a.value or 0):,.0f} ({a.ref or 'unstated source'}) vs "
        f"{float(b.value or 0):,.0f} ({b.ref or 'unstated source'})"
    )


def describe(resolution: PriceResolution) -> str:
    """One line for a report header, e.g. ``29,485 (VERIFIED_CLOSE, as of ...)``."""
    if not resolution.value:
        return "no controlling share price"
    parts = [f"{float(resolution.value):,.0f}"]
    if resolution.source:
        parts.append(resolution.source)
    if resolution.as_of:
        parts.append(f"as of {resolution.as_of}")
    if resolution.session:
        parts.append(resolution.session)
    if resolution.session_status:
        parts.append(resolution.session_status)
    if resolution.session_reasons:
        parts.append("; ".join(resolution.session_reasons))
    if resolution.ref:
        parts.append(resolution.ref)
    return " (".join([parts[0], ", ".join(parts[1:])]) + (")" if len(parts) > 1 else "")
