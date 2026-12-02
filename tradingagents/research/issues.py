"""Deterministic model issues, collected before any LLM is asked.

The kernel refuses a model that does not tie, so at this point the identities
hold. What remains are the checks that are warnings by design - a label that
disagrees with its dates, two share bases that count different things, a segment
booking revenue before it is commissioned, a driver without its contract - plus
the recorded source variances. They are issues, not repairs: nothing here changes
a number, and nothing here can be downgraded by an LLM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from . import drivers, kernel, periods, shares
from .schemas import ModelError, ModelSpec

Severity = Literal["blocking", "material", "scenario_only"]


@dataclass
class Issue:
    kind: str
    severity: Severity
    detail: str
    fields: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "severity": self.severity,
            "detail": self.detail,
            "fields": self.fields,
        }


def _driver_issues(spec: ModelSpec) -> list[Issue]:
    """Every material bridge line names its driver, stage, segment and evidence."""
    drivers.normalize(spec)
    issues: list[Issue] = []
    for label, missing in drivers.incomplete(spec):
        issues.append(
            Issue(
                "driver_metadata",
                "material",
                f"INCOMPLETE_DRIVER: {label} is missing {', '.join(missing)}",
                [label],
            )
        )
    for detail, labels in drivers.overlaps(spec):
        issues.append(Issue("driver_overlap", "material", detail, list(labels)))
    return issues


def _capacity_issues(spec: ModelSpec) -> list[Issue]:
    """Volume must not exceed capacity x utilisation; missing evidence is named."""
    issues: list[Issue] = []
    for bridge in spec.bridges:
        for line in bridge.lines:
            text = " ".join((
                str(line.basis or ""),
                str(line.shocked_input or ""),
                str(line.economic_driver_id or ""),
                str(line.label or ""),
            )).lower()
            if "volume" not in text and "capacity" not in text:
                continue
            if (
                line.volume_units is None
                or line.capacity_units is None
                or line.utilization is None
            ):
                issues.append(Issue(
                    "capacity_utilisation",
                    "material",
                    f"CAPACITY_UTILISATION_UNVERIFIED: {line.label} has no numeric "
                    "volume, capacity and utilisation; the ceiling cannot be tested",
                    [line.label],
                ))
                continue
            ceiling = float(line.capacity_units) * float(line.utilization)
            if float(line.volume_units) > ceiling * (1 + 1e-6):
                issues.append(Issue(
                    "capacity_utilisation",
                    "material",
                    f"VOLUME_EXCEEDS_CAPACITY: {line.label} volume "
                    f"{line.volume_units:g} > capacity {line.capacity_units:g} x "
                    f"utilisation {line.utilization:g} = {ceiling:g}",
                    [line.label],
                ))
    return issues


def _residual_issues(spec: ModelSpec) -> list[Issue]:
    """A residual plug is labelled and capped as a share of its bridge."""
    issues: list[Issue] = []
    for bridge in spec.bridges:
        total = abs(float(bridge.total or 0))
        for line in bridge.lines:
            if not line.residual:
                continue
            share = abs(float(line.value or 0)) / total if total else 0.0
            if share > 0.25:
                issues.append(Issue(
                    "residual_plug",
                    "material",
                    f"RESIDUAL_PLUG_TOO_LARGE: {line.label} is {share:.0%} of the "
                    f"{bridge.metric} bridge {bridge.target_period}; cap is 25%",
                    [line.label],
                ))
            else:
                issues.append(Issue(
                    "residual_plug",
                    "material",
                    f"RESIDUAL_PLUG: {line.label} ({share:.0%} of the "
                    f"{bridge.metric} bridge {bridge.target_period})",
                    [line.label],
                ))
    return issues


def _seasonality_issues(spec: ModelSpec) -> list[Issue]:
    if spec.quarterly_plan and not str(spec.seasonality_source or "").strip():
        return [Issue(
            "seasonality",
            "material",
            "DEFAULT_SEASONALITY_UNVALIDATED: the quarterly plan states no seasonality "
            "source, so the split is a default assumption",
            ["quarterly plan"],
        )]
    return []


def collect(spec: ModelSpec) -> list[Issue]:
    """Every deterministic issue the *current* spec carries."""
    issues: list[Issue] = []
    for message in periods.audit_periods(spec):
        issues.append(Issue("period_label", "material", message, ["period label"]))
    for message in shares.basis_warnings(spec):
        issues.append(Issue("share_basis", "material", message, ["share basis"]))
    issues.extend(_driver_issues(spec))
    issues.extend(_capacity_issues(spec))
    issues.extend(_residual_issues(spec))
    issues.extend(_seasonality_issues(spec))
    for warning in spec.warnings:
        if "commissioned in" in warning:
            issues.append(Issue("commissioning", "material", warning, ["segment timing"]))
    try:
        model = kernel.run(spec, strict=False)
    except ModelError:
        return issues
    for conflict in getattr(model, "conflicts", []):
        issues.append(
            Issue(
                "source_variance",
                "scenario_only",
                f"{conflict.period} {conflict.metric}: "
                + ", ".join(
                    f"{candidate['source']} {candidate['value']:g}"
                    for candidate in conflict.candidates
                ),
                [f"{conflict.period} {conflict.metric}"],
            )
        )
    return issues


def counts(issues: list[Issue]) -> dict[str, int]:
    return {
        "blocking": sum(1 for issue in issues if issue.severity == "blocking"),
        "material": sum(1 for issue in issues if issue.severity == "material"),
        "scenario_only": sum(1 for issue in issues if issue.severity == "scenario_only"),
    }
