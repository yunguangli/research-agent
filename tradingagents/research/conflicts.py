"""Record where the model, management and consensus disagree, and by how much.

This is a register, not an arbiter: the precedence rules already live in the
builder (a filing beats a vendor statement, a disclosed actual beats a forecast)
and are applied before the spec exists. What a debate needs is the *list* of
disagreements that survived — which figure each source gives, which one the
model publishes, and whether the gap is material.

A 0.5% tolerance keeps rounding noise out; a gap above it is recorded. The
register is intentionally small: metric, period, candidates, controlling value.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .kernel import ModelResult

TOLERANCE = 0.005   # 0.5%: below this, two sources are stating the same number


def build_driver_conflicts(state: dict) -> list[dict]:
    """The persistent controlling-driver conflicts a run carries.

    The register is written by the builder/repair layer; the publication gate
    only reads it. An absent register is an empty list, never a silent pass on a
    conflict that was never recorded.
    """
    raw = (
        (state or {}).get("driver_conflicts")
        or (state or {}).get("source_conflicts")
        or []
    )
    return [item for item in raw if isinstance(item, dict)]


def unresolved(items: list[dict]) -> list[dict]:
    """Conflicts that were not explicitly resolved or closed."""
    return [
        item for item in (items or [])
        if str(item.get("status") or "OPEN").upper() not in {"RESOLVED", "CLOSED"}
    ]


def publication_reasons(state: dict) -> list[str]:
    """Reader-facing reasons for unresolved controlling-driver conflicts.

    A conflict is only closable by a configured ``base_case_rule``: prose, the
    LLM or a "conservative" habit may not choose a base. When no rule selects a
    base, the conflict is UNRESOLVED and blocks publication.
    """
    reasons: list[str] = []
    for item in unresolved(build_driver_conflicts(state)):
        conflict = _as_driver_conflict(item)
        base, base_reason = select_base(conflict)
        metric = str(conflict.metric or "driver")
        period = str(conflict.period or "")
        head = f"{metric} {period}".strip()
        sources = _render_sources(conflict.candidates)
        if base is None:
            reasons.append(f"UNRESOLVED {head} — {base_reason}")
        else:
            detail = f" — {sources}" if sources else ""
            reasons.append(f"{head}{detail} (base {base:g} by {base_reason})")
    return reasons


_ALLOWED_BASE_RULES = (
    "min_fair_value",
    "max_fair_value",
    "median_fair_value",
    "primary_source",
)


def _allowed_base_rules() -> list[str]:
    """The packaged allow-list; a caller cannot widen it by prose."""
    try:
        from tradingagents import config as _config

        rules = (_config.controls().get("conflicts") or {}).get(
            "allowed_base_case_rules"
        )
        if isinstance(rules, list) and rules:
            return [str(rule) for rule in rules]
    except (ImportError, TypeError, ValueError):
        pass
    return list(_ALLOWED_BASE_RULES)


def _configured_base_rule() -> str:
    try:
        from tradingagents.dataflows.config import get_config

        return str(get_config().get("base_case_rule") or "")
    except (ImportError, TypeError, ValueError):
        return ""


def _render_sources(candidates: list[dict]) -> str:
    return ", ".join(
        str(source.get("source") or source.get("name") or "")
        for source in (candidates or [])
        if isinstance(source, dict)
    ).strip(", ")


@dataclass
class DriverConflict:
    """A controlling-driver disagreement and the rule that selects its base.

    ``base_case_rule`` is the only sanctioned selector. ``None`` means "fall
    back to the run's configured rule"; an unknown rule is unresolved, never
    quietly replaced by the most conservative candidate.
    """

    metric: str
    period: str
    candidates: list[dict] = field(default_factory=list)
    driver_id: str = ""
    base_case_rule: str = ""
    status: str = "OPEN"
    controlling_value: float | None = None
    controlling_source: str = ""

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "period": self.period,
            "driver_id": self.driver_id,
            "candidates": self.candidates,
            "base_case_rule": self.base_case_rule,
            "status": self.status,
            "controlling_value": self.controlling_value,
            "controlling_source": self.controlling_source,
        }


def _as_driver_conflict(item: dict) -> DriverConflict:
    if isinstance(item, DriverConflict):
        return item
    candidates = item.get("candidates") or item.get("sources") or []
    return DriverConflict(
        metric=str(item.get("metric") or ""),
        period=str(item.get("period") or ""),
        candidates=[c for c in candidates if isinstance(c, dict)],
        driver_id=str(item.get("driver_id") or ""),
        base_case_rule=str(item.get("base_case_rule") or ""),
        status=str(item.get("status") or "OPEN"),
        controlling_value=item.get("controlling_value"),
        controlling_source=str(item.get("controlling_source") or ""),
    )


def select_base(conflict: DriverConflict) -> tuple[float | None, str]:
    """Select the base value by the configured rule, or refuse to select one.

    Returns ``(value, reason)``. A ``None`` value means unresolved: the rule was
    missing or not on the allow-list, or no candidate carried a number.
    """
    candidates = [
        candidate for candidate in (getattr(conflict, "candidates", None) or [])
        if isinstance(candidate, dict)
    ]
    values: list[float] = []
    for candidate in candidates:
        try:
            values.append(float(candidate.get("value")))
        except (TypeError, ValueError):
            continue
    if not values:
        return None, "no candidate value to select"

    rule = str(getattr(conflict, "base_case_rule", "") or "").strip()
    if not rule:
        rule = _configured_base_rule()
    allowed = _allowed_base_rules()
    if rule not in allowed:
        return None, (
            f"no valid base_case_rule (got {rule or 'none'}; "
            f"allowed: {', '.join(allowed)})"
        )
    if rule == "min_fair_value":
        return min(values), "min_fair_value selected the lowest candidate"
    if rule == "max_fair_value":
        return max(values), "max_fair_value selected the highest candidate"
    if rule == "median_fair_value":
        ordered = sorted(values)
        middle = len(ordered) // 2
        if len(ordered) % 2:
            return ordered[middle], "median_fair_value selected the median candidate"
        return (
            (ordered[middle - 1] + ordered[middle]) / 2.0,
            "median_fair_value selected the median candidate",
        )
    # primary_source: the candidates are ordered by precedence, so the first wins.
    return values[0], "primary_source selected the first candidate"


_METRICS = ("revenue", "operating_profit", "net_profit")


@dataclass
class Conflict:
    metric: str
    period: str
    candidates: list[dict] = field(default_factory=list)
    controlling_value: float | None = None
    controlling_source: str = ""
    reason: str = ""
    material: bool = False

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "period": self.period,
            "candidates": self.candidates,
            "controlling_value": self.controlling_value,
            "controlling_source": self.controlling_source,
            "reason": self.reason,
            "material": self.material,
        }


def register(model: ModelResult, tolerance: float = TOLERANCE) -> list[Conflict]:
    """Every metric-period where two sources differ by more than ``tolerance``."""
    spec = model.spec
    conflicts: list[Conflict] = []
    for row in model.rows:
        guided = spec.guidance.get(row.label)
        consensus = (spec.consensus.periods.get(row.label) if spec.consensus else None) or {}
        for metric in _METRICS:
            candidates: list[dict] = []
            model_value = row.__dict__.get(metric)
            for source, block in (("company guidance", guided), ("consensus", consensus)):
                if block is None:
                    continue
                value = block.get(metric) if isinstance(block, dict) else getattr(block, metric, None)
                if value is not None:
                    candidates.append({"value": float(value), "source": source})
            if model_value is not None:
                candidates.append({"value": float(model_value), "source": f"model ({row.basis})"})
            if len(candidates) < 2:
                continue
            values = [c["value"] for c in candidates]
            spread = max(values) - min(values)
            if spread <= tolerance * max(abs(v) for v in values):
                continue
            controlling = candidates[-1] if model_value is not None else candidates[0]
            conflicts.append(
                Conflict(
                    metric=metric,
                    period=row.label,
                    candidates=candidates,
                    controlling_value=controlling["value"],
                    controlling_source=controlling["source"],
                    reason=(
                        "the model publishes its own forecast; guidance and consensus are "
                        "kept as reference"
                        if row.basis != "actual"
                        else "the disclosed actual controls"
                    ),
                    material=True,
                )
            )
    return conflicts


def render(conflicts: list[Conflict], limit: int = 12) -> str:
    """A compact table for the research package, or "" when nothing is material."""
    if not conflicts:
        return ""
    lines = [
        "Source variances (record only: the model's figure is the one published):",
        "| Period | Metric | Guidance | Consensus | Model |",
        "|---|---|---|---|---|",
    ]
    for conflict in conflicts[:limit]:
        by_source = {c["source"]: c["value"] for c in conflict.candidates}
        model = next((v for s, v in by_source.items() if s.startswith("model")), None)
        lines.append(
            f"| {conflict.period} | {conflict.metric.replace('_', ' ')} | "
            f"{by_source.get('company guidance', '—')} | "
            f"{by_source.get('consensus', '—')} | {model if model is not None else '—'} |"
        )
    if len(conflicts) > limit:
        lines.append(f"({len(conflicts) - limit} more in the appendix)")
    return "\n".join(lines)
