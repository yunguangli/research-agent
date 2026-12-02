"""The single deterministic publication boundary.

Every check here reads typed state or the validated spec; none reads a model's
opinion. A failed check becomes a publication blocker with a named reason, so
the report cannot be written with a fact, a unit, a status or a controlling
range that the pipeline would not itself stand behind.
"""

from __future__ import annotations

import json
import re

from . import (
    assumptions,
    classification,
    conflicts,
    recommendation,
    rounding,
    valuation_registry,
    values,
)

VERIFIED = "VERIFIED"
QUALIFIED = "PASS_WITH_QUALIFICATION"
DEGRADED = "DEGRADED"
FAILED = "FAILED"
NOT_TESTED = "NOT_TESTED"
FAIL = "FAIL"

DISCLOSURE = (
    "The operating sensitivity model did not pass all validation tests. "
    "Scenario-dependent EPS and fair-value outputs should not be used for "
    "investment decisions."
)

_VOLUME = re.compile(r"\bon\s+([\d,]+)\s+shares?\b", re.IGNORECASE)
_ENTRY = re.compile(r"\*\*Entry Condition\*\*\s*:?\s*(.+?)(?:\n\n|\n\*\*|$)", re.IGNORECASE | re.DOTALL)


def _json(value, fallback):
    try:
        parsed = json.loads(str(value or ""))
    except (TypeError, ValueError):
        return fallback
    return parsed if isinstance(parsed, type(fallback)) else fallback


REL_TOL = rounding.REL_TOL


def _changed(delta, base) -> bool:
    """A full-precision delta against its pre-shock level (shared policy)."""
    return rounding.changed(delta, base)


def _broken_propagation(item: dict) -> bool:
    """A material shock that left a downstream output unchanged is a failed row."""
    material = any((
        _changed(item.get("revenue_impact"), item.get("base_revenue")),
        _changed(item.get("operating_profit_impact"), item.get("base_operating_profit")),
        _changed(item.get("pretax_profit_impact"), item.get("base_operating_profit")),
    ))
    if not material:
        return False
    stages = (
        ("net_income_impact", "base_net_income"),
        ("eps_impact", "base_eps"),
        ("fair_value_impact", "base_fair_value"),
        ("expected_return_impact", "base_expected_return"),
    )
    for key, base_key in stages:
        if key not in item:
            continue
        if not _changed(item.get(key), item.get(base_key)):
            return True
    return False


def _check(check_id: str, component: str, controlling: bool, status: str,
           reason: str, item_ids: list[str] | None = None) -> dict:
    return {
        "check_id": check_id,
        "component": component,
        "controlling": bool(controlling),
        "status": status,
        "reason": str(reason or ""),
        "item_ids": [str(item) for item in (item_ids or [])],
    }


def _worst(statuses: list[str]) -> str:
    order = {VERIFIED: 0, QUALIFIED: 1, DEGRADED: 1, NOT_TESTED: 2, FAILED: 3}
    return max(statuses, key=lambda value: order.get(value, 0), default=VERIFIED)


def _verification_failures(state: dict) -> list[str]:
    try:
        payload = json.loads(str(state.get("verification_checks") or "{}"))
    except ValueError:
        return []
    checks = payload.get("checks") if isinstance(payload, dict) else None
    if not isinstance(checks, list):
        return []
    return [
        str(item.get("name") or "VERIFICATION")
        for item in checks
        if isinstance(item, dict) and str(item.get("outcome") or "").upper() == FAILED
    ]


