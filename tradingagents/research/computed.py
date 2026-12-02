"""One canonical value per computed metric.

The report is prose, but a ratio is not an opinion. This module computes the
figures that are easy to restate inconsistently — EBITDA, EBITDA margin, the
EV/EBITDA per-share value, the equity-value share basis and the quarterly
tie-out — once, from the validated model, and renders them for the package and
the decision prompts.

A prose figure that disagrees with the registry is a finding. The check is
deliberately narrow: it reads explicit metric names (``EBITDA margin``,
``EV/EBITDA ... per share``) and the valuation rationale, never every number in
a paragraph. Company, ticker, currency and page numbers never appear here; the
values come from the spec.

The same module can repair the one prose field that currently carries a
free-form ratio: the EV/EBITDA multiple rationale. A wrong ``45% EBITDA
margin`` is replaced with the computed value before publication, and the
original mismatch is recorded as ``REPAIRED``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CONTRADICTED = "CONTRADICTED"
UNSUPPORTED = "UNSUPPORTED"
UNVERIFIED = "UNVERIFIED"
REPAIRED = "REPAIRED"

_MARGIN_RE = re.compile(
    r"(?P<pct>\d+(?:\.\d+)?)\s*%\s*EBITDA\s+margin", re.IGNORECASE
)
_EV_PER_SHARE_RE = re.compile(
    r"EV/EBITDA[^\n]{0,240}?"
    r"(?P<value>\d[\d,]*(?:\.\d+)?)\s*(?:/share|per\s+share)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ComputedFact:
    key: str
    label: str
    value: float | None
    display: str
    basis: str
    formula: str
    controlling: bool = False

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "label": self.label,
            "value": self.value,
            "display": self.display,
            "basis": self.basis,
            "formula": self.formula,
            "controlling": self.controlling,
        }


def _number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _fmt(value: float | None, digits: int = 1) -> str:
    return "n/a" if value is None else f"{value:,.{digits}f}"


def ebitda_margin_value(model, valuation) -> float | None:
    """EBITDA / revenue for the valuation period, as a percentage."""
    ebitda = _number(getattr(valuation, "ebitda", None))
    if ebitda is None:
        return None
    period = str(getattr(valuation, "period", "") or "")
    try:
        row = model.row(period)
    except Exception:  # noqa: BLE001 - a missing row means no computed ratio
        return None
    revenue = _number(getattr(row, "revenue", None))
    if not revenue:
        return None
    return ebitda / revenue * 100.0


def _share_basis(spec) -> tuple[str, float | None]:
    valuation = getattr(spec, "valuation", None)
    basis = str(getattr(valuation, "equity_value_share_basis", "") or "")
    if not basis:
        return "", None
    try:
        shares = _number(spec.share_base(basis).shares_m)
    except Exception:  # noqa: BLE001 - an absent basis is a gap, not a crash
        shares = None
    return basis, shares


def build(model, valuation) -> tuple[list[ComputedFact], list[dict]]:
    """The canonical facts and any mismatch found in the model's prose."""
    spec = model.spec
    facts: list[ComputedFact] = []
    findings: list[dict] = []

    ebitda = _number(getattr(valuation, "ebitda", None))
    margin = ebitda_margin_value(model, valuation)
    if ebitda is not None:
        facts.append(ComputedFact(
            key="ebitda",
            label="EBITDA",
            value=ebitda,
            display=f"{_fmt(ebitda)} {spec.unit}",
            basis=f"{valuation.period} operating profit + depreciation",
            formula="operating_profit + depreciation",
            controlling=True,
        ))
    if margin is not None:
        facts.append(ComputedFact(
            key="ebitda_margin",
            label="EBITDA margin",
            value=margin,
            display=f"{margin:.1f}%",
            basis=f"{valuation.period} EBITDA / revenue",
            formula="ebitda / revenue * 100",
            controlling=True,
        ))
        rationale = str(
            getattr(spec.valuation, "ev_ebitda_multiple_rationale", "") or ""
        )
        claimed = [
            float(match.group("pct"))
            for match in _MARGIN_RE.finditer(rationale)
        ]
        for value in claimed:
            if abs(value - margin) > 0.5:
                findings.append(_finding(
                    metric="ebitda_margin",
                    claimed=value,
                    expected=margin,
                    location="ev_ebitda_multiple_rationale",
                    controlling=True,
                    status=REPAIRED,
                    reason=(
                        "the EV/EBITDA rationale states an EBITDA margin that "
                        "does not match the model; the published rationale is "
                        "repaired with the computed value"
                    ),
                ))

    ev_per_share = _number(getattr(valuation, "ev_per_share", None))
    if ev_per_share is not None:
        basis, shares = _share_basis(spec)
        facts.append(ComputedFact(
            key="ev_per_share",
            label="EV/EBITDA per share",
            value=ev_per_share,
            display=f"{_fmt(ev_per_share, 0)} {spec.currency}",
            basis=(
                f"equity value / {basis} {_fmt(shares, 2)}m shares"
                if basis and shares is not None
                else "equity value / declared share basis"
            ),
            formula="(multiple * EBITDA - net debt) / equity_value_share_basis",
            controlling=False,
        ))

    quarterly_facts, quarterly_findings = quarterly_tie_out(spec)
    facts.extend(quarterly_facts)
    findings.extend(quarterly_findings)
    return facts, findings


