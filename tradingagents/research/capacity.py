"""Capacity observations with an explicit basis.

A capacity figure is only comparable to another capacity figure when both say
what they measure: an annual average, a year-end count, or a latest-quarter
run-rate. An average is derived by rule from the rows, never by averaging two
year-end points and calling it an average without saying so.
"""

from __future__ import annotations

import re

from .kernel import ModelResult
from .schemas import CapacityRow, ModelError, ModelSpec

AVERAGE = "AVERAGE"
YEAR_END = "YEAR_END"
LATEST_QUARTER_RUN_RATE = "LATEST_QUARTER_RUN_RATE"
BASES = (AVERAGE, YEAR_END, LATEST_QUARTER_RUN_RATE)

BASIS_LABELS = {
    AVERAGE: "annual average",
    YEAR_END: "year-end",
    LATEST_QUARTER_RUN_RATE: "latest-quarter run-rate",
}

# A bridge line that names capacity is a capacity driver even when the row is
# missing; the schedule is then a visible research gap, not a silent default.
_CAPACITY_DRIVER = ("capacity", "utilisation", "utilization", "volume")


def _rows_by_period(spec: ModelSpec) -> dict[str, list[CapacityRow]]:
    grouped: dict[str, list[CapacityRow]] = {}
    for row in spec.capacity_schedule:
        grouped.setdefault(row.period, []).append(row)
    return grouped


def annual_average(spec: ModelSpec, period: str) -> float | None:
    """The period's capacity average, derived from the declared basis.

    An ``AVERAGE`` row is already the annual average. A ``YEAR_END`` row is
    averaged with the prior period's year-end count. A run-rate is not an
    annual average and is never silently substituted for one.
    """
    rows = _rows_by_period(spec).get(period, [])
    averages = [row.value for row in rows if row.basis == AVERAGE and row.value is not None]
    if averages:
        return averages[0]
    year_ends = [row.value for row in rows if row.basis == YEAR_END and row.value is not None]
    if not year_ends:
        return None
    labels = [p.label for p in spec.periods]
    try:
        index = labels.index(period)
    except ValueError:
        return None
    if index == 0:
        return None
    previous = labels[index - 1]
    previous_year_ends = [
        row.value
        for row in _rows_by_period(spec).get(previous, [])
        if row.basis == YEAR_END and row.value is not None
    ]
    if not previous_year_ends:
        return None
    return (previous_year_ends[0] + year_ends[0]) / 2


def validate(spec: ModelSpec) -> list[str]:
    """Warnings for a capacity schedule that cannot support its averages."""
    warnings: list[str] = []
    labels = {period.label for period in spec.periods}
    seen: set[tuple[str, str]] = set()
    for row in spec.capacity_schedule:
        if row.period and row.period not in labels:
            warnings.append(
                f"capacity row {row.period!r} does not match a declared period"
            )
        if row.value is not None and row.value < 0:
            warnings.append(
                f"capacity row {row.period or 'unknown'} has a negative value"
            )
        if not row.basis:
            warnings.append(
                f"capacity row {row.period or 'unknown'} has no basis; state "
                "AVERAGE, YEAR_END or LATEST_QUARTER_RUN_RATE"
            )
        elif row.basis not in BASES:
            warnings.append(
                f"capacity row {row.period or 'unknown'} has unknown basis "
                f"{row.basis!r}"
            )
        key = (row.period, row.basis)
        if key in seen and row.basis == AVERAGE:
            warnings.append(
                f"capacity has more than one AVERAGE row for {row.period or 'unknown'}"
            )
        seen.add(key)
    if spec.capacity_schedule:
        for period in spec.periods:
            if period.basis != "forecast":
                continue
            has_average = any(
                row.basis == AVERAGE and row.value is not None
                for row in _rows_by_period(spec).get(period.label, [])
            )
            if has_average:
                continue
            if annual_average(spec, period.label) is None and any(
                row.period == period.label for row in spec.capacity_schedule
            ):
                warnings.append(
                    f"capacity average for {period.label} cannot be derived from "
                    "the declared basis; add an AVERAGE row or the prior year-end"
                )
    else:
        uses_capacity = any(
            str(getattr(line, "capacity_source", "") or "").strip()
            or any(
                token in str(getattr(line, "basis", "") or "").lower()
                for token in _CAPACITY_DRIVER
            )
            for bridge in spec.bridges
            for line in bridge.lines
        )
        if uses_capacity:
            warnings.append(
                "capacity is a bridge driver but capacity_schedule is missing: "
                "the average basis is not established"
            )
    return warnings