def rollup(state: dict) -> dict:
    """Classify every check, then let only a controlling failure fail the model.

    A non-controlling defect is a published qualification: it is listed, it is
    excluded from decision evidence, and it cannot set the model to FAILED. The
    weakest *controlling* check is the only input to the decision-facing status.
    """
    def upper(key: str) -> str:
        return str(state.get(key) or "").upper()

    items = [item for item in _json(state.get("sensitivity_items"), []) if isinstance(item, dict)]
    failed_items = [
        item for item in items
        if ("PROPAGATION_FAILED" in str(item).upper()
            or str(item.get("verification_status") or "").upper() in {"FAILED", "UNVERIFIED"}
            or _broken_propagation(item))
    ]
    # "Controlling" is the magnitude top-N rule, never decision_eligible. A
    # broken row that is not a controlling candidate is a qualification: it is
    # excluded from decision evidence but cannot block the report.
    controlling_failed = [
        item for item in failed_items if bool(item.get("controlling_candidate"))
    ]
    non_controlling_failed = [
        item for item in failed_items if not bool(item.get("controlling_candidate"))
    ]

    checks: list[dict] = []
    model_present = upper("model_status") not in ("", "NOT_APPLICABLE")
    if controlling_failed:
        checks.append(_check(
            "SENSITIVITY_PROPAGATION", "sensitivity", True, FAILED,
            f"{len(controlling_failed)} controlling sensitivity shock(s) failed propagation",
            [str(item.get("sensitivity_id") or "") for item in controlling_failed],
        ))
    elif non_controlling_failed:
        checks.append(_check(
            "SENSITIVITY_PROPAGATION", "sensitivity", False, QUALIFIED,
            f"{len(non_controlling_failed)} non-controlling sensitivity shock(s) failed "
            "propagation and are excluded from decision evidence; controlling sensitivities passed",
            [str(item.get("sensitivity_id") or "") for item in non_controlling_failed],
        ))
    else:
        checks.append(_check(
            "SENSITIVITY_PROPAGATION", "sensitivity", True, VERIFIED,
            "controlling sensitivities propagated to EPS and fair value",
        ))

    if model_present:
        if upper("model_status") == "UNVERIFIED" or str(
            state.get("research_model_source") or ""
        ) == "unavailable":
            checks.append(_check(
                "MODEL_AVAILABILITY", "model", True, FAILED,
                "the deterministic research model is unavailable; the report is diagnostic only",
            ))
        verification_failed = upper("verification_status") == FAIL and model_present
        if verification_failed:
            failing = _verification_failures(state) or ["VERIFICATION"]
            checks.append(_check(
                "VERIFICATION", "verification", True, FAILED,
                "verification failed: " + ", ".join(failing), failing,
            ))
        elif upper("verification_status") == QUALIFIED:
            checks.append(_check(
                "VERIFICATION", "verification", False, QUALIFIED,
                "verification passed with a qualification",
            ))
        if upper("decision_safety_check") == "FAIL":
            checks.append(_check(
                "DECISION_SAFETY", "decision", True, FAILED,
                "a rating or controlling fair value was published without a trusted basis",
            ))
        if upper("segment_evidence_schema_missing"):
            checks.append(_check(
                "SEGMENT_EVIDENCE_SCHEMA", "segment", True, FAILED,
                "the current Fundamentals report has no valid SEGMENT_EVIDENCE block",
            ))
        if state.get("deterministic_checks_executed") is False:
            checks.append(_check(
                "DETERMINISTIC_CHECKS", "model", True, FAILED,
                "deterministic checks were not executed",
            ))

    if upper("operating_model_confidence") == "DEGRADED":
        checks.append(_check(
            "OPERATING_MODEL", "operating_model", False, QUALIFIED,
            "operating-model confidence is degraded",
        ))
    if upper("economic_driver_mapping_status") == "PARTIAL":
        count = int(state.get("failed_driver_mappings") or 0)
        ids = _json(state.get("failed_driver_mapping_ids"), [])
        checks.append(_check(
            "ECONOMIC_DRIVER_MAPPING", "drivers", False, QUALIFIED,
            f"{count} non-controlling driver mapping(s) failed",
            [str(item) for item in ids],
        ))
    segment_status = upper("segment_reconciliation_status")
    if segment_status in {"INCOMPLETE", "INSUFFICIENT_DATA", "UNRESOLVED"}:
        controlling_segment = bool(state.get("segment_reconciliation_controlling"))
        checks.append(_check(
            "SEGMENT_RECONCILIATION", "segment", controlling_segment,
            FAILED if controlling_segment else QUALIFIED,
            f"segment reconciliation is {segment_status.lower()}",
        ))
    if upper("bridge_status") == "DEGRADED":
        checks.append(_check(
            "BRIDGE_ARITHMETIC", "bridge", False, QUALIFIED,
            "one or more bridge arithmetic checks are degraded",
            [str(item) for item in (state.get("model_integrity_issues") or [])],
        ))
    if upper("decision_process_check") == "DEGRADED":
        reasons = [
            str(reason) for reason in (state.get("process_reasons") or [])
            if "should not be used" not in str(reason).lower()
        ]
        checks.append(_check(
            "DECISION_PROCESS", "decision", False, QUALIFIED,
            "; ".join(reasons) or "decision process is degraded",
        ))
    if int(state.get("unresolved_blocking") or 0) > 0:
        checks.append(_check(
            "MODEL_REPAIR_CHALLENGE", "repair", True, FAILED,
            f"{int(state.get('unresolved_blocking') or 0)} repair challenge(s) remain blocking",
        ))
    if conflicts.unresolved(conflicts.build_driver_conflicts(state)):
        checks.append(_check(
            "SOURCE_CONFLICT", "source", True, FAILED,
            "unresolved controlling-driver source conflict",
        ))

    source_claims = _json(state.get("source_claim_findings"), [])
    source_failures = [
        item for item in source_claims
        if isinstance(item, dict)
        and bool(item.get("controlling"))
        and str(item.get("status") or "").upper()
        in {"CONTRADICTED", "UNSUPPORTED", "UNRESOLVED"}
    ]
    if source_failures:
        checks.append(_check(
            "SOURCE_CLAIM", "source", True, FAILED,
            "; ".join(
                str(item.get("reason") or "a source claim contradicts its evidence")
                for item in source_failures[:5]
            ),
            [str(item.get("check_id") or "SOURCE_CLAIM") for item in source_failures],
        ))
    source_qualifications = [
        item for item in source_claims
        if isinstance(item, dict)
        and not bool(item.get("controlling"))
        and str(item.get("status") or "").upper()
        in {"CONTRADICTED", "UNSUPPORTED", "UNVERIFIED"}
    ]
    if source_qualifications:
        checks.append(_check(
            "SOURCE_CLAIM", "source", False, QUALIFIED,
            "; ".join(
                str(item.get("reason") or "a non-controlling source claim")
                for item in source_qualifications[:5]
            ),
            [str(item.get("check_id") or "SOURCE_CLAIM") for item in source_qualifications],
        ))
    computed_claims = _json(state.get("computed_fact_findings"), [])
    computed_failures = [
        item for item in computed_claims
        if isinstance(item, dict)
        and bool(item.get("controlling"))
        and not bool(item.get("repaired"))
        and str(item.get("status") or "").upper()
        in {"CONTRADICTED", "UNSUPPORTED", "UNRESOLVED"}
    ]
    if computed_failures:
        checks.append(_check(
            "COMPUTED_FACT", "computed", True, FAILED,
            "; ".join(
                str(item.get("reason") or "a computed metric contradicts the model")
                for item in computed_failures[:5]
            ),
            [str(item.get("metric") or "COMPUTED_FACT") for item in computed_failures],
        ))

    controlling = [check for check in checks if check["controlling"]]
    blocking = [
        check for check in controlling
        if check["status"] in {FAILED, NOT_TESTED}
    ]
    qualifications = [
        check for check in checks
        if not check["controlling"] and check["status"] in {QUALIFIED, DEGRADED, FAILED, NOT_TESTED}
    ]
    weakest_controlling = _worst([check["status"] for check in controlling])
    if blocking:
        overall = FAILED if any(check["status"] == FAILED for check in blocking) else NOT_TESTED
    elif qualifications:
        overall = (
            DEGRADED
            if any(check["status"] == DEGRADED for check in qualifications)
            else QUALIFIED
        )
    else:
        overall = VERIFIED

    reasons = [
        f"{check['check_id']}: {check['reason']}"
        for check in checks
        if check["status"] in {FAILED, NOT_TESTED, QUALIFIED, DEGRADED}
    ]
    return {
        "overall_model_status": overall,
        "weakest_controlling_check": weakest_controlling,
        "sensitivity_status": (
            FAILED if controlling_failed else (QUALIFIED if non_controlling_failed else VERIFIED)
        ),
        "decision_use": (
            "PROHIBITED" if blocking else ("QUALIFIED" if qualifications else "ALLOWED")
        ),
        "reasons": reasons,
        "checks": checks,
        "blocking_checks": blocking,
        "qualification_checks": qualifications,
        "blocking_count": len(blocking),
        "qualification_count": len(qualifications),
    }


