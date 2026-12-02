"""Reported annual figures from the market-data vendor, for the model's actual years.

A corpus rarely prints a full-year attributable profit: earnings calls talk about
revenue and operating profit, and the filing that carries the rest may not be in
the folder. Asked to fill that gap, a model derives it — pretax less tax — and
gets a number that is internally consistent and wrong, because it ignores
minorities. That derivation then changes on every rebuild.

The vendor already holds the reported figure for every closed fiscal year, so it
is used here as the source for actual periods. The model still builds the
forecast; only the past is taken from data.

Point in time: the vendor dates a statement by the period it covers and reports
no filing date, so a year is used only when its period ended at least
``FILING_LAG_DAYS`` before the run date. Anything closer could have been filed
after the run and is withheld.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import date, timedelta

# Long enough for a Japanese 決算短信 (45 days) or a US 10-K (60-90 days) to be
# filed after the fiscal year closes.
FILING_LAG_DAYS = 90

# Label in the vendor's statement -> our metric name. "Net Income Common
# Stockholders" is the attributable figure; "Net Income" includes minorities and
# is only a fallback.
_ROWS = {
    "revenue": ("Total Revenue",),
    "operating_profit": ("Operating Income",),
    "net_profit": ("Net Income Common Stockholders", "Net Income"),
    "eps": ("Diluted EPS", "Basic EPS"),
}

# Applied only to a value that disagrees with the model's own: a 25% gap is a
# scale or currency mismatch (an ADR reporting in another currency), not a
# correction, and overriding it would poison every downstream ratio.
_MAX_CORRECTION = 0.25


class VendorFactsError(RuntimeError):
    """The vendor's statement could not be read; the build continues without it."""


@dataclass
class ReportedYear:
    """One fiscal year of reported figures, in the model's reporting unit."""

    period_end: str
    revenue: float | None = None
    operating_profit: float | None = None
    net_profit: float | None = None
    eps: float | None = None

    def get(self, metric: str) -> float | None:
        return getattr(self, metric, None)


def _scale(unit: str) -> float:
    text = str(unit or "").strip().upper().replace(" ", "_")
    suffix = text.rsplit("_", 1)[-1].lower() if "_" in text else ""
    if suffix in {"bn", "b", "billion"}:
        return 1e-9
    if suffix in {"m", "mm", "mn", "million"}:
        return 1e-6
    if suffix in {"k", "th", "thousand"}:
        return 1e-3
    if not suffix:
        return 1.0
    raise VendorFactsError(
        f"Unsupported model unit {unit!r}; use e.g. JPY_bn, TWD_m, KRW_k or USD"
    )


# Asian markets quote statements in billions (億/억/tn), the rest in millions.
# Only the suffix reaches ``_scale``, so the currency half is a placeholder and
# is never printed — the model states its own currency when it writes the spec.
_ASIA_MARKETS = (
    ".T", ".TW", ".TWO", ".KS", ".KQ", ".HK", ".SS", ".SZ", ".NS", ".BO",
    ".SI", ".KL", ".JK", ".BKK", ".SET", ".VN",
)


def statement_unit(ticker: str) -> str:
    """The scale to read this market's statements into (``LOCAL_bn``/``LOCAL_m``)."""
    text = str(ticker or "").strip().upper()
    return "LOCAL_bn" if any(text.endswith(suffix) for suffix in _ASIA_MARKETS) else "LOCAL_m"


def _number(text: str) -> float | None:
    try:
        return float(text.replace(",", "").strip())
    except (AttributeError, ValueError):
        return None


