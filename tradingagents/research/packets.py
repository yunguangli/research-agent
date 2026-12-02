"""One place that decides which model outputs a run may use.

The gate already withholds the rating when the model is unverified, but the
downstream prompts were still built from the model package, the case table and
the ranked sensitivities. A warning inside a prompt is not a control: this module
removes the figures from the packet, so a debate cannot quote what it was never
given.

The Fundamentals report is withheld too. It was written against the model, so it
can contain model EPS, multiples and a manual fair value; no regex can separate
those from the rest reliably, and the report stays available in the appendix for
auditability.
"""

from __future__ import annotations

import json
import re
from typing import Any

UNAVAILABLE = "not available — deterministic model unverified"

UNVERIFIED_FUNDAMENTALS_NOTICE = (
    "The Fundamentals Analyst report is withheld from this packet because it was "
    "written against a deterministic model that failed verification. Its figures "
    "are not available for the decision; the full report is in the appendix for "
    "audit. Use only reported results, company guidance, verified consensus, "
    "verified technical data and qualitative evidence."
)


def model_verified(state: dict[str, Any]) -> bool:
    """Whether model figures may be used.

    Only an explicit UNVERIFIED blocks: a run with no deterministic model
    (NOT_APPLICABLE) is the classic pipeline, which never had model figures to
    withhold, and an old checkpoint without the key must keep working. A run whose
    model source is ``unavailable`` is blocked even if its older status key has not
    been updated yet.
    """
    if str(state.get("research_model_source") or "") == "unavailable":
        return False
    return str(state.get("model_status") or "").upper() != "UNVERIFIED"


def verified_packet(state: dict[str, Any]) -> dict[str, Any]:
    """The packet a verified run already builds (nothing removed)."""
    return {
        "verified": True,
        "fundamentals": str(state.get("fundamentals_report") or ""),
        "package": str(state.get("research_package") or ""),
        "case_table": str(state.get("case_table") or ""),
        "sensitivity_table": str(state.get("sensitivity_table") or ""),
        "metrics_table": str(state.get("metrics_table") or ""),
        "valuation_notice": "",
    }


def unverified_packet(state: dict[str, Any]) -> dict[str, Any]:
    """Everything sourced from the model is removed, not annotated."""
    return {
        "verified": False,
        "fundamentals": UNVERIFIED_FUNDAMENTALS_NOTICE,
        "package": UNAVAILABLE,
        "case_table": "",
        "sensitivity_table": "",
        "metrics_table": "",
        "valuation_notice": (
            "Valuation conclusion: not established — the deterministic model is "
            "unverified. Manual analyst valuation is non-controlling and cannot "
            "supply a price target, a fair-value range or a model-based rating."
        ),
    }


def filter_decision_inputs(state: dict[str, Any]) -> dict[str, Any]:
    """The packet every downstream stage must use."""
    return verified_packet(state) if model_verified(state) else unverified_packet(state)


def _methods(state: dict[str, Any]) -> dict[str, str]:
    try:
        data = json.loads(str(state.get("valuation_method_statuses") or "{}"))
    except ValueError:
        data = {}
    return data if isinstance(data, dict) else {}


def pe_suppressed(state: dict[str, Any]) -> bool:
    """Whether the P/E output may not be used or reconstructed."""
    return _methods(state).get("pe") != "VERIFIED"


def pe_explicitly_suppressed(state: dict[str, Any]) -> bool:
    """Whether this run recorded a P/E status and it is not VERIFIED.

    A missing matrix is an older checkpoint, not evidence that the P/E was
    withheld. Packet construction stays fail-closed on the missing key; the
    decision-text guard uses the explicit status so it does not invalidate a
    pre-existing decision that never had a method matrix.
    """
    methods = _methods(state)
    if "pe" in methods:
        return str(methods.get("pe") or "").upper() != "VERIFIED"
    # Older checkpoints may not have the method matrix. The EPS status and the
    # fair-value verification flag are the explicit signals they do carry.
    if str(state.get("eps_status") or "").upper() in {"SUPPRESSED", "UNVERIFIED"}:
        return True
    return (
        state.get("research_fair_value_verified") is False
        and state.get("research_fair_value_low") is not None
    )