def _volume_from(text: str) -> float | None:
    matches = _VOLUME.findall(str(text or ""))
    if not matches:
        return None
    try:
        return float(matches[-1].replace(",", ""))
    except ValueError:
        return None


def _entry_condition(text: str) -> str:
    match = _ENTRY.search(str(text or ""))
    return match.group(1).strip() if match else ""


def _strip_blocked_note(text: str) -> str:
    """Remove the appended publication note before scanning prose.

    ``_apply_blocked_publication`` writes the gate's own reasons into the
    decision text. Scanning that text again would find phrases like "is not
    equivalent to" inside our diagnostic and re-fire the same finding forever.
    """
    body = str(text or "")
    marker = "**Publication blocked**"
    index = body.find(marker)
    return body[:index] if index >= 0 else body


def _labelled(check_id: str, values: list[str]) -> list[str]:
    return [
        value if str(value).split(":", 1)[0].isupper() else f"{check_id}: {value}"
        for value in values
        if str(value or "").strip()
    ]


def validate(state: dict, spec=None, executive_summary: str = "") -> list[str]:
    """Return every blocking reason, each prefixed with the failing check id.

    A non-controlling defect is never returned here; it is published as a
    qualification by :func:`rollup`. This function is the single source of
    publication blockers, so ``len(reasons)`` is the blocking count.
    """
    reasons: list[str] = []

    if spec is not None:
        controlled = " ".join(str(state.get(key) or "") for key in (
            "research_package", "research_package_artifact", "benchmark_basis",
        ))
        reasons.extend(_labelled(
            "CLASSIFICATION", classification.validate_controlled_labels(controlled, spec)
        ))
        reasons.extend(_labelled(
            "SOURCE_ACTUALS", classification.validate_source_actuals(spec)
        ))
        reasons.extend(_labelled(
            "ASSUMPTION_WORDING",
            assumptions.validate_wording(
                controlled + " " + str(state.get("valuation_wording") or "")
            ),
        ))

    prose = " ".join(str(state.get(key) or "") for key in (
        "fundamentals_report", "investment_plan",
    )) + " " + _strip_blocked_note(state.get("final_trade_decision"))
    reasons.extend(_labelled("CONVERSION", values.check_conversion_claims(prose)))

    market = str(state.get("market_report") or "")
    decision = _strip_blocked_note(state.get("final_trade_decision"))
    volume = _volume_from(market) or _volume_from(decision)
    entry = _entry_condition(decision)
    if volume and entry:
        try:
            values.parse_trigger_price(
                entry, current_price=state.get("research_price") or None, volume=volume
            )
        except ValueError as exc:
            reasons.append(f"MARKET_DATA: {exc}")

    registry = valuation_registry.build(state)
    already_blocked = str(state.get("publication_status") or "").upper() == "BLOCKED"
    # A blocked run has already had its controlling fair values cleared; the
    # registry can no longer contain a CONTROLLING range, which is not a fresh
    # defect. Only an unblocked run is held to the exactly-one rule.
    if not already_blocked:
        reasons.extend(_labelled(
            "VALUATION_REGISTRY", valuation_registry.validate(registry)
        ))
    reasons.extend(_labelled(
        "VALUATION_REGISTRY",
        valuation_registry.rejected_in_summary(
            _strip_blocked_note(executive_summary), registry
        ),
    ))
    consistency = recommendation.assess(state, registry)
    if consistency.get("blocked"):
        reasons.append(
            "RECOMMENDATION: the rating conflicts with the controlling range's implied "
            "return and no structured override reasons are present"
        )
    reasons.extend(_labelled(
        "RATING_EVIDENCE", recommendation.validate_rating_change_evidence(state)
    ))
    reasons.extend(_labelled(
        "STRUCTURED_OVERRIDE", recommendation.validate_structured_override(state)
    ))
    # Beat/miss claims are *diagnostics*, not publication blockers. A prose
    # heuristic cannot tell "beat/miss monitoring cadence" from a claim that a
    # beat occurred, so making it a blocker produces false positives. The
    # stored benchmark registry (state["benchmark_records"]) is kept as
    # structured evidence; evidence.benchmark_findings remains available to
    # the audit layer.
    rolled = rollup(state)
    if rolled.get("overall_model_status") == FAILED:
        reasons.append(
            "MODEL_STATUS: a controlling validation failed; publication is blocked"
        )
    for check in rolled.get("blocking_checks") or []:
        ids = ", ".join(check.get("item_ids") or [])
        detail = f" [{ids}]" if ids else ""
        reasons.append(
            f"{check['check_id']} ({check['component']}, controlling): "
            f"{check['reason']}{detail}"
        )
    # An unresolved conflict in a controlling driver blocks VERIFIED: no valid
    # base_case_rule selected a base, and prose or the LLM may not choose one.
    reasons.extend(_labelled(
        "SOURCE_CONFLICT", conflicts.publication_reasons(state)
    ))
    return reasons
