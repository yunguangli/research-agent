"""Claim-to-source checks for tables and explicit numeric citations.

The model is allowed to make assumptions, but a row that names a source must
agree with that source about the number *and* the period. This module checks
the two places where a silent label shift is most dangerous: the capacity
schedule (a year shift changes the volume bridge) and the EV/EBITDA multiple
rationale (a citation beside "no document states ..." is unsupported).

The checks are deliberately narrow and generic:

* a cited document must exist and be visible for the run date;
* the cited passage must contain the row's value;
* if the row carries a period, the source must name that period;
* a numeric citation attached to a passage that says the number is not
  disclosed is unsupported.

No company, ticker, page number or year is hardcoded. The source text comes
from the same ``CorpusStore`` the builder read, and the period labels come from
the spec.
"""

from __future__ import annotations

import re

CONTRADICTED = "CONTRADICTED"
UNSUPPORTED = "UNSUPPORTED"
UNVERIFIED = "UNVERIFIED"
VERIFIED = "VERIFIED"

_PAGE_RE = re.compile(r"\bpage\s+(\d+)\b", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(20\d{2})\b")
_DATE_RE = re.compile(r"^\s*(20\d{2})-(\d{2})-(\d{2})\s*$")
_FY_RE = re.compile(r"\bFY\s*(\d{2,4})\b", re.IGNORECASE)
_FY_SLASH_RE = re.compile(r"\bFY\s*\d{1,2}\s*/\s*(\d{2,4})\b", re.IGNORECASE)
_NO_SOURCE_RE = re.compile(
    r"\b(?:no|not\s+any|no\s+single)\s+(?:document|source|filing|disclosure)\b"
    r"[^.]{0,80}\b(?:states|reports|discloses|provides|gives)\b",
    re.IGNORECASE,
)


def _finding(
    *,
    check_id: str,
    component: str,
    status: str,
    reason: str,
    controlling: bool,
    item_ids: list[str] | None = None,
    affected_fields: list[str] | None = None,
) -> dict:
    return {
        "check_id": check_id,
        "component": component,
        "controlling": bool(controlling),
        "status": status,
        "reason": str(reason or ""),
        "item_ids": [str(item) for item in (item_ids or [])],
        "affected_fields": [str(item) for item in (affected_fields or [])],
    }


def _record_for_ref(store, ref: str):
    """The corpus record whose document id is named in ``ref``."""
    text = str(ref or "")
    records = list(getattr(store, "records", []) or [])
    matches = [
        record for record in records
        if str(getattr(record, "document_id", "") or "")
        and str(record.document_id) in text
    ]
    if not matches:
        return None
    return max(matches, key=lambda record: len(str(record.document_id)))


def _page_text(store, record, ref: str) -> str:
    """The cited page's text, or the whole document when no page is named."""
    extracted = store.text_of(str(record.document_id))
    text = str(getattr(extracted, "text", "") or "")
    match = _PAGE_RE.search(str(ref or ""))
    if match is None:
        return text
    number = int(match.group(1))
    page = re.search(
        rf"---\s*page\s+{number}\s*---\s*(.*?)(?=\n\s*---\s*page\s+\d+\s*---|\Z)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    return page.group(1) if page else ""


def _value_variants(value: float) -> list[str]:
    number = float(value)
    variants = {
        f"{number:,.2f}",
        f"{number:,.1f}",
        f"{number:g}",
        f"{number:.2f}",
        f"{number:.1f}",
    }
    return [item for item in variants if item]


def _value_present(text: str, value: float) -> bool:
    body = str(text or "")
    for variant in _value_variants(value):
        if re.search(rf"(?<![\d.]){re.escape(variant)}(?![\d.])", body):
            return True
    return False


def _period_year(period: str) -> int | None:
    text = str(period or "").strip()
    match = _DATE_RE.match(text)
    if match:
        return int(match.group(1))
    match = _FY_SLASH_RE.search(text)
    if match:
        raw = match.group(1)
        year = int(raw)
        return year + 2000 if len(raw) == 2 else year
    match = _FY_RE.search(text)
    if match:
        raw = match.group(1)
        year = int(raw)
        if len(raw) == 2:
            year += 2000
        return year
    return None


def _source_years(text: str) -> set[int]:
    body = str(text or "")
    years = {int(match.group(1)) for match in _YEAR_RE.finditer(body)}
    for match in _FY_SLASH_RE.finditer(body):
        raw = match.group(1)
        years.add(int(raw) + 2000 if len(raw) == 2 else int(raw))
    for match in _FY_RE.finditer(body):
        raw = match.group(1)
        years.add(int(raw) + 2000 if len(raw) == 2 else int(raw))
    return years


def _value_is_near_year(text: str, value: float, year: int, window: int = 320) -> bool:
    """Whether the value and its period label are in the same table window."""
    body = str(text or "")
    for variant in _value_variants(value):
        for match in re.finditer(rf"(?<![\d.]){re.escape(variant)}(?![\d.])", body):
            start = max(0, match.start() - window)
            end = min(len(body), match.end() + window)
            if str(year) in body[start:end]:
                return True
    return False


def check_capacity_schedule(spec, store, as_of: str = "") -> list[dict]:
    """Find capacity rows whose cited source does not support their period."""
    findings: list[dict] = []
    visible = None
    if store is not None:
        try:
            visible = {
                str(record.document_id)
                for record in store.list_documents(as_of or None)
            }
        except Exception:  # noqa: BLE001 - a visibility probe is advisory
            visible = None

    year_map: dict[str, set[int]] = {}
    for row in getattr(spec, "capacity_schedule", []) or []:
        value = getattr(row, "value", None)
        period = str(getattr(row, "period", "") or "")
        refs = [str(ref) for ref in (getattr(row, "source_refs", []) or []) if str(ref).strip()]
        if value is None:
            continue
        if not refs:
            findings.append(_finding(
                check_id="CAPACITY_SOURCE",
                component="source",
                status=UNVERIFIED,
                reason=(
                    f"capacity row {period or 'unknown'} has no source; its basis "
                    "is an assumption, not a sourced observation"
                ),
                controlling=False,
                item_ids=[period],
                affected_fields=["capacity_schedule"],
            ))
            continue

        statuses: list[tuple[str, str]] = []
        year = _period_year(period)
        for ref in refs:
            if year is not None:
                year_map.setdefault(ref, set()).add(year)
            record = _record_for_ref(store, ref) if store is not None else None
            if record is None:
                statuses.append((UNSUPPORTED, f"cited source is not in the current corpus: {ref}"))
                continue
            if visible is not None and str(record.document_id) not in visible:
                statuses.append((UNSUPPORTED, f"cited source is withheld for this run: {ref}"))
                continue
            try:
                passage = _page_text(store, record, ref)
            except Exception as exc:  # noqa: BLE001 - a read failure is a source failure
                statuses.append((UNSUPPORTED, f"cited source could not be read: {ref} ({exc})"))
                continue
            if not str(passage).strip():
                statuses.append((UNSUPPORTED, f"cited page has no extractable text: {ref}"))
                continue
            if not _value_present(passage, float(value)):
                statuses.append((
                    UNSUPPORTED,
                    f"the cited passage does not contain {float(value):g}: {ref}",
                ))
                continue
            if year is None:
                statuses.append((
                    UNVERIFIED,
                    f"capacity row {period or 'unknown'} has no parseable period; "
                    f"the source value was found but its label could not be tied to a year: {ref}",
                ))
                continue
            years = _source_years(passage)
            if year not in years:
                named = ", ".join(str(item) for item in sorted(years)) or "no year"
                statuses.append((
                    CONTRADICTED,
                    f"capacity row {period} cites a source that names {named}, not {year}: {ref}",
                ))
            elif _value_is_near_year(passage, float(value), year):
                statuses.append((VERIFIED, f"{ref} names {year} beside {float(value):g}"))
            else:
                statuses.append((
                    UNVERIFIED,
                    f"the source names {year} somewhere on the page, but not beside "
                    f"{float(value):g}; the table association is not established: {ref}",
                ))

        if any(status == VERIFIED for status, _ in statuses):
            status, reason = VERIFIED, next(
                reason for status, reason in statuses if status == VERIFIED
            )
        elif any(status == CONTRADICTED for status, _ in statuses):
            status, reason = CONTRADICTED, next(
                reason for status, reason in statuses if status == CONTRADICTED
            )
        elif any(status == UNSUPPORTED for status, _ in statuses):
            status, reason = UNSUPPORTED, next(
                reason for status, reason in statuses if status == UNSUPPORTED
            )
        else:
            status, reason = UNVERIFIED, statuses[0][1] if statuses else "no source check"

        findings.append(_finding(
            check_id="CAPACITY_SOURCE",
            component="source",
            status=status,
            reason=reason,
            controlling=status in {CONTRADICTED, UNSUPPORTED},
            item_ids=[period] + refs,
            affected_fields=["capacity_schedule", "revenue_bridge"],
        ))

    # A schedule can be individually plausible row by row and still be shifted
    # as a whole: the cited page names 2026-2030 while the rows use 2025-2030.
    # Compare the year sets per source, not only each row's value.
    if store is not None:
        for ref, row_years in year_map.items():
            if len(row_years) < 2:
                continue
            record = _record_for_ref(store, ref)
            if record is None:
                continue
            try:
                passage = _page_text(store, record, ref)
            except Exception:  # noqa: BLE001 - already reported per row
                continue
            source_years = _source_years(passage)
            if not source_years:
                continue
            extra = sorted(row_years - source_years)
            missing = sorted(
                year for year in range(min(row_years), max(row_years) + 1)
                if year in source_years and year not in row_years
            )
            # An extra row year is always suspicious. A missing year is only
            # suspicious when it is a single gap in an otherwise contiguous
            # schedule; a broker note can legitimately be cited for two
            # non-adjacent years.
            if not extra and len(missing) != 1:
                continue
            findings.append(_finding(
                check_id="CAPACITY_SOURCE",
                component="source",
                status=CONTRADICTED,
                reason=(
                    "the capacity schedule's year set does not match the cited "
                    f"source: rows include {extra or 'no extra year'} and omit "
                    f"{missing or 'no source year'}; the labels may be shifted: {ref}"
                ),
                controlling=True,
                item_ids=[ref] + [str(year) for year in sorted(row_years)],
                affected_fields=["capacity_schedule", "revenue_bridge"],
            ))
    return findings


def check_capacity_growth(spec, store, as_of: str = "") -> list[dict]:
    """Find a capacity bridge that applies a neighbouring year's growth rate."""
    from . import capacity

    if store is None:
        return []
    try:
        year_map = capacity.growth_map(store, as_of)
    except Exception:  # noqa: BLE001 - the map is advisory evidence, not a gate
        return []
    if not year_map:
        return []
    findings: list[dict] = []
    for bridge in getattr(spec, "bridges", []) or []:
        if str(getattr(bridge, "metric", "") or "").lower() != "revenue":
            continue
        target = str(getattr(bridge, "target_period", "") or "")
        year = capacity.period_year(target)
        if year is None or year not in year_map:
            continue
        expected = year_map[year]
        base_value = getattr(bridge, "base_value", None)
        for line in getattr(bridge, "lines", []) or []:
            rate = capacity.line_growth_rate(line, base_value)
            if rate is None or abs(rate - expected) <= 0.1:
                continue
            other = [
                candidate for candidate, value in sorted(year_map.items())
                if abs(value - rate) <= 0.5 and candidate != year
            ]
            hint = f"; that is the {other[0]} rate" if other else ""
            findings.append(_finding(
                check_id="CAPACITY_SOURCE",
                component="source",
                status=CONTRADICTED,
                reason=(
                    f"{getattr(line, 'label', 'a capacity line')!r} uses {rate:g}% "
                    f"for {target}, but the cited source gives {expected:g}% for "
                    f"{year}{hint}. The capacity growth is mapped to the wrong year."
                ),
                controlling=True,
                item_ids=[target, str(getattr(line, "label", "") or "")],
                affected_fields=["revenue_bridge", "capacity_growth"],
            ))
    return findings


def check_valuation_note(spec, store=None, as_of: str = "") -> list[dict]:
    """Unsupported numeric citations in the EV/EBITDA multiple rationale.

    The citation is controlling only when EV/EBITDA is the controlling
    valuation method. When P/E controls and EV/EBITDA is a cross-check, a
    wording defect in the rationale is a qualification: it cannot change the
    rating or controlling fair value.
    """
    findings: list[dict] = []
    valuation = getattr(spec, "valuation", None)
    rationale = str(getattr(valuation, "ev_ebitda_multiple_rationale", "") or "")
    refs = [
        str(ref) for ref in (getattr(valuation, "ev_ebitda_multiple_refs", []) or [])
        if str(ref).strip()
    ]
    if not rationale or not refs:
        return findings
    if _NO_SOURCE_RE.search(rationale):
        controlling_method = str(
            getattr(valuation, "controlling_valuation_method", "") or "pe"
        ).strip().lower()
        findings.append(_finding(
            check_id="VALUATION_SOURCE",
            component="source",
            status=CONTRADICTED,
            reason=(
                "the EV/EBITDA rationale cites a source while saying no document "
                "states the multiple; a citation cannot support that claim"
            ),
            controlling=controlling_method == "ev_ebitda",
            item_ids=refs,
            affected_fields=["ev_ebitda_multiple", "valuation"],
        ))
    return findings


def strip_unsupported_refs(rationale: str, refs: list[str]) -> list[str]:
    """Drop refs attached to a rationale that says the number is not disclosed."""
    if _NO_SOURCE_RE.search(str(rationale or "")):
        return []
    return list(refs or [])


def check_spec(spec, store, as_of: str = "") -> list[dict]:
    """All source-claim findings for a validated spec."""
    return (
        check_capacity_schedule(spec, store, as_of)
        + check_capacity_growth(spec, store, as_of)
        + check_valuation_note(spec, store, as_of)
    )


def controlling(findings: list[dict]) -> list[dict]:
    return [
        item for item in findings
        if item.get("controlling")
        and str(item.get("status") or "").upper() in {CONTRADICTED, UNSUPPORTED}
    ]


def qualifications(findings: list[dict]) -> list[dict]:
    return [
        item for item in findings
        if str(item.get("status") or "").upper() == UNVERIFIED
    ]


__all__ = [
    "CONTRADICTED",
    "UNSUPPORTED",
    "UNVERIFIED",
    "VERIFIED",
    "check_capacity_growth",
    "check_capacity_schedule",
    "check_spec",
    "check_valuation_note",
    "controlling",
    "qualifications",
    "strip_unsupported_refs",
]