def fundamental_packet(state: dict[str, Any]) -> str:
    """The model's earnings facts, with no price, no shares and no per-share output."""
    text = str(state.get("fundamental_packet") or "").strip()
    if not text:
        # Old checkpoints have one package; it already omits per-share figures
        # when the basis failed, and the detector still guards the combination.
        text = str(state.get("research_package") or "").strip()
    if not text:
        return UNAVAILABLE
    if pe_suppressed(state):
        # The model package carries EPS even when the P/E is suppressed. Leaving
        # it in the packet lets the PM combine it with the technical packet's
        # price, so the per-share clauses are removed rather than merely
        # forbidden. Revenue, operating profit and net profit stay.
        text = strip_per_share_values(text)
        text += (
            "\n\nPacket rule: revenue, operating profit and net profit are usable as "
            "fundamental facts. Do not combine them with price, share count or any "
            "per-share figure to state a P/E, market cap, target or fair value."
        )
    return text


_EV_PER_SHARE = re.compile(
    r"(?im)^\|\s*EV/EBITDA per share\s*\|\s*([^|\n]+?)\s*\|"
)


def ev_cross_check(state: dict[str, Any]) -> str:
    """The verified EV/EBITDA per-share figure, when the method is usable.

    It is a cross-check, never a controlling valuation; the PM may cite it as a
    second method but may not turn it into a fair value or target.
    """
    if _methods(state).get("ev_ebitda") != "VERIFIED":
        return ""
    package = str(state.get("research_package") or "")
    match = _EV_PER_SHARE.search(package)
    if match is None:
        return ""
    value = " ".join(match.group(1).split())
    return (
        f"EV/EBITDA cross-check: {value} per share (verified second method; "
        "not a controlling fair value or target)."
    )


def valuation_packet(state: dict[str, Any]) -> str:
    """Only the valuation outputs that verified; empty when a method is suppressed."""
    text = str(state.get("valuation_packet") or "").strip()
    if text:
        return text
    low = state.get("research_fair_value_low")
    high = state.get("research_fair_value_high")
    if (
        not pe_suppressed(state)
        and low is not None
        and high is not None
        and bool(state.get("research_fair_value_verified", True))
    ):
        return f"P/E model band: {float(low):,.0f}-{float(high):,.0f}."
    ev = ev_cross_check(state)
    if pe_suppressed(state) and ev:
        return (
            "Valuation packet: P/E suppressed - no P/E, market cap, EPS-derived value, "
            "price target or fair-value range is available. " + ev
        )
    return (
        "Valuation packet: P/E suppressed - no P/E, market cap, EPS-derived value, "
        "price target or fair-value range is available. State valuation as unavailable."
    )


def technical_packet(state: dict[str, Any]) -> str:
    """Price and verified technical evidence: timing only, never valuation."""
    return str(state.get("market_report") or "")


