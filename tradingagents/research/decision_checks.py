"""Three independent decision checks, safe even when the model fails.

DECISION_SAFETY_CHECK asks whether the run published something it must not: a
rating or fair value built on an unavailable or conflicted model. A safe Not Rated
fallback passes this check.

DECISION_PROCESS_CHECK asks whether the process was fully validated: a verified
model, a passed decision audit, structured output and a final decision. A safe
fallback is DEGRADED, not failed.

PRODUCTION_DECISION_ALLOWED is true only when both checks pass, the decision is
FINAL, publication is not blocked and the run purpose is production.

``overall_model_status`` is the one roll-up the header, the report and the state
log share. It is the weakest *controlling* component, not the presence of a model
file: a verified forecast whose controlling sensitivity or segment check is
unverified is ``PASS_WITH_QUALIFICATION`` or ``DEGRADED``, never a bare
``VERIFIED``.
"""

from __future__ import annotations

import json
import re

PASS = "PASS"
DEGRADED = "DEGRADED"
FAIL = "FAIL"
NOT_APPLICABLE = "N/A"

VERIFIED = "VERIFIED"
QUALIFIED = "PASS_WITH_QUALIFICATION"
MODEL_DEGRADED = "DEGRADED"
MODEL_FAILED = "FAILED"
MODEL_NOT_APPLICABLE = "NOT_APPLICABLE"

# A controlling component in one of these states cannot carry a decision.
_HARD_FAILURE = {"UNVERIFIED", "INVALID", "FAILED", "NOT_TESTED"}
# The weakest controlling check becomes the published qualification.
_QUALIFYING = {"PASS_WITH_QUALIFICATION", "DEGRADED", "UNVERIFIED", "UNAVAILABLE"}


def _status(value) -> str:
    return str(value or "").strip().upper()


_ORDER = {
    MODEL_NOT_APPLICABLE: 0,
    VERIFIED: 1,
    QUALIFIED: 2,
    MODEL_DEGRADED: 3,
    MODEL_FAILED: 4,
}


def _normalise_declared(value) -> str:
    status = _status(value)
    if status in {"UNVERIFIED", "FAILED"}:
        return MODEL_FAILED
    if status in {"PASS_WITH_QUALIFICATION", "QUALIFIED", "PARTIALLY_VERIFIED"}:
        return QUALIFIED
    if status in {"DEGRADED", "PROVISIONAL"}:
        return MODEL_DEGRADED
    if status == "VERIFIED":
        return VERIFIED
    if status in {"NOT_APPLICABLE", "N/A", ""}:
        return ""
    return ""


def _worse(left: str, right: str) -> str:
    if not right:
        return left
    if not left:
        return right
    return left if _ORDER.get(left, 0) >= _ORDER.get(right, 0) else right