def render_rows(spec: ModelSpec) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in spec.capacity_schedule:
        rows.append(
            [
                row.period,
                f"{row.value:,.2f}" if row.value is not None else "n/a",
                row.unit or spec.unit,
                BASIS_LABELS.get(row.basis, row.basis or "not stated"),
                ", ".join(row.source_refs) or row.note,
            ]
        )
    return rows


def render_table(spec: ModelSpec) -> str:
    rows = render_rows(spec)
    if not rows:
        return ""
    lines = ["| Period | Capacity | Unit | Basis | Source |", "|---|---|---|---|---|"]
    lines.extend("| " + " | ".join(cells) + " |" for cells in rows)
    return "\n".join(lines)


def render_derived(model: ModelResult) -> str:
    """The derived annual average, one row per forecast year."""
    lines: list[str] = []
    for period in model.spec.periods:
        if period.basis != "forecast":
            continue
        value = annual_average(model.spec, period.label)
        if value is None:
            continue
        unit = model.spec.unit
        lines.append(
            f"- {period.label} capacity average (derived): {value:,.2f} {unit}"
        )
    return "\n".join(lines)


_YEAR_RANGE = re.compile(
    r"\b(20\d{2})\s*(?:-|–|—|\bto\b|\bthrough\b)\s*(20\d{2})\b", re.IGNORECASE
)
_PERCENT = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d+)?)\s*%")
_GROWTH_WORD = re.compile(
    r"\b(?:growth|increase|expand|expansion|grow)\b", re.IGNORECASE
)
_CAPACITY_WORD = re.compile(r"\bcapacity\b", re.IGNORECASE)
_FY_RE = re.compile(r"\bFY\s*(\d{2,4})\b", re.IGNORECASE)
_FY_SLASH_RE = re.compile(r"\bFY\s*\d{1,2}\s*/\s*(\d{2,4})\b", re.IGNORECASE)
_DATE_RE = re.compile(r"^\s*(20\d{2})-(\d{2})-(\d{2})\s*$")


def period_year(period: str) -> int | None:
    """The calendar year a fiscal label ends in."""
    text = str(period or "").strip()
    match = _DATE_RE.match(text)
    if match:
        return int(match.group(1))
    match = _FY_SLASH_RE.search(text)
    if match:
        raw = match.group(1)
        return int(raw) + 2000 if len(raw) == 2 else int(raw)
    match = _FY_RE.search(text)
    if match:
        raw = match.group(1)
        return int(raw) + 2000 if len(raw) == 2 else int(raw)
    match = re.search(r"\b(20\d{2})\b", text)
    return int(match.group(1)) if match else None


def _sequence_rates(sentence: str) -> list[float]:
    rates = [float(match.group(1)) for match in _PERCENT.finditer(sentence)]
    if len(rates) >= 3:
        return rates
    # A compact "30/17/9/34%" sequence carries the percent sign only once.
    if rates and re.search(r"\d\s*/\s*\d", sentence):
        numbers = [
            float(value)
            for value in re.findall(r"(?<![\d.])(\d{1,3}(?:\.\d+)?)(?![\d.])", sentence)
        ]
        return [value for value in numbers if not 2000 <= value <= 2100]
    return rates