def parse_annual_statement(text: str, unit: str) -> dict[str, ReportedYear]:
    """``{period_end: figures}`` from the vendor's annual income statement CSV.

    The header carries one column per fiscal year, labelled by the period end,
    which is the same date a spec's periods use. Figures are printed in the
    reporting currency and scaled into the model's unit; EPS is not used, because
    the kernel derives it from net profit and the share counts.
    """
    if not text or "withheld" in text.lower() or text.startswith(
        ("DATA_UNAVAILABLE", "NO_DATA_AVAILABLE")
    ):
        raise VendorFactsError("The vendor returned no annual statement.")
    lines = text.splitlines()
    body = "\n".join(line for line in lines if not line.startswith("#"))
    rows = list(csv.reader(io.StringIO(body)))
    if not rows or len(rows[0]) < 2:
        raise VendorFactsError("The vendor's income statement has no period columns.")

    header = rows[0]
    periods = {index: column.strip()[:10] for index, column in enumerate(header) if index}
    periods = {index: end for index, end in periods.items() if end[:2] == "20"}

    scale = _scale(unit)
    years = {end: ReportedYear(period_end=end) for end in periods.values()}
    for row in rows[1:]:
        if not row or not row[0]:
            continue
        label = row[0].strip()
        for metric, names in _ROWS.items():
            if label not in names:
                continue
            for index, end in periods.items():
                if index >= len(row):
                    continue
                # An earlier, preferred row (attributable profit) must not be
                # overwritten by its fallback.
                if getattr(years[end], metric) is not None:
                    continue
                value = _number(row[index])
                if value is not None:
                    # EPS is per-share currency, not a statement amount: never
                    # scale it by the reporting unit.
                    setattr(
                        years[end], metric,
                        value if metric == "eps" else value * scale,
                    )
    return {
        end: year
        for end, year in years.items()
        if any(year.get(metric) is not None for metric in _ROWS)
    }


def is_public(period_end: str, as_of: str, lag_days: int = FILING_LAG_DAYS) -> bool:
    """Whether a fiscal year ended long enough before ``as_of`` to have been filed."""
    if not period_end or not as_of:
        return False
    try:
        ended = date.fromisoformat(period_end[:10])
        run = date.fromisoformat(as_of[:10])
    except ValueError:
        return False
    return ended + timedelta(days=lag_days) <= run


def _describe(years: dict[str, ReportedYear], as_of: str, header: str, noun: str) -> str:
    """Prompt text for the periods that were public by ``as_of``, or ``""``."""
    public = [year for end, year in sorted(years.items()) if is_public(end, as_of)]
    if not public:
        return ""
    lines = [header]
    for year in public:
        parts = []
        for metric, label in (
            ("revenue", "revenue"),
            ("operating_profit", "operating profit"),
            ("net_profit", "net profit attributable"),
        ):
            value = year.get(metric)
            if value is not None:
                parts.append(f"{label} {value:,.1f}")
        if parts:
            lines.append(f"- {noun} ended {year.period_end}: " + ", ".join(parts))
    return "\n".join(lines)


def describe(years: dict[str, ReportedYear], as_of: str) -> str:
    """Annual figures public by ``as_of`` — fallback evidence, never the first source."""
    return _describe(
        years,
        as_of,
        "REPORTED ANNUAL FIGURES (data vendor — fallback evidence): use these only for an "
        "actual year the documents do not state, and never as a derivation; where a "
        "document gives the figure, the document wins.",
        "year",
    )


def describe_quarters(years: dict[str, ReportedYear], as_of: str) -> str:
    """Quarterly figures public by ``as_of`` — for quarters the corpus never mentions."""
    return _describe(
        years,
        as_of,
        "REPORTED QUARTERLY FIGURES (data vendor — fallback evidence): use these only for a "
        "quarter the documents do not state; where a document gives the figure, the "
        "document wins.",
        "quarter",
    )


def fetch_annual(ticker: str, unit: str) -> dict[str, ReportedYear]:
    """The vendor's annual income statement, read once per build.

    Called without a run date: this is the vendor's present-day snapshot, and the
    public-period rule in :func:`is_public` decides which years may be used.
    """
    from tradingagents.dataflows.router import route_to_vendor

    try:
        text = route_to_vendor("get_income_statement", ticker, "annual", None)
    except Exception as exc:  # noqa: BLE001 - a missing statement must not stop a build
        raise VendorFactsError(f"No annual statement for {ticker}: {exc}") from exc
    return parse_annual_statement(str(text), unit)


def fetch_quarters(ticker: str, unit: str) -> dict[str, ReportedYear]:
    """The vendor's quarterly income statement: what fills the quarters the corpus lacks."""
    from tradingagents.dataflows.router import route_to_vendor

    try:
        text = route_to_vendor("get_income_statement", ticker, "quarterly", None)
    except Exception as exc:  # noqa: BLE001 - a missing statement must not stop a build
        raise VendorFactsError(f"No quarterly statement for {ticker}: {exc}") from exc
    return parse_annual_statement(str(text), unit)


