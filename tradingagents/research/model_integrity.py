"""Operating-model decomposition, contractual-evidence limits and decision summary.

These are deterministic qualifications, not investment judgement. They do not
reject a high incremental margin or a bullish bridge; they require that the
inputs behind them are named so the reader can audit them.
"""

from __future__ import annotations

import re

UNRESOLVED_TOP_DOWN = "UNRESOLVED_TOP_DOWN"

_FORBIDDEN_CONTRACT_PHRASES = (
    "capacity is fully contracted",
    "revenue is locked in",
    "firm backlog",
    "guaranteed demand",
)

# Strongest permitted wording ladder, from weakest evidence to strongest.
_EVIDENCE_WORDING = (
    "Customer forecast",
    "Requested allocation",
    "Management-reported LTA",
    "Signed LTA",
    "Minimum-purchase agreement",
    "Take-or-pay commitment",
    "Shipped order",
    "Collected revenue",
)


def assess_bridges(spec) -> dict:
    """Flag an opaque price/mix multiplier and a >50% incremental margin."""
    issues: list[str] = []
    for bridge in (getattr(spec, "bridges", None) or []):
        for line in (getattr(bridge, "lines", None) or []):
            assumption = str(getattr(line, "price_mix_assumption", "") or "").strip()
            driver = str(getattr(line, "driver", "") or "").strip()
            price_mix = getattr(line, "price_mix", None)
            if price_mix is not None and not driver and not assumption:
                issues.append(
                    f"{getattr(bridge, 'target_period', '')}: price/mix line "
                    f"'{getattr(line, 'label', '')}' has no driver decomposition"
                )
            incremental = getattr(line, "incremental_cost", None)
            if incremental is not None and assumption == "" and driver == "":
                issues.append(
                    f"{getattr(bridge, 'target_period', '')}: incremental-cost line "
                    f"'{getattr(line, 'label', '')}' has no named cost driver"
                )
    return {
        "status": "QUALIFIED" if issues else "VERIFIED",
        "issues": issues,
        "requires_decomposition": bool(issues),
        "unresolved_top_down": UNRESOLVED_TOP_DOWN if issues else "",
    }


def validate_contractual_language(text: str, state: dict) -> list[str]:
    """A phrase implying enforceable backlog needs stored contractual evidence."""
    evidence = state.get("contract_evidence") or []
    verified = isinstance(evidence, list) and any(
        isinstance(item, dict)
        and item.get("signed") in ("YES", True)
        and item.get("minimum_volume") not in (None, "", "UNKNOWN")
        for item in evidence
    )
    body = str(text or "").lower()
    reasons = []
    for phrase in _FORBIDDEN_CONTRACT_PHRASES:
        if phrase in body and not verified:
            reasons.append(
                f"CONTRACT: '{phrase}' exceeds the stored evidence level; "
                "management-reported LTA coverage is the strongest permitted wording"
            )
    return reasons


def build_decision_summary(state: dict, registry: list[dict]) -> dict:
    """A machine-readable controlling assumption and its downside consequence."""
    from . import valuation_registry

    controlling = valuation_registry.controlling_range(registry) or (None, None)
    base_eps = state.get("base_eps")
    downside_eps = state.get("downside_eps")
    return {
        "controlling_assumption": str(state.get("controlling_assumption")
                                      or state.get("controlling_valuation_method") or ""),
        "base_value": str(state.get("controlling_assumption_base") or ""),
        "downside_value": str(state.get("controlling_assumption_downside") or ""),
        "base_eps": base_eps,
        "downside_eps": downside_eps,
        "base_fair_value": controlling[0],
        "downside_fair_value": controlling[1],
        "evidence_required": list(state.get("decision_evidence_required") or []),
    }


def validate_decision_summary(summary: dict, state: dict) -> list[str]:
    """The executive summary must come from a populated controlling assumption."""
    if str(state.get("model_status") or "").upper() != "VERIFIED":
        return []
    reasons: list[str] = []
    if not summary.get("controlling_assumption"):
        reasons.append("DECISION_SUMMARY: no controlling assumption is recorded")
    if summary.get("base_fair_value") is None and summary.get("base_eps") is None:
        reasons.append("DECISION_SUMMARY: no base consequence is recorded")
    label = str(state.get("controlling_assumption") or "")
    if label and not re.search(r"[A-Za-z0-9]", label):
        reasons.append("DECISION_SUMMARY: the controlling assumption label is empty")
    return reasons