_PE_TERM = re.compile(r"\bP/E\b|price[- ]to[- ]earnings|price/earnings", re.IGNORECASE)
_RATIO = re.compile(r"\b\d+(?:\.\d+)?\s*(?:x|times)\b", re.IGNORECASE)
_TARGET = re.compile(r"price target|target price|fair value", re.IGNORECASE)
_EARNINGS_TERM = re.compile(r"\bEPS\b|earnings|net profit|market cap", re.IGNORECASE)
_PER_SHARE = re.compile(
    r"\bEPS\b|earnings per share|per[- ]share|market cap|market capitali[sz]ation",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
# A P/E *value*, not the word P/E in a disclaimer. The gap stops at a
# semicolon or a different multiple, so "P/E is suppressed; EV/EBITDA 15x" is
# not read as a stated P/E.
_PE_NUMBER = r"(?!(?:19|20)\d{2}\b)\d+(?:\.\d+)?"
_PE_VALUE = re.compile(
    rf"\bP/E\b(?:(?!\bEV/EBITDA\b|[;.]).){{0,40}}?{_PE_NUMBER}"
    rf"|{_PE_NUMBER}\s*(?:x|times)\b(?:(?!\bEV/EBITDA\b|[;.]).){{0,20}}?\bP/E\b",
    re.IGNORECASE,
)
_PE_DISCLAIMER = re.compile(
    r"\bsuppressed\b|\bunavailable\b|\bnot available\b|\bwithheld\b|\bnot used\b"
    r"|\bnot relied\b|\bno P/E\b|\bcannot\b",
    re.IGNORECASE,
)


def _line_states_pe(line: str) -> bool:
    """Whether one line states a P/E value (a disclaimer does not)."""
    for clause in re.split(r"[;]", line):
        if not _PE_TERM.search(clause):
            continue
        if _PE_VALUE.search(clause):
            return True
        if _PE_DISCLAIMER.search(clause) and not re.search(r"\d", clause):
            continue
        # A bare P/E mention beside a numeric target is still a reconstruction;
        # the target check below catches that.
    return False


def reconstruction_findings(text: str, state: dict[str, Any]) -> list[str]:
    """Places the text reconstructs a suppressed P/E from remaining fields.

    A suppressed method is not merely hidden: price (technical packet) plus net
    profit (fundamental packet) reconstructs it, so the combination must be
    refused even though each input is visible. A disclaimer that the P/E is
    suppressed is not a reconstruction; the guard exists to stop a value, not
    the word.
    """
    if not pe_suppressed(state) or not str(text or "").strip():
        return []
    findings: list[str] = []
    if _line_states_pe(str(text)):
        findings.append("states a P/E")
    for sentence in _SENTENCE.split(text):
        if "ev/ebitda" in sentence.lower():
            continue                     # the second method, independently verified
        if _RATIO.search(sentence) and _EARNINGS_TERM.search(sentence):
            findings.append(
                "derives a multiple from earnings: " + " ".join(sentence.split())[:160]
            )
        if _TARGET.search(sentence) and re.search(r"\d", sentence):
            findings.append(
                "states a target or fair value: " + " ".join(sentence.split())[:160]
            )
    return findings


def strip_per_share_values(text: str) -> str:
    """Remove per-share fields from a model table without dropping the period row.

    A model row carries revenue, operating profit, net profit and EPS on one
    line. Dropping the whole line would remove the operating facts the PM is
    allowed to use, so only the per-share clauses are removed.
    """
    kept: list[str] = []
    for line in str(text or "").splitlines():
        if not (_PER_SHARE.search(line) or _PE_TERM.search(line)):
            kept.append(line)
            continue
        if line.lstrip().startswith("|"):
            # A table row is one record; a per-share cell makes the row a
            # per-share output. The EV cross-check is supplied separately.
            continue
        clauses = re.split(r"(?<=[,;])\s+", line)
        clean = [
            clause for clause in clauses
            if not (_PER_SHARE.search(clause) or _PE_TERM.search(clause))
        ]
        if clean:
            kept.append(" ".join(part.strip() for part in clean if part.strip()))
    return "\n".join(kept).strip()


def strip_suppressed_references(text: str) -> str:
    """Drop P/E, per-share and fair-value statements from one text block."""
    kept: list[str] = []
    for line in str(text or "").splitlines():
        stripped = line.strip()
        if not stripped:
            kept.append("")
            continue
        if stripped.startswith("|"):
            if _PE_TERM.search(stripped) or _PER_SHARE.search(stripped):
                continue
            if _TARGET.search(stripped) and re.search(r"\d", stripped):
                continue
            if _RATIO.search(stripped):
                # A valuation table's data row can lose its P/E header and
                # still carry "14.7x"; drop the row rather than leave the
                # multiple without its label.
                continue
            kept.append(line)
            continue
        sentences = _SENTENCE.split(line)
        clean = [
            sentence for sentence in sentences
            if not (
                _PE_TERM.search(sentence)
                or _PER_SHARE.search(sentence)
                or (_TARGET.search(sentence) and re.search(r"\d", sentence))
                or (
                    _RATIO.search(sentence)
                    and _EARNINGS_TERM.search(sentence)
                    and "ev/ebitda" not in sentence.lower()
                )
            )
        ]
        if clean:
            kept.append(" ".join(part.strip() for part in clean if part.strip()))
    return "\n".join(kept).strip()


def strip_suppressed_valuation(text: str) -> str:
    """Remove P/E, per-share and fair-value statements from a suppressed run.

    The PM still needs the analyst's operating discussion. This keeps the
    revenue, margin, cash-flow and risk sentences and drops the rows that would
    let the PM quote a withheld method.
    """
    body = strip_suppressed_references(text)
    if not body:
        return (
            "Valuation is suppressed in this run. The analyst report contained only "
            "P/E and per-share valuation, so no part of it is available for the decision."
        )
    return (
        "NOTE: P/E and per-share valuation are suppressed in this run. Those "
        "references have been removed from the analyst report below; use revenue, "
        "operating profit, net profit and the EV/EBITDA cross-check only.\n\n"
        + body
    )