def growth_map(
    store, as_of: str = "", conflicts: list[str] | None = None
) -> dict[int, float]:
    """Capacity growth by forecast year, from the source's own growth sequence.

    A sentence such as "capacity growth is 30%, 17%, 9%, 34% for 2027-2030"
    states a mapping the builder must not shift by one year. The map is
    deterministic; it is not an estimate. A second source that gives a
    different rate for the same year is recorded in ``conflicts`` and does not
    silently overwrite the first.
    """
    result: dict[int, float] = {}
    if store is None:
        return result
    try:
        records = store.list_documents(as_of or None)
    except Exception:  # noqa: BLE001 - a metadata probe is advisory
        return result
    for record in records:
        try:
            text = str(store.text_of(record.document_id).text or "")
        except Exception:  # noqa: BLE001 - one unreadable document must not stop the map
            continue
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
            if not (
                _CAPACITY_WORD.search(sentence)
                and _GROWTH_WORD.search(sentence)
            ):
                continue
            years = _YEAR_RANGE.search(sentence)
            if years is None:
                continue
            start, end = int(years.group(1)), int(years.group(2))
            if end < start or end - start > 10:
                continue
            rates = _sequence_rates(sentence)
            if len(rates) != end - start + 1:
                continue
            for offset, rate in enumerate(rates):
                year = start + offset
                existing = result.get(year)
                if existing is not None and abs(existing - rate) > 0.1:
                    if conflicts is not None:
                        conflicts.append(
                            f"capacity growth for {year} conflicts across sources: "
                            f"{existing:g}% vs {rate:g}%; the first value is used"
                        )
                    continue
                result[year] = rate
    return result


def line_growth_rate(line, base_value: float | None = None) -> float | None:
    """The capacity growth rate a bridge line states or implies, in percent.

    The test is deliberately narrow. A price/mix line can say "70-80%" and
    mention "post-capacity base" in its formula without being a capacity-growth
    line; a substrate ramp can mention capacity without being a growth rate.
    Only a capacity/volume driver whose label names capacity growth (or
    "capacity +N%") is checked.
    """
    basis = str(getattr(line, "basis", "") or "").strip().lower()
    if basis not in {"capacity", "volume", "utilisation", "utilization"}:
        return None
    driver_text = " ".join(
        str(value or "")
        for value in (
            getattr(line, "label", ""),
            getattr(line, "driver", ""),
            getattr(line, "shocked_input", ""),
        )
    )
    if not _CAPACITY_WORD.search(driver_text):
        return None
    growth = _GROWTH_WORD.search(driver_text)
    if not growth and re.search(r"utili[sz]ation|utili[sz]ing", driver_text, re.IGNORECASE):
        return None
    text = " ".join(
        str(value or "")
        for value in (
            getattr(line, "label", ""),
            getattr(line, "formula", ""),
            getattr(line, "driver", ""),
            getattr(line, "basis", ""),
        )
    )
    match = _PERCENT.search(text)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None
    if not growth:
        return None
    value = getattr(line, "value", None)
    try:
        if value is not None and base_value:
            return abs(float(value) / float(base_value)) * 100.0
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    return None


def validate_growth(spec: ModelSpec, year_map: dict[int, float]) -> None:
    """Reject a capacity bridge that applies a neighbouring year's growth rate."""
    if not year_map:
        return
    for bridge in spec.bridges:
        if str(getattr(bridge, "metric", "") or "").lower() != "revenue":
            continue
        target_year = period_year(str(getattr(bridge, "target_period", "") or ""))
        if target_year is None or target_year not in year_map:
            continue
        expected = year_map[target_year]
        base_value = getattr(bridge, "base_value", None)
        for line in bridge.lines:
            rate = line_growth_rate(line, base_value)
            if rate is None:
                continue
            value = getattr(line, "value", None)
            implied = None
            try:
                if value is not None and base_value:
                    implied = abs(float(value) / float(base_value)) * 100.0
            except (TypeError, ValueError, ZeroDivisionError):
                implied = None
            bad = abs(rate - expected) > 0.1
            implied_bad = implied is not None and abs(implied - expected) > 0.5
            if not bad and not implied_bad:
                continue
            shown = implied if (implied_bad and not bad) else rate
            other = [
                year for year, value in sorted(year_map.items())
                if abs(value - shown) <= 0.5 and year != target_year
            ]
            hint = f" That is the {other[0]} rate." if other else ""
            raise ModelError(
                "CAPACITY_YEAR_MISMATCH: "
                f"{getattr(line, 'label', 'a capacity line')!r} uses {shown:g}% for "
                f"{bridge.target_period}, but the cited source gives {expected:g}% "
                f"for {target_year}.{hint} Use the target period's rate; do not "
                "move a neighbouring year's growth into this period."
            )