def quarterly_tie_out(spec) -> tuple[list[ComputedFact], list[dict]]:
    """Disclose whether the quarterly allocation ties to the annual row.

    The current fiscal year can carry a *guidance allocation* (quarters sum to
    guidance) while the annual forecast is the model's own build. That is a
    legitimate difference only when it is named; an unexplained difference is a
    finding. The comparison is per metric and uses the model's own units.
    """
    fy = str(getattr(spec, "quarterly_fy", "") or "")
    if not fy:
        return [], []
    quarters = {
        label: row for label, row in (getattr(spec, "quarterly", {}) or {}).items()
        if str(label).endswith(fy)
    }
    if not quarters:
        return [], []
    annual = (getattr(spec, "forecast", {}) or {}).get(fy)
    guidance = (getattr(spec, "guidance", {}) or {}).get(fy)
    if annual is None and guidance is None:
        return [], []

    facts: list[ComputedFact] = []
    findings: list[dict] = []
    for metric in ("revenue", "operating_profit", "net_profit"):
        values = [
            _number(row.get(metric))
            for row in quarters.values()
            if hasattr(row, "get")
        ]
        values = [value for value in values if value is not None]
        if not values:
            continue
        total = sum(values)
        annual_value = _number(annual.get(metric)) if annual is not None else None
        guidance_value = _number(guidance.get(metric)) if guidance is not None else None
        if annual_value is None:
            continue
        difference = total - annual_value
        tolerance = max(0.05, abs(annual_value) * 0.001)
        guidance_match = (
            guidance_value is not None
            and abs(total - guidance_value) <= max(0.05, abs(guidance_value) * 0.001)
        )
        basis = (
            f"quarterly allocation, sums to guidance {_fmt(guidance_value)}"
            if guidance_match
            else "quarterly allocation vs model annual"
        )
        facts.append(ComputedFact(
            key=f"quarterly_{metric}",
            label=f"Quarterly {metric.replace('_', ' ')}",
            value=total,
            display=(
                f"sum {_fmt(total)} vs model {_fmt(annual_value)} "
                f"(difference {difference:+,.1f}; {basis})"
            ),
            basis=basis,
            formula="sum of the current fiscal year's quarters",
            controlling=False,
        ))
        if abs(difference) > tolerance and not guidance_match:
            findings.append(_finding(
                metric=f"quarterly_{metric}",
                claimed=total,
                expected=annual_value,
                location="quarterly table",
                controlling=False,
                status=CONTRADICTED,
                reason=(
                    "the quarterly rows do not sum to the annual model row and "
                    "do not name a guidance basis"
                ),
            ))
    return facts, findings


def sanitize_ebitda_margin(text: str, margin: float | None) -> str:
    """Replace a stated ``N% EBITDA margin`` with the computed value."""
    if margin is None or not text:
        return str(text or "")
    return _MARGIN_RE.sub(f"{margin:.1f}% EBITDA margin", str(text))


def text_findings(text: str, facts: list[ComputedFact], location: str = "") -> list[dict]:
    """Mismatches in explicit metric claims in prose.

    Only metric names registered above are read. This is not a provenance scan
    of every number in a paragraph.
    """
    findings: list[dict] = []
    body = str(text or "")
    by_key = {fact.key: fact for fact in facts}
    margin = by_key.get("ebitda_margin")
    if margin is not None and margin.value is not None:
        for match in _MARGIN_RE.finditer(body):
            claimed = float(match.group("pct"))
            if abs(claimed - margin.value) > 0.5:
                findings.append(_finding(
                    metric="ebitda_margin",
                    claimed=claimed,
                    expected=margin.value,
                    location=location,
                    controlling=True,
                    status=CONTRADICTED,
                    reason=(
                        "a prose EBITDA margin does not match the computed model value"
                    ),
                ))
    ev = by_key.get("ev_per_share")
    if ev is not None and ev.value is not None:
        for match in _EV_PER_SHARE_RE.finditer(body):
            try:
                claimed = float(match.group("value").replace(",", ""))
            except ValueError:
                continue
            if abs(claimed - ev.value) > max(0.5, abs(ev.value) * 0.0005):
                findings.append(_finding(
                    metric="ev_per_share",
                    claimed=claimed,
                    expected=ev.value,
                    location=location,
                    controlling=False,
                    status=CONTRADICTED,
                    reason=(
                        "a prose EV/EBITDA per-share value does not match the "
                        "declared share basis"
                    ),
                ))
    return findings


def render_facts(facts: list[ComputedFact]) -> str:
    """A compact table the package and prompts can quote."""
    if not facts:
        return ""
    rows = ["| Metric | Value | Basis |", "|---|---|---|"]
    for fact in facts:
        rows.append(f"| {fact.label} | {fact.display} | {fact.basis} |")
    return (
        "Computed facts (computed in code; quote these, do not recompute):\n"
        + "\n".join(rows)
    )


def _finding(
    *,
    metric: str,
    claimed: float,
    expected: float,
    location: str,
    controlling: bool,
    status: str,
    reason: str,
) -> dict:
    return {
        "check_id": "COMPUTED_FACT",
        "component": "computed",
        "metric": metric,
        "claimed": claimed,
        "expected": expected,
        "location": location,
        "controlling": bool(controlling),
        "status": status,
        "repaired": status == REPAIRED,
        "reason": reason,
        "item_ids": [metric],
    }


__all__ = [
    "ComputedFact",
    "build",
    "ebitda_margin_value",
    "quarterly_tie_out",
    "render_facts",
    "sanitize_ebitda_margin",
    "text_findings",
]