_VENDOR_SHARES = re.compile(
    r"^\s*Shares Outstanding \(m\):\s*([\d,]+(?:\.\d+)?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def fetch_shares_outstanding(ticker: str, as_of: str) -> float | None:
    """Bloomberg's current shares outstanding, in millions, or None.

    The overview is a present-day reference snapshot. ``get_fundamentals``
    withholds it for a historical run, so this returns None and the spec keeps
    the corpus count rather than using a future share count.
    """
    try:
        from tradingagents.dataflows.router import route_to_vendor

        text = str(route_to_vendor("get_fundamentals", ticker, as_of) or "")
    except Exception:  # noqa: BLE001 - vendor absence is a fallback, not a failure
        return None
    match = _VENDOR_SHARES.search(text)
    if match is None:
        return None
    try:
        value = float(match.group(1).replace(",", ""))
    except ValueError:
        return None
    return value if value > 0 else None


def attach_vendor_shares(
    spec,
    shares_m: float | None,
    as_of: str,
    *,
    source: str = "Bloomberg EQY_SH_OUT",
) -> list[str]:
    """Override the current/net share basis with the vendor count.

    The vendor overview carries *current shares outstanding*. It is the right
    count for market capitalisation and the period-end/current basis; it is not
    a diluted weighted average, so the filing's forecast-EPS basis and the
    full-conversion sensitivity are left alone. If Bloomberg has no count, the
    corpus figure stays in place.
    """
    if shares_m is None or shares_m <= 0:
        return []
    bases = list(getattr(spec, "share_bases", []) or [])
    current_names = {"period_end_net", "current_net"}
    changed: list[str] = []
    previous: list[tuple[str, float]] = []
    for base in bases:
        if str(getattr(base, "name", "")) not in current_names:
            continue
        try:
            old = float(getattr(base, "shares_m", 0.0) or 0.0)
        except (TypeError, ValueError):
            old = 0.0
        previous.append((str(base.name), old))
        base.shares_m = float(shares_m)
        cite = list(getattr(base, "cite", []) or [])
        if source not in cite:
            cite.append(source)
        base.cite = cite
        note = str(getattr(base, "note", "") or "")
        tag = f"current shares from {source} as of {as_of}"
        if tag not in note:
            base.note = (note + "; " if note else "") + tag
        changed.append(f"{base.name} shares")

    structure = getattr(spec, "capital_structure", None)
    issued_adjusted = False
    issued_unreconciled = False
    events_cleared = False
    old_issued = None
    treasury = None
    if structure is not None:
        old = getattr(structure, "current_net_shares", None)
        if old is not None:
            previous.append(("capital_structure.current_net_shares", float(old)))
        treasury = getattr(structure, "treasury_shares", None)
        old_issued = getattr(structure, "issued_shares", None)
        # A current shares-outstanding count is net of treasury. The ledger's
        # invariant is issued - treasury = current net, so moving current net
        # alone would leave the model failing its own tie-out. When treasury is
        # stated, move issued by the same amount; when it is not, leave issued
        # alone and say the tie-out could not be reconciled.
        if treasury is not None:
            new_issued = float(shares_m) + float(treasury)
            if old_issued is None:
                structure.issued_shares = new_issued
                issued_adjusted = True
            elif abs(float(old_issued) - new_issued) > 1e-9:
                previous.append(("capital_structure.issued_shares", float(old_issued)))
                structure.issued_shares = new_issued
                issued_adjusted = True
            if issued_adjusted:
                changed.append("capital_structure.issued_shares")
        elif old_issued is not None:
            issued_unreconciled = True
        # The vendor count is current: any post-period issuance or buyback is
        # already reflected in it. Keeping the event rows and also replacing the
        # base with the vendor count would add them twice.
        events_cleared = bool(
            getattr(structure, "post_period_issuances", None)
            or getattr(structure, "buybacks", None)
        )
        if events_cleared:
            structure.post_period_issuances = []
            structure.buybacks = []
            changed.append("capital_structure.events")
        structure.current_net_shares = float(shares_m)
        refs = list(getattr(structure, "source_refs", []) or [])
        ref = f"{source} as of {as_of}"
        if ref not in refs:
            refs.append(ref)
        structure.source_refs = refs
        if "capital_structure" not in changed:
            changed.append("capital_structure.current_net_shares")

    if not changed:
        return []
    material = events_cleared or not previous or any(
        abs(old - shares_m) > max(0.05, shares_m * 0.0005) for _, old in previous
    )
    if material:
        old_text = ", ".join(f"{name} {old:,.2f}m" for name, old in previous)
        ledger = ""
        if issued_adjusted:
            old_issue_text = (
                f"from {float(old_issued):,.2f}m to " if old_issued is not None else "to "
            )
            ledger = (
                f" The capital-structure issued count was adjusted {old_issue_text}"
                f"{float(structure.issued_shares):,.2f}m (treasury "
                f"{float(treasury):,.2f}m) so the ledger ties."
            )
        elif issued_unreconciled:
            ledger = (
                " Treasury shares are not stated, so the issued/current tie-out "
                "could not be reconciled; the vendor current count drives the "
                "market-cap basis."
            )
        if events_cleared:
            ledger += (
                " The vendor current count already includes post-period issuance/"
                "buyback events; those event rows were cleared to avoid double "
                "counting."
            )
        spec.warnings.append(
            f"Current/net shares set to {shares_m:,.2f}m from {source} as of "
            f"{as_of} (prior: {old_text or 'not stated'}); the forecast EPS "
            "weighted-average and full-conversion bases are unchanged."
            + ledger
        )
    return changed


def attach_reported_eps(spec, years: dict[str, ReportedYear], as_of: str) -> list[str]:
    """Attach a reported diluted EPS to actual periods that do not state one.

    This fills only the per-share disclosure; it never changes revenue, profit
    or a forecast. A vendor statement is fallback evidence: a filing/vendor EPS
    already on the spec is left alone.
    """
    if not years or not as_of:
        return []
    changed: list[str] = []
    for period in spec.periods:
        if period.kind != "annual" or period.basis != "actual":
            continue
        reported = years.get(period.end)
        if reported is None or reported.eps is None or not is_public(period.end, as_of):
            continue
        financials = spec.actuals.get(period.label)
        if financials is None or financials.eps is not None:
            continue
        financials.eps = float(reported.eps)
        spec.warnings.append(
            f"{period.label} reported diluted EPS {float(reported.eps):,.2f} attached "
            "from the annual statement; the model's computed EPS remains the forecast basis."
        )
        changed.append(f"{period.label} reported EPS")
    return changed


def merge_reported_actuals(spec, years: dict[str, ReportedYear], as_of: str) -> list[str]:
    """Fill the model's actual years with reported figures; return what changed.

    Only periods the spec already treats as actual, and only those public by the
    run date. A value that disagrees with the model's own by more than 25% is
    treated as a unit or currency mismatch and left alone.
    """
    if not years or not as_of:
        return []
    from .schemas import Financials

    changed: list[str] = []
    for period in spec.periods:
        if period.kind != "annual" or period.basis != "actual":
            continue
        reported = years.get(period.end)
        if reported is None or not is_public(period.end, as_of):
            continue
        financials = spec.actuals.get(period.label)
        if financials is None:
            financials = Financials()
            spec.actuals[period.label] = financials
        for metric in ("revenue", "operating_profit", "net_profit"):
            value = reported.get(metric)
            if value is None:
                continue
            current = financials.get(metric)
            if current is not None and abs(current - value) / abs(current) <= 0.01:
                continue
            if current is not None and abs(value - current) / abs(current) > _MAX_CORRECTION:
                spec.warnings.append(
                    f"{period.label} {metric.replace('_', ' ')}: the vendor reports {value:,.1f} "
                    f"against the model's {current:,.1f}; that is more than a correction, so it was "
                    "not applied. Check the statement's currency and scale."
                )
                continue
            setattr(financials, metric, float(value))
            before = f"{current:,.1f}" if current is not None else "nothing"
            spec.warnings.append(
                f"{period.label} {metric.replace('_', ' ')} taken from the reported annual "
                f"statement ({before} -> {value:,.1f}); the corpus does not state this figure."
            )
            changed.append(f"{period.label} {metric}")
        reported_eps = reported.get("eps")
        if reported_eps is not None and financials.eps is None:
            financials.eps = float(reported_eps)
            spec.warnings.append(
                f"{period.label} reported diluted EPS {float(reported_eps):,.2f} taken "
                "from the annual statement; the model's computed EPS is kept for the "
                "forecast and per-share outputs."
            )
            changed.append(f"{period.label} reported EPS")
    return changed