def _verification_checks(final_state: dict) -> list[dict]:
    """The individual verification results, when a state carries them."""
    try:
        data = json.loads(str(final_state.get("verification_checks") or "{}"))
    except (TypeError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    checks = data.get("checks")
    if not isinstance(checks, list):
        return []
    return [check for check in checks if isinstance(check, dict)]


def _json_list(final_state: dict, key: str) -> list[dict]:
    try:
        data = json.loads(str(final_state.get(key) or "[]"))
    except (TypeError, ValueError):
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def _source_claims(final_state: dict) -> list[dict]:
    return _json_list(final_state, "source_claim_findings")


def _computed_findings(final_state: dict) -> list[dict]:
    return _json_list(final_state, "computed_fact_findings")


def _failing_source_claims(final_state: dict) -> list[dict]:
    return [
        item for item in _source_claims(final_state)
        if bool(item.get("controlling"))
        and _status(item.get("status")) in {"CONTRADICTED", "UNSUPPORTED", "UNRESOLVED"}
    ]


def _failing_computed_findings(final_state: dict) -> list[dict]:
    return [
        item for item in _computed_findings(final_state)
        if bool(item.get("controlling"))
        and not bool(item.get("repaired"))
        and _status(item.get("status")) in {"CONTRADICTED", "UNSUPPORTED", "UNRESOLVED"}
    ]


def _failing_verification_checks(final_state: dict) -> list[dict]:
    return [
        check for check in _verification_checks(final_state)
        if _status(check.get("outcome")) == "FAIL"
    ]


def effective_rollup(final_state: dict) -> tuple[str, list[str]]:
    """Recompute the roll-up from the component inputs.

    A stored ``overall_model_status`` is an output, never an input to a check;
    old checkpoints are re-evaluated from their components instead of being
    trusted as a floor.
    """
    return model_rollup(final_state)


def model_rollup(final_state: dict) -> tuple[str, list[str]]:
    """The single model-status roll-up: the weakest controlling check wins.

    Returns ``(status, reasons)``. ``VERIFIED`` requires every controlling
    component to be verified. A non-controlling defect is a qualification; a
    controlling failure is ``FAILED``. A process degradation (advisory trader,
    a disclosure that says the outputs are not decision evidence) is
    ``DEGRADED`` and cannot be promoted to a production decision.
    """
    model = _status(final_state.get("model_status"))
    source = str(final_state.get("research_model_source") or "")
    if source == "unavailable" or model == "UNVERIFIED":
        return MODEL_FAILED, ["the deterministic research model is unavailable"]
    if model in {"", "NOT_APPLICABLE"}:
        return MODEL_NOT_APPLICABLE, []

    reasons: list[str] = []
    qualified: list[str] = []
    source_failures = _failing_source_claims(final_state)
    if source_failures:
        reasons.append(
            "source claims do not agree with their cited evidence: "
            + "; ".join(str(item.get("reason") or item.get("check_id")) for item in source_failures[:5])
        )
    computed_failures = _failing_computed_findings(final_state)
    if computed_failures:
        reasons.append(
            "computed facts disagree with the published prose: "
            + "; ".join(str(item.get("reason") or item.get("metric")) for item in computed_failures[:5])
        )
    if reasons:
        return MODEL_FAILED, reasons
    for label, key in (
        ("operating model", "operating_model_status"),
        ("EPS model", "eps_model_status"),
        ("valuation", "valuation_status"),
    ):
        value = _status(final_state.get(key))
        if value in _HARD_FAILURE:
            reasons.append(f"{label} is {value}")
    if int(final_state.get("unresolved_blocking") or 0) > 0:
        reasons.append(
            f"{int(final_state.get('unresolved_blocking') or 0)} blocking model "
            "challenge(s) remain unresolved"
        )
    failing_checks = _failing_verification_checks(final_state)
    if failing_checks:
        model_failing = [
            check for check in failing_checks
            if _status(check.get("name")) in {"SOURCE_CHECK", "MODEL_CHECK"}
        ]
        decision_failing = [
            check for check in failing_checks
            if _status(check.get("name")) == "DECISION_CHECK"
        ]
        if model_failing:
            reasons.append(
                "verification failed: "
                + "; ".join(
                    f"{check.get('name')}: " + "; ".join(map(str, check.get("reasons") or []))
                    for check in model_failing
                )
            )
        for check in decision_failing:
            # DECISION_CHECK tests the call, not the arithmetic. A documentation
            # gap qualifies; a decisive sensitivity, a blocking defect or an
            # unpropagated accepted correction withholds the rating.
            details = check.get("details") or {}
            reason_text = (
                "the decision check failed: "
                + "; ".join(map(str, check.get("reasons") or []))
            )
            if details.get("decisive") or details.get("blocking"):
                reasons.append(reason_text)
            else:
                qualified.append(reason_text)
    elif _status(final_state.get("verification_status")) == "FAIL":
        # Older states carry only the aggregate verdict. Keep the conservative
        # reading rather than assume the failure was non-controlling.
        reasons.append("verification failed")
    if reasons:
        return MODEL_FAILED, reasons

    if _status(final_state.get("operating_model_confidence")) == "DEGRADED":
        qualified.append("operating-model confidence is degraded")
    sensitivity_values = [
        _status(final_state.get(key))
        for key in (
            "model_node_sensitivity_status",
            "sensitivity_model_status",
            "sensitivity_status",
        )
    ]
    sensitivity_values = [value for value in sensitivity_values if value]
    if any(value != VERIFIED for value in sensitivity_values):
        sensitivity = next(value for value in sensitivity_values if value != VERIFIED)
        qualified.append(f"model-node sensitivity is {sensitivity}")
    mapping = _status(final_state.get("economic_driver_mapping_status"))
    failed_mappings = int(final_state.get("failed_driver_mappings") or 0)
    if mapping == "PARTIAL" or failed_mappings:
        qualified.append(
            f"model-node mapping is {mapping or 'PARTIAL'}"
            + (f" ({failed_mappings} failed)" if failed_mappings else "")
        )
    metadata = _status(final_state.get("driver_metadata_status"))
    metadata_gaps = int(final_state.get("driver_metadata_gaps") or 0)
    if metadata in {"MATERIAL_GAPS", "INCOMPLETE"} or metadata_gaps:
        qualified.append(
            f"driver metadata has {metadata_gaps or 'material'} gap(s)"
        )
    segment = _status(final_state.get("segment_reconciliation_status"))
    if segment in {"INCOMPLETE", "INSUFFICIENT_DATA", "UNRESOLVED"}:
        if final_state.get("segment_reconciliation_controlling"):
            reasons.append(f"controlling segment reconciliation is {segment}")
            return MODEL_FAILED, reasons
        qualified.append(f"segment reconciliation is {segment}")
    if _status(final_state.get("verification_status")) == QUALIFIED:
        qualified.append("verification passed with a qualification")
    for item in _source_claims(final_state):
        item_status = _status(item.get("status"))
        if item_status == "UNVERIFIED":
            qualified.append(
                "source claim is unverified: "
                + str(item.get("reason") or item.get("check_id") or "source")
            )
        elif item_status in {"CONTRADICTED", "UNSUPPORTED"} and not bool(
            item.get("controlling")
        ):
            qualified.append(
                "a non-controlling source claim contradicts its cited evidence: "
                + str(item.get("reason") or item.get("check_id") or "source")
            )
    for item in _computed_findings(final_state):
        if bool(item.get("repaired")):
            qualified.append(
                "a computed metric was repaired before publication: "
                + str(item.get("metric") or "metric")
            )
        elif _status(item.get("status")) in {"CONTRADICTED", "UNSUPPORTED", "UNRESOLVED"}:
            qualified.append(
                "a computed metric does not match the model: "
                + str(item.get("reason") or item.get("metric") or "metric")
            )

    if qualified:
        return QUALIFIED, qualified
    return VERIFIED, []


def failing_controls(final_state: dict) -> list[tuple[str, str]]:
    """(check_id, reason) for every controlling input that failed.

    A FAILED status must name the failing check; the header and the block
    reason both use this list, so a generic "model failed" cannot hide which
    component caused it.
    """
    controls: list[tuple[str, str]] = []
    model = _status(final_state.get("model_status"))
    source = str(final_state.get("research_model_source") or "")
    if source == "unavailable" or model == "UNVERIFIED":
        controls.append((
            "MODEL_AVAILABILITY",
            "the deterministic research model is unavailable or unverified",
        ))
    if _status(final_state.get("source_evidence_status")) == "EXTRACTION_FAILED":
        controls.append((
            "CORPUS_EXTRACTION_FAILED",
            "primary corpus documents could not be extracted",
        ))
    for label, key, check_id in (
        ("operating model", "operating_model_status", "OPERATING_MODEL"),
        ("EPS model", "eps_model_status", "EPS_MODEL"),
        ("valuation", "valuation_status", "VALUATION"),
        ("segment reconciliation", "segment_reconciliation_status", "SEGMENT_RECONCILIATION"),
    ):
        value = _status(final_state.get(key))
        if value in _HARD_FAILURE:
            controls.append((check_id, f"{label} is {value}"))
    if int(final_state.get("unresolved_blocking") or 0) > 0:
        controls.append((
            "MODEL_REPAIR_CHALLENGE",
            f"{int(final_state.get('unresolved_blocking') or 0)} blocking model "
            "challenge(s) remain unresolved",
        ))
    if _status(final_state.get("verification_status")) == "FAIL":
        controls.append(("VERIFICATION", "verification failed"))
    if _status(final_state.get("decision_safety_check")) == "FAIL":
        controls.append(("DECISION_SAFETY", "a validated decision was published on an untrusted basis"))
    for item in _failing_source_claims(final_state):
        controls.append((
            "SOURCE_CLAIM",
            str(item.get("reason") or "a source claim contradicts its cited evidence"),
        ))
    for item in _failing_computed_findings(final_state):
        controls.append((
            "COMPUTED_FACT",
            str(item.get("reason") or "a computed metric contradicts the model"),
        ))
    return controls


def decision_safety(final_state: dict) -> tuple[str, list[str]]:
    """Whether a *validated* decision was published on an untrusted basis.

    A diagnostic report may show the PM's provisional rating and fair value; they
    are not ``published_decision`` and the fair-value status is not PUBLISHED, so
    the safety check still passes. Only a validated surface on a failed model
    fails it.
    """
    reasons: list[str] = []
    overall, _ = effective_rollup(final_state)
    rating = str(final_state.get("published_decision") or "").strip()
    fair = str(final_state.get("publication_fair_value_status") or "").upper() == "PUBLISHED"
    if overall == MODEL_FAILED:
        if rating and rating.upper() not in {"NOT_RATED", "REVIEW"}:
            reasons.append(f"a {rating} rating was published without a verified model")
        if fair:
            reasons.append("a controlling fair value was published without a verified model")
    return (FAIL if reasons else PASS), reasons


def decision_process(final_state: dict) -> tuple[str, list[str]]:
    """Process readiness from independent inputs only.

    ``decision_status``, ``publication_status`` and ``decision_integrity`` are
    outputs. Reading them here would let a derived status feed back into its own
    check. The Portfolio Manager's structured status is an input: a PM fallback
    is controlling, even though a Trader fallback is not.
    """
    reasons: list[str] = []
    overall, overall_reasons = effective_rollup(final_state)
    if overall in (MODEL_FAILED, MODEL_DEGRADED):
        reasons.append(f"model status is {overall}")
        reasons.extend(overall_reasons)
    for check in _verification_checks(final_state):
        if _status(check.get("name")) != "DECISION_CHECK":
            continue
        outcome = _status(check.get("outcome"))
        if outcome in {"FAIL", "PASS_WITH_QUALIFICATION"}:
            label = "failed" if outcome == "FAIL" else "passed with a qualification"
            reasons.append(
                f"the decision check {label}: "
                + "; ".join(map(str, check.get("reasons") or []))
            )
    if str(final_state.get("action_status") or "") in {"advisory", "invalidated"}:
        reasons.append("the Portfolio Manager output is advisory")
    if str(final_state.get("price_authority_conflict") or "").strip():
        reasons.append("controlling prices conflict")
    if str(final_state.get("controlling_valuation_conflict") or "").strip():
        reasons.append("the controlling valuation method is conflicted")
    for item in _failing_source_claims(final_state):
        reasons.append(
            "a source claim contradicts its cited evidence: "
            + str(item.get("reason") or item.get("check_id") or "source")
        )
    for item in _failing_computed_findings(final_state):
        reasons.append(
            "a computed metric contradicts the model: "
            + str(item.get("reason") or item.get("metric") or "metric")
        )
    decisive = str(final_state.get("decisive_sensitivity_id") or "").strip()
    if decisive:
        # A rating that rests on a row which failed propagation is not process-
        # validated. The row is named, so the qualification is actionable.
        try:
            items = json.loads(str(final_state.get("sensitivity_items") or "[]"))
        except (TypeError, ValueError):
            items = []
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            if str(item.get("sensitivity_id") or "") != decisive:
                continue
            eligible = str(item.get("decision_eligible", "")).lower() == "true"
            if not eligible:
                reasons.append(
                    f"the decisive sensitivity {decisive} failed downstream propagation"
                )
            break
    if reasons:
        return DEGRADED, list(dict.fromkeys(reasons))
    return PASS, []


def block_publication(final_state: dict, reasons: list[str]) -> None:
    """Record a failed validation without withholding the report.

    The report is the debugging surface: it always keeps the analyst text, the
    PM's provisional rating and its fair value. ``published_decision`` stays
    ``NOT_RATED`` so automation cannot mistake the diagnostic view for a
    validated call, and the header names every failed check.
    """
    clean = [str(reason) for reason in reasons if str(reason).strip()]
    final_state["publication_status"] = "BLOCKED"
    final_state["publication_reasons"] = clean or ["PUBLICATION: validation failed"]
    final_state["blocking_checks"] = [
        {
            "check_id": reason.split(":", 1)[0] if ":" in reason else "PUBLICATION",
            "component": "publication",
            "controlling": True,
            "status": "FAILED",
            "reason": reason,
            "item_ids": [],
        }
        for reason in final_state["publication_reasons"]
    ]
    final_state["blocking_count"] = len(final_state["blocking_checks"])
    qualifications = [
        str(item) for item in (final_state.get("publication_qualifications") or [])
        if str(item).strip()
    ]
    final_state["qualification_checks"] = [
        {
            "check_id": reason.split(":", 1)[0] if ":" in reason else "QUALIFICATION",
            "component": "publication",
            "controlling": False,
            "status": "PASS_WITH_QUALIFICATION",
            "reason": reason,
            "item_ids": [],
        }
        for reason in qualifications
    ]
    final_state["qualification_count"] = len(final_state["qualification_checks"])
    final_state["report_status"] = "COMPLETE"
    final_state["decision_use"] = "DIAGNOSTIC_ONLY"
    provisional = str(final_state.get("provisional_decision") or "").strip()
    existing = str(final_state.get("final_rating") or "").strip()
    final_state["final_rating"] = (
        provisional or existing or "Not Rated"
    )
    final_state["overall_status"] = ""
    final_state["decision_status"] = "DIAGNOSTIC_ONLY"
    final_state["published_decision"] = "NOT_RATED"
    final_state["research_view"] = (
        provisional
        if provisional and provisional.upper() not in {"NOT_RATED", "REVIEW"}
        else (existing or "Not Rated")
    )
    final_state["production_ready"] = False
    final_state["production_reasons"] = list(final_state["publication_reasons"])
    final_state["production_decision_allowed"] = False
    final_state["publication_fair_value_status"] = "DIAGNOSTIC_ONLY"
    codes = "; ".join(final_state["publication_reasons"])
    final_state["decision_integrity"] = (
        "DEGRADED: validation failed" + (f" — {codes}" if codes else "")
    )
    decision = str(final_state.get("final_trade_decision") or "").strip()
    if decision:
        decision = re.sub(
            r"(?im)^\*\*Rating\*\*:\s*.*$",
            "**Rating**: NOT RATED — the controlling checks did not pass; "
            "the Portfolio Manager's provisional rating is withheld.",
            decision,
        )
    note = (
        "**Validation warning**: "
        + (codes or "validation failed")
        + ". The full report is published for review; the rating and fair value "
        "above are diagnostic only and not validated for decision use."
    )
    if decision:
        if "**Validation warning**" not in decision:
            final_state["final_trade_decision"] = decision + "\n\n" + note
        else:
            final_state["final_trade_decision"] = decision


def production_allowed(final_state: dict) -> bool:
    safety, _ = decision_safety(final_state)
    process, _ = decision_process(final_state)
    overall, _ = effective_rollup(final_state)
    purpose = str(final_state.get("run_purpose") or "production").lower()
    fallbacks = final_state.get("structured_fallbacks") or {}
    non_controlling = {
        str(agent) for agent in fallbacks if str(agent) != "Portfolio Manager"
    }
    trader_advisory = str(final_state.get("trader_status") or "") == "advisory"
    return (
        overall == VERIFIED
        and safety == PASS
        and process == PASS
        and not non_controlling
        and not trader_advisory
        and purpose == "production"
    )


def assess(final_state: dict) -> dict:
    overall, overall_reasons = effective_rollup(final_state)
    safety, safety_reasons = decision_safety(final_state)
    process, process_reasons = decision_process(final_state)
    integrity = str(final_state.get("decision_integrity") or "")
    if overall in {MODEL_FAILED, MODEL_DEGRADED} and not integrity.upper().startswith(
        "DEGRADED"
    ):
        integrity = "DEGRADED: " + "; ".join(overall_reasons or [overall])
    # The integrity label is derived from the same roll-up as the process and
    # safety checks. A DEGRADED process check can never sit beside a "validated"
    # integrity label, and the reverse is equally forbidden.
    if (
        integrity.strip().lower() in {"", "validated"}
        and (process != PASS or safety != PASS)
    ):
        reasons = list(dict.fromkeys([*process_reasons, *safety_reasons]))
        integrity = "DEGRADED: " + "; ".join(reasons) if reasons else "DEGRADED"
    fallbacks = final_state.get("structured_fallbacks") or {}
    non_controlling = sorted(
        str(agent) for agent in fallbacks
        if str(agent) not in {"Portfolio Manager"}
    )
    if (
        str(final_state.get("trader_status") or "") == "advisory"
        and "Trader" not in non_controlling
    ):
        non_controlling.append("Trader")
    production_reasons: list[str] = []
    if overall != VERIFIED:
        production_reasons.append(f"model status is {overall}")
        production_reasons.extend(overall_reasons)
    production_reasons.extend(process_reasons)
    production_reasons.extend(safety_reasons)
    for agent in non_controlling:
        production_reasons.append(f"{agent} output is advisory")
    if str(final_state.get("run_purpose") or "production").lower() != "production":
        production_reasons.append(
            f"run purpose is {final_state.get('run_purpose') or 'not recorded'}"
        )
    production_ready = production_allowed(final_state)
    if not production_ready and not production_reasons:
        production_reasons.append("a production prerequisite is not met")
    # One named reason per distinct condition; the model roll-up repeats a
    # component reason that the process check also reports.
    deduped: list[str] = []
    for reason in production_reasons:
        text = str(reason).strip()
        if text and text not in deduped:
            deduped.append(text)
    production_reasons = deduped
    # A stored qualified/failed status is not a floor for the roll-up, but it is
    # still a record that the label may not be "VERIFIED": the label is the
    # weakest of the recomputed roll-up and the status on the record.
    declared = _normalise_declared(final_state.get("overall_model_status"))
    verified_allowed = overall == VERIFIED
    if declared and _ORDER.get(declared, 0) > _ORDER.get(VERIFIED, 0):
        verified_allowed = False
        production_reasons.append(
            f"the recorded model status is {declared}, not VERIFIED"
        )
    return {
        "overall_model_status": overall,
        "overall_model_reasons": overall_reasons,
        "verified_label_allowed": verified_allowed,
        "decision_safety_check": safety,
        "decision_process_check": process,
        "production_ready": production_ready,
        # A production decision also needs the VERIFIED label: a qualified
        # record forbids publishing a decision even when the recomputed
        # components happen to verify.
        "production_decision_allowed": production_ready and verified_allowed,
        "production_reasons": production_reasons,
        "non_controlling_fallbacks": non_controlling,
        "safety_reasons": safety_reasons,
        "process_reasons": process_reasons,
        "decision_integrity": integrity,
    }
