"""Recommendation consistency: the published call must reconcile with the upside.

The thresholds are an internal consistency check, not investment truth. A call
that disagrees with the implied return is allowed only with structured reasons
taken from the run state — never with free-text justification.
"""

from __future__ import annotations

import json
import re

from . import valuation_registry, values

_RATING_LINE = re.compile(r"\*\*Rating\*\*\s*:\s*([A-Za-z][A-Za-z ]*)", re.IGNORECASE)

BUY_THRESHOLD = 0.25
POSITIVE_THRESHOLD = 0.10
HOLD_THRESHOLD = -0.10

_LONG = ("buy", "overweight", "accumulate", "positive", "add", "initiate")
_NEUTRAL = ("hold", "neutral", "wait")
_SHORT = ("sell", "reduce", "underweight", "exit", "avoid")


def _family(rating: str) -> str | None:
    text = str(rating or "").strip().lower()
    if any(word in text for word in _LONG):
        return "long"
    if any(word in text for word in _SHORT):
        return "short"
    if any(word in text for word in _NEUTRAL):
        return "neutral"
    return None


def _thresholds(state: dict) -> tuple[float, float]:
    raw = state.get("recommendation_thresholds")
    if isinstance(raw, dict):
        try:
            return float(raw.get("positive", POSITIVE_THRESHOLD)), float(raw.get("hold", HOLD_THRESHOLD))
        except (TypeError, ValueError):
            pass
    return POSITIVE_THRESHOLD, HOLD_THRESHOLD


def _expected_family(implied: float, state: dict) -> str:
    # Buy (> +25%) and Accumulate (+10..+25%) are both long-side calls; the
    # matrix distinguishes them in the report, but the consistency check only
    # needs the side of the neutral band.
    positive, hold = _thresholds(state)
    if implied > positive:
        return "long"
    if implied < hold:
        return "short"
    return "neutral"


def _override_reasons(state: dict) -> list[str]:
    """Structured reasons only: no prose, no model-authored justification."""
    reasons: list[str] = []
    if str(state.get("decision_integrity") or "").upper().startswith("DEGRADED"):
        reasons.append("decision integrity is degraded")
    if str(state.get("technical_overlay") or "").lower() == "advisory":
        reasons.append("technical evidence is advisory only")
    if int(state.get("unresolved_material") or 0) > 0:
        reasons.append("material unresolved model challenges remain")
    if str(state.get("price_authority_conflict") or "").strip():
        reasons.append("a controlling price conflict is on the record")
    if str(state.get("economic_driver_mapping_status") or "").upper() == "PARTIAL":
        reasons.append("economic-driver mapping is partial")
    if str(state.get("segment_reconciliation_status") or "").upper() in (
        "INCOMPLETE", "INSUFFICIENT_DATA", "UNRESOLVED"
    ):
        reasons.append("segment reconciliation is incomplete")
    if str(state.get("operating_model_confidence") or "").upper() == "DEGRADED":
        reasons.append("operating-model confidence is degraded")
    try:
        audit = json.loads(str(state.get("decision_audit_result") or "{}"))
    except ValueError:
        audit = {}
    if isinstance(audit, dict) and audit and not audit.get("validation_passed", True):
        reasons.append("the decision audit did not pass")
    return reasons


def assess(state: dict, registry: list[dict] | None = None) -> dict:
    """Return the machine-readable consistency object for the run."""
    registry = registry if registry is not None else valuation_registry.build(state)
    range_ = valuation_registry.controlling_range(registry)
    current_price = _as_float(state.get("research_price"))
    rating = str(state.get("published_decision") or state.get("final_rating") or "")
    if not rating:
        match = _RATING_LINE.search(str(state.get("final_trade_decision") or ""))
        rating = match.group(1).strip() if match else ""
    result = {
        "recommendation": rating,
        # Three separate fields: the fundamental view, the trading action and
        # the expected-return band are never conflated into one rating string.
        "fundamental_view": str(state.get("decision_basis") or ""),
        "trading_action": str(
            state.get("new_investor_action") or state.get("holder_action") or ""
        ),
        "expected_return_band": None,
        "implied_return": None,
        "override": False,
        "override_reasons": [],
        "override_source": None,
        "consistent": True,
        "blocked": False,
    }
    basis = str(state.get("decision_basis") or "").lower()
    if range_ is None or current_price is None or current_price <= 0:
        result["override_reasons"] = ["no verified controlling valuation in this run"]
        return result
    if basis in ("technical", "event"):
        result["override_reasons"] = [f"decision basis is {basis}, not a fundamental valuation"]
        return result
    try:
        implied = values.expected_return(
            values.FairValue((range_[0] + range_[1]) / 2), values.SharePrice(current_price)
        )
    except (TypeError, ValueError):
        result["blocked"] = True
        result["override_reasons"] = ["expected return could not be computed with typed per-share values"]
        return result
    result["implied_return"] = round(implied, 6)
    positive, hold = _thresholds(state)
    result["expected_return_band"] = (
        "LONG" if implied > positive else "SHORT" if implied < hold else "NEUTRAL"
    )
    family, expected = _family(rating), _expected_family(implied, state)
    if family and expected and family != expected:
        reasons = _override_reasons(state)
        result["override"] = bool(reasons)
        result["override_reasons"] = reasons
        result["override_source"] = "SYSTEM_DERIVED" if reasons else None
        result["consistent"] = bool(reasons)
        result["blocked"] = not bool(reasons)
    return result


def _as_float(raw) -> float | None:
    try:
        return float(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None


def validate_structured_override(state: dict) -> list[str]:
    """A rating/band conflict needs structured reasons, never free text."""
    raw = state.get("override_reasons")
    if raw is None:
        return []
    if isinstance(raw, str):
        return ["RATING: the override reason is free text, not a structured list"]
    if not isinstance(raw, list) or not all(
        isinstance(item, str) and item.strip() for item in raw
    ):
        return ["RATING: override reasons must be a list of structured strings"]
    return []


def validate_rating_change_evidence(state: dict) -> list[str]:
    """A fair value above the price cannot, by itself, justify a downgrade."""
    evidence = state.get("evidence_to_downgrade")
    if not evidence or not isinstance(evidence, dict):
        return []
    if str(evidence.get("direction") or "").upper() != "DOWNGRADE":
        return []
    if str(evidence.get("metric") or "").lower() not in ("fair_value", "fair value"):
        return []
    price = _as_float(evidence.get("current_price"))
    threshold = _as_float(evidence.get("threshold"))
    if price is None or threshold is None:
        return []
    if threshold > price:
        return ["RATING: a fair value above the current price is cited as downgrade evidence"]
    return []
