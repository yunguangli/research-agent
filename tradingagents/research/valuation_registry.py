"""One valuation range controls the recommendation; the rest have explicit roles.

Ranges are data, not prose. A rejected model output may stay in the appendix as
a diagnostic but may not reappear in the executive summary or determine the
expected return used by the recommendation check.
"""

from __future__ import annotations

import re

CONTROLLING = "CONTROLLING"
CROSS_CHECK = "CROSS_CHECK"
SCENARIO_ONLY = "SCENARIO_ONLY"
REJECTED = "REJECTED"

_RANGE = re.compile(r"([\d,]+(?:\.\d+)?)\s*[-–]\s*([\d,]+(?:\.\d+)?)")


def _number(raw) -> float | None:
    try:
        return float(str(raw).replace(",", "")) if raw is not None else None
    except (TypeError, ValueError):
        return None


def _range_of(state: dict, low_key: str, high_key: str) -> tuple[float, float] | None:
    low, high = _number(state.get(low_key)), _number(state.get(high_key))
    if low is None or high is None or low <= 0 or high < low:
        return None
    return low, high


def build(state: dict) -> list[dict]:
    """Derive the registry from structured state, without reading prose."""
    entries: list[dict] = []
    controlling = _range_of(state, "controlling_fair_value_low", "controlling_fair_value_high")
    if controlling:
        entries.append({
            "name": "Published controlling range", "status": CONTROLLING,
            "fair_value_low": controlling[0], "fair_value_high": controlling[1],
        })
    model = _range_of(state, "research_fair_value_low", "research_fair_value_high")
    decision = str(state.get("final_trade_decision") or "")
    rejected = bool(re.search(r"reject\w*\s+as\s+a\s+horizon|not\s+(?:published|used)", decision, re.I))
    if model and (not controlling or abs(model[0] - controlling[0]) > 0.005 * max(1.0, controlling[0])):
        entries.append({
            "name": "Model P/E band", "status": REJECTED if rejected else CROSS_CHECK,
            "fair_value_low": model[0], "fair_value_high": model[1],
        })
    for match in _RANGE.finditer(str(state.get("case_table") or "")):
        low, high = _number(match.group(1)), _number(match.group(2))
        if low is None or high is None or low <= 0:
            continue
        if any(abs(low - item["fair_value_low"]) < 1e-6 and abs(high - item["fair_value_high"]) < 1e-6
               for item in entries):
            continue
        entries.append({
            "name": "Debate scenario", "status": SCENARIO_ONLY,
            "fair_value_low": low, "fair_value_high": high,
        })
    return entries


def validate(registry: list[dict]) -> list[str]:
    reasons: list[str] = []
    if not registry:
        # A vanilla run has no valuation at all; that is NOT_APPLICABLE, not a
        # missing controlling range. Only a run that publishes a range is bound
        # by the exactly-one-controlling rule.
        return reasons
    controlling = [item for item in registry if item["status"] == CONTROLLING]
    if len(controlling) != 1:
        reasons.append(f"VALUATION: {len(controlling)} controlling ranges (exactly one required)")
    for item in registry:
        if item["fair_value_low"] > item["fair_value_high"]:
            reasons.append(f"VALUATION: {item['name']} has an inverted range")
        if item["fair_value_low"] <= 0:
            reasons.append(f"VALUATION: {item['name']} has a non-positive low bound")
    return reasons


def controlling_range(registry: list[dict]) -> tuple[float, float] | None:
    for item in registry:
        if item["status"] == CONTROLLING:
            return item["fair_value_low"], item["fair_value_high"]
    return None


def scrub_summary(text: str, registry: list[dict], final_state: dict | None = None) -> str:
    """Emit only the CONTROLLING range in investor-facing prose.

    Rejected, superseded, stress and scenario ranges are appendix diagnostics;
    a failed valuation method may not publish a per-share comparison either.
    This is a deterministic renderer rewrite, not a prompt change.
    """
    result = str(text or "")
    for item in registry:
        if item["status"] == CONTROLLING:
            continue
        low, high = f"{item['fair_value_low']:,.0f}", f"{item['fair_value_high']:,.0f}"
        for separator in ("-", "–", "—"):
            result = result.replace(
                f"{low}{separator}{high}", "[non-controlling range: appendix only]"
            )
            result = result.replace(
                f"{low} {separator} {high}", "[non-controlling range: appendix only]"
            )
    state = final_state or {}
    statuses = state.get("valuation_method_statuses")
    if isinstance(statuses, str):
        import json

        try:
            statuses = json.loads(statuses)
        except ValueError:
            statuses = {}
    if isinstance(statuses, dict) and any(
        str(value).upper() in {"UNAVAILABLE", "FAILED", "NOT_TESTED", "SUPPRESSED"}
        for value in statuses.values()
    ):
        # A failed method's per-share comparison is not a published output.
        result = re.sub(
            r"(?im)^[^\n]*\bper[- ]share comparison\b[^\n]*$",
            "[per-share comparison withheld: a valuation method is unavailable]",
            result,
        )
    return result


def rejected_in_summary(summary: str, registry: list[dict]) -> list[str]:
    """A rejected range may not be quoted as a live target without saying so."""
    reasons: list[str] = []
    text = str(summary or "")
    for item in registry:
        if item["status"] != REJECTED:
            continue
        low, high = f"{item['fair_value_low']:,.0f}", f"{item['fair_value_high']:,.0f}"
        pattern = re.compile(rf"{re.escape(low)}\s*[-–]\s*{re.escape(high)}")
        for match in pattern.finditer(text):
            window = text[max(0, match.start() - 160):match.end() + 160].lower()
            if not re.search(r"reject|not published|not used|reference only|internal", window):
                reasons.append(
                    f"VALUATION: rejected range {low}-{high} appears in the executive "
                    "summary without a rejection label"
                )
    return reasons
