"""Rank the model's own assumptions by their impact on fair value.

A sensitivity is a bridge line with a stated alternative: the model already says
"price declines cost 10", so the useful question is "what if it is 20?". Only
lines that carry both a ``driver`` and an ``alternative`` can be shocked; a line
without them is a research gap, not a proxy to invent.

The engine mutates one line at a time on a copy of the spec, re-runs the kernel,
and values the result. Nothing is estimated outside the model.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field

from . import kernel, rounding, valuation as valuation_module
from .schemas import Line, ModelError, ModelSpec


class SensitivityError(ValueError):
    """A cited sensitivity id that does not resolve to one ranked item."""

    def __init__(self, reason: str, code: str = "SENSITIVITY_FIELD_NOT_FOUND", **context):
        super().__init__(reason)
        self.code = code
        self.context = context


@dataclass
class Sensitivity:
    sensitivity_id: str
    driver: str
    model_field: str
    base_assumption: float
    alternative_assumption: float
    driver_id: str = ""
    economic_driver_id: str = ""
    shocked_input: str = ""
    revenue_impact: float | None = None
    operating_profit_impact: float | None = None
    pretax_profit_impact: float | None = None
    net_income_impact: float | None = None
    cash_flow_impact: float | None = None
    eps_impact: float | None = None
    fair_value_impact: float | None = None
    expected_return_impact: float | None = None
    # Pre-shock levels, kept so a propagation check can use a relative
    # tolerance instead of treating a display-rounded zero as no effect.
    base_revenue: float | None = None
    base_operating_profit: float | None = None
    base_net_income: float | None = None
    base_eps: float | None = None
    base_fair_value: float | None = None
    base_expected_return: float | None = None
    propagation_path: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    valuation_method: str = ""
    verification_status: str = "VERIFIED"
    # Stable keys behind the display id: the bridge the shock moves and the
    # assumption line inside it. Legacy driver slugs are aliases, never ids.
    bridge_id: str = ""
    model_field_id: str = ""
    metric: str = ""
    target_period: str = ""
    link_key: str = ""
    linked_to: str = ""
    duplicate_of: str = ""
    aliases: list[str] = field(default_factory=list)
    # The magnitude top-N set, fixed before verification and before the display
    # reorder. A failed row keeps its candidacy for the audit table.
    controlling_candidate: bool = False
    # Rule-based controlling evidence: the line's absolute contribution to its
    # own target-period bridge, fixed before the shock. A row whose fair-value
    # impact is zero because propagation broke can no longer hide from the
    # controlling set.
    controlling_share: float = 0.0
    controlling_reason: str = ""

    @property
    def decision_eligible(self) -> bool:
        return self.verification_status == "VERIFIED"

    def to_dict(self) -> dict:
        return {
            "sensitivity_id": self.sensitivity_id,
            "driver": self.driver,
            "driver_id": self.driver_id,
            "economic_driver_id": self.economic_driver_id,
            "shocked_input": self.shocked_input,
            "model_field": self.model_field,
            "bridge_id": self.bridge_id,
            "model_field_id": self.model_field_id,
            "metric": self.metric,
            "target_period": self.target_period,
            "link_key": self.link_key,
            "linked_to": self.linked_to,
            "duplicate_of": self.duplicate_of,
            "aliases": list(self.aliases),
            "controlling_candidate": self.controlling_candidate,
            "controlling_share": self.controlling_share,
            "controlling_reason": self.controlling_reason,
            "decision_eligible": self.decision_eligible,
            "base_assumption": self.base_assumption,
            "alternative_assumption": self.alternative_assumption,
            "revenue_impact": self.revenue_impact,
            "operating_profit_impact": self.operating_profit_impact,
            "pretax_profit_impact": self.pretax_profit_impact,
            "net_income_impact": self.net_income_impact,
            "cash_flow_impact": self.cash_flow_impact,
            "eps_impact": self.eps_impact,
            "fair_value_impact": self.fair_value_impact,
            "expected_return_impact": self.expected_return_impact,
            "base_revenue": self.base_revenue,
            "base_operating_profit": self.base_operating_profit,
            "base_net_income": self.base_net_income,
            "base_eps": self.base_eps,
            "base_fair_value": self.base_fair_value,
            "base_expected_return": self.base_expected_return,
            "propagation_path": self.propagation_path,
            "evidence_refs": self.evidence_refs,
            "valuation_method": self.valuation_method,
            "verification_status": self.verification_status,
        }


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug or "assumption"


def _midpoint(value: valuation_module.Valuation) -> float:
    if value.fair_value_low is not None and value.fair_value_high is not None:
        return (value.fair_value_low + value.fair_value_high) / 2
    return 0.0


REL_TOL = rounding.REL_TOL


def _changed(delta: float | None, base: float | None) -> bool:
    """Whether ``delta`` is a real move against the pre-shock level.

    Display rounding once turned a small but real effect into 0.00 and the
    propagation gate then treated the row as broken. The one rounding module
    owns the comparison and the display format.
    """
    return rounding.changed(delta, base)


def has_effect(item: Sensitivity) -> bool:
    """Whether the shock moved anything a reader could act on."""
    return any((
        _changed(item.revenue_impact, item.base_revenue),
        _changed(item.operating_profit_impact, item.base_operating_profit),
        _changed(item.pretax_profit_impact, item.base_operating_profit),
        _changed(item.net_income_impact, item.base_net_income),
        _changed(item.cash_flow_impact, item.base_net_income),
        _changed(item.eps_impact, item.base_eps),
        _changed(item.fair_value_impact, item.base_fair_value),
    ))


def validate_propagation(item: Sensitivity) -> list[str]:
    """Downstream stages that a material shock failed to move.

    This is the pure predicate behind the audit table and the publication gate:
    a moved operating profit with a frozen net income, EPS or fair value is a
    broken chain, never a harmless zero.
    """
    problems: list[str] = []
    stages = (
        ("net income", item.net_income_impact, item.base_net_income,
         item.operating_profit_impact),
        ("EPS", item.eps_impact, item.base_eps, item.net_income_impact),
        ("fair value", item.fair_value_impact, item.base_fair_value,
         item.operating_profit_impact),
        ("expected return", item.expected_return_impact, item.base_expected_return,
         item.operating_profit_impact),
    )
    for label, value, base, upstream in stages:
        if upstream is None or not _changed(upstream, None):
            continue
        if value is None:
            continue
        if not _changed(value, base):
            problems.append(label)
    return problems


def _declares_zero_pass_through(line) -> bool:
    """Whether the bridge line explicitly states a zero pass-through."""
    return "zero pass-through" in str(getattr(line, "formula", "") or "").lower()


def _propagation_failure(item: Sensitivity, metric: str, line) -> str:
    """The first stage a shock failed to reach, or "" when the chain is whole.

    A change at one level that leaves the next level untouched is a broken
    propagation, not a sensitivity. ``None`` means the stage is suppressed by
    the verification status, which is a different, already-reported condition.
    """
    stages = {
        "revenue": (
            ("operating-profit", item.operating_profit_impact, item.base_operating_profit),
            ("net-income", item.net_income_impact, item.base_net_income),
            ("EPS", item.eps_impact, item.base_eps),
            ("fair-value", item.fair_value_impact, item.base_fair_value),
            ("expected-return", item.expected_return_impact, item.base_expected_return),
        ),
        "operating_profit": (
            ("net-income", item.net_income_impact, item.base_net_income),
            ("EPS", item.eps_impact, item.base_eps),
            ("fair-value", item.fair_value_impact, item.base_fair_value),
            ("expected-return", item.expected_return_impact, item.base_expected_return),
        ),
        "net_profit": (
            ("EPS", item.eps_impact, item.base_eps),
            ("fair-value", item.fair_value_impact, item.base_fair_value),
            ("expected-return", item.expected_return_impact, item.base_expected_return),
        ),
    }.get(metric, ())
    for stage, value, base in stages:
        if value is None:
            continue
        if not _changed(value, base) and not _declares_zero_pass_through(line):
            return stage
    return ""


def _propagation_path(metric: str) -> list[str]:
    """The chain a shock travels, so the reader can audit the arithmetic."""
    if metric == "operating_profit":
        return ["operating_profit", "pretax_profit", "tax", "net_income", "eps", "fair_value"]
    if metric == "net_profit":
        return ["net_income", "eps", "fair_value"]
    if metric == "revenue":
        return ["revenue", "operating_profit", "net_income", "eps", "fair_value"]
    return [metric, "fair_value"]


def _later_forecast_labels(spec, period: str) -> list[str]:
    """Annual forecast periods declared after ``period``, in model order."""
    labels = [
        str(getattr(candidate, "label", ""))
        for candidate in (getattr(spec, "periods", []) or [])
        if str(getattr(candidate, "kind", "")) == "annual"
        and str(getattr(candidate, "basis", "")) != "actual"
    ]
    if period not in labels:
        return []
    return labels[labels.index(period) + 1:]


def _shift_net_profit(shock, base_model, spec, period: str, operating_delta: float,
                      mode: str = "carry") -> None:
    """Carry an operating-profit move to net profit through the model's own tax.

    A model with its own net-profit bridge still has to move when a driver moves:
    returning early left operating profit shocked and net income untouched, so
    the ranked table showed a non-zero OP effect with zero EPS and fair value.
    The bridge is rebased with one explicit pass-through line, keeping its other
    lines and provenance intact.
    """
    row = next((candidate for candidate in base_model.rows if candidate.label == period), None)
    financials = shock.forecast.get(period)
    if (
        row is None
        or not row.operating_profit
        or financials is None
        or financials.net_profit is None
    ):
        return
    tax = spec.effective_tax_rate
    if tax is None and row.ordinary_profit and row.net_profit:
        tax = 1 - row.net_profit / row.ordinary_profit
    if tax is not None:
        net_delta = operating_delta * (1 - float(tax))
    else:
        net_delta = operating_delta * (row.net_profit / row.operating_profit)
    financials.net_profit += net_delta
    # A model with its own net-profit bridge must move with the level it
    # explains, or the kernel rejects the shock as an internal contradiction.
    incoming = next(
        (
            bridge
            for bridge in shock.bridges
            if bridge.metric == "net_profit" and bridge.target_period == period
        ),
        None,
    )
    if incoming is not None:
        base_period = incoming.base_period
        prior_shock = shock.forecast.get(base_period)
        prior_base = next(
            (candidate for candidate in base_model.rows if candidate.label == base_period),
            None,
        )
        already_shifted = (
            prior_shock is not None
            and prior_shock.net_profit is not None
            and prior_base is not None
            and prior_base.net_profit is not None
            and abs(
                (prior_shock.net_profit - prior_base.net_profit) - net_delta
            ) <= 1e-6
        )
        if not already_shifted:
            incoming.lines.append(
                Line(
                    label=f"operating-profit sensitivity pass-through {period}",
                    value=net_delta,
                    provenance="derived",
                    formula="operating-profit shock x (1 - effective tax rate)",
                )
            )
        if incoming.declared_total is not None:
            incoming.declared_total += net_delta
    # The next period's bridge starts from this period's net profit, so it has
    # to move too — otherwise the kernel sees a stale starting level. In
    # ``carry`` mode this walk is transitive (the caller will not revisit the
    # later periods); in ``per_period`` mode the caller applies each later
    # period's own delta, so only the immediate next period is carried here.
    current = period
    updated = {period}
    while True:
        later = next(
            (
                bridge
                for bridge in shock.bridges
                if bridge.metric == "net_profit" and bridge.base_period == current
            ),
            None,
        )
        if later is None:
            break
        later.base_value += net_delta
        if later.declared_total is not None:
            later.declared_total += net_delta
        later_financials = shock.forecast.get(later.target_period)
        if later_financials is not None and later_financials.net_profit is not None:
            later_financials.net_profit += net_delta
        later_flow = shock.cashflow.get(later.target_period)
        if later_flow is not None and later_flow.net_profit is not None:
            later_flow.net_profit += net_delta
        updated.add(later.target_period)
        if mode != "carry":
            break
        current = later.target_period
    # A model without a net-profit bridge is still a multi-year model. The
    # operating-profit level shift must move every later forecast row, or EPS
    # and fair value stay frozen and the row is falsely labelled non-controlling.
    if mode == "carry":
        for label in _later_forecast_labels(spec, period):
            if label in updated:
                continue
            later_financials = shock.forecast.get(label)
            if later_financials is not None and later_financials.net_profit is not None:
                later_financials.net_profit += net_delta
            later_flow = shock.cashflow.get(label)
            if later_flow is not None and later_flow.net_profit is not None:
                later_flow.net_profit += net_delta
    # The cash-flow statement restates net profit; leaving it behind makes the
    # kernel reject the shock as an internal contradiction.
    flow = shock.cashflow.get(period)
    if flow is not None and flow.net_profit is not None:
        flow.net_profit += net_delta


def _operating_delta_from_revenue(base_model, period: str, revenue_delta: float) -> float:
    """A revenue shock reaches operating profit at the model's own incremental margin."""
    spec = base_model.spec
    revenue = spec.bridge("revenue", period)
    operating = spec.bridge("operating_profit", period)
    if revenue is None or operating is None:
        return 0.0
    if revenue.declared_total is None or operating.declared_total is None:
        return 0.0
    revenue_change = revenue.declared_total - revenue.base_value
    operating_change = operating.declared_total - operating.base_value
    if abs(revenue_change) < 1e-9:
        return 0.0
    return revenue_delta * operating_change / revenue_change


def _apply_shift(
    shock, base_model, spec, metric: str, period: str, delta: float,
    follow: bool = True, net_mode: str = "carry", line=None, bridge=None,
) -> None:
    """Move one period's level and every later period built on it.

    A bridge is a decomposition of a level, not an isolated fact: if FY3/27
    operating profit falls by 6, the FY3/28 bridge starts from 6 less and its
    own deltas land 6 lower. Without this the kernel rejects every later shock
    as an arithmetic error and the driver silently disappears.
    """
    visited: set[str] = set()
    while period and period not in visited:
        first = not visited
        visited.add(period)
        financials = shock.forecast.get(period)
        if financials is not None and getattr(financials, metric) is not None:
            setattr(financials, metric, getattr(financials, metric) + delta)
        # The bridge that builds this period's level must move with it, or the
        # kernel sees a stated figure its own decomposition cannot reproduce.
        incoming = next(
            (
                bridge
                for bridge in shock.bridges
                if bridge.metric == metric and bridge.target_period == period
            ),
            None,
        )
        if incoming is not None and incoming.declared_total is not None:
            incoming.declared_total += delta
        if metric == "operating_profit":
            # The first period carries the net-profit level through every later
            # period; the later iterations of a level shift must not repeat it.
            if first:
                _shift_net_profit(shock, base_model, spec, period, delta, mode=net_mode)
        elif metric == "revenue" and first:
            # The shock is a one-year move: the later periods carry the same
            # level through the operating-profit walk, not a second pass-through.
            operating_delta = None
            if bridge is not None and line is not None:
                operating_delta = _linked_operating_delta(
                    spec, bridge, line, delta
                )
            if operating_delta is None:
                operating_delta = _operating_delta_from_revenue(
                    base_model, period, delta
                )
            if operating_delta:
                # The operating-profit bridge must still tie: the revenue shock
                # lands as one explicit pass-through line rather than silently
                # changing an existing driver's value.
                operating_bridge = next(
                    (
                        bridge
                        for bridge in shock.bridges
                        if bridge.metric == "operating_profit"
                        and bridge.target_period == period
                    ),
                    None,
                )
                if operating_bridge is not None:
                    operating_bridge.lines.append(
                        Line(
                            label=f"revenue pass-through {period}",
                            value=operating_delta,
                            provenance="derived",
                            formula="revenue shock x the model's own incremental operating margin",
                            driver="revenue pass-through",
                            alternative=operating_delta,
                        )
                    )
                # The revenue loop already visits every later period, so the
                # operating-profit pass-through must not walk them again: that
                # applied the same shock twice and broke the net-profit bridge.
                _apply_shift(
                    shock, base_model, spec, "operating_profit", period, operating_delta,
                    follow=True, net_mode="carry",
                )
        elif metric == "net_profit":
            # A direct net-profit bridge shock must move the cash-flow statement
            # too; leaving it behind makes the kernel reject the shock as an
            # internal contradiction even though the bridge itself ties.
            flow = shock.cashflow.get(period)
            if flow is not None and flow.net_profit is not None:
                flow.net_profit += delta
        later = next(
            (
                bridge
                for bridge in shock.bridges
                if bridge.metric == metric and bridge.base_period == period
            ),
            None,
        )
        if later is not None and follow:
            # The next bridge starts from this period's level even when this
            # call does not walk into it; a stale base fails the kernel.
            later.base_value += delta
        if not follow or later is None:
            break
        period = later.target_period


def _normalise_label(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def _gap_driver_label(gap: str) -> str:
    for prefix in (
        "SENSITIVITY_PROPAGATION_FAILED: ",
        "RESEARCH_GAP_NO_PROPAGATION: ",
    ):
        if str(gap).startswith(prefix):
            return str(gap)[len(prefix):].split(":", 1)[0].strip()
    return ""


def _canonical_driver_key(text: str) -> str:
    """The economic driver's identity, without qualifiers.

    "Cell 8 loading / utilisation (operating-profit contribution)" and
    "Cell 8 loading (operating-profit contribution)" are one driver, not two.
    """
    base = re.split(r"[/\(\[]", str(text or ""), maxsplit=1)[0]
    return _slug(base)


def _driver_link_key(line) -> str:
    """A key shared by the revenue and operating-profit line for one driver.

    The builder's ``driver_id`` often prefixes the statement line (``rev_price``
    / ``op_price``); stripping that prefix links the two representations. A
    spec without ids falls back to the canonical label.
    """
    driver_id = str(getattr(line, "driver_id", "") or "").lower()
    key = re.sub(
        r"^(?:rev|revenue|sales|op|operating_profit|operating)_", "", driver_id
    )
    if key:
        return key
    return _canonical_driver_key(
        getattr(line, "driver", "") or getattr(line, "label", "")
    )


def _linked_operating_line(spec, revenue_bridge, line):
    operating = next(
        (
            bridge
            for bridge in getattr(spec, "bridges", []) or []
            if bridge.metric == "operating_profit"
            and bridge.target_period == revenue_bridge.target_period
        ),
        None,
    )
    if operating is None:
        return None
    key = _driver_link_key(line)
    return next(
        (candidate for candidate in operating.lines if _driver_link_key(candidate) == key),
        None,
    )


def _linked_operating_delta(spec, revenue_bridge, line, revenue_delta: float):
    """The OP move implied by the linked OP line, or None when unlinked.

    A model that states the same price/mix driver on both statements has one
    economic shock. The revenue line's alternative maps to the OP line's
    alternative; a custom delta scales by the OP line's own flow-through.
    """
    operating_line = _linked_operating_line(spec, revenue_bridge, line)
    if operating_line is None:
        return None
    revenue_alternative = getattr(line, "alternative", None)
    revenue_value = float(getattr(line, "value", 0) or 0)
    operating_value = float(getattr(operating_line, "value", 0) or 0)
    operating_alternative = getattr(operating_line, "alternative", None)
    if (
        revenue_alternative is not None
        and operating_alternative is not None
        and abs(revenue_delta - (float(revenue_alternative) - revenue_value)) <= 1e-9
    ):
        return float(operating_alternative) - operating_value
    if abs(revenue_value) > 1e-9:
        return revenue_delta * operating_value / revenue_value
    return None


def _canonical_driver_map(spec) -> dict[str, str]:
    """Every display label the model uses, resolved to its canonical driver id."""
    mapping: dict[str, str] = {}
    for bridge in getattr(spec, "bridges", []) or []:
        for line in bridge.lines:
            canonical = _canonical_driver_key(line.driver or line.label)
            for label in (line.driver, line.label):
                key = _normalise_label(label)
                if key:
                    mapping[key] = canonical
    return mapping


def _verified_driver_ids(items) -> set[str]:
    return {
        _canonical_driver_key(item.driver)
        for item in items
        if item.verification_status == "VERIFIED"
    }


def filter_gaps(spec, items, gaps: list[str]) -> list[str]:
    """Drop a failed mapping when the same canonical driver verified elsewhere."""
    canonical = _canonical_driver_map(spec)
    verified = _verified_driver_ids(items)
    verified_labels = [
        _normalise_label(item.driver) for item in items
        if item.verification_status == "VERIFIED"
    ]
    kept: list[str] = []
    for gap in gaps:
        label = _gap_driver_label(gap)
        driver_id = (
            canonical.get(_normalise_label(label)) or _canonical_driver_key(label)
        )
        if driver_id in verified:
            continue
        if label and any(
            _normalise_label(label) in display for display in verified_labels
        ):
            continue
        kept.append(gap)
    return kept


def mapping_summary(spec, items, gaps: list[str]) -> dict:
    """Economic-driver coverage, kept separate from model-node propagation."""
    canonical = _canonical_driver_map(spec)
    failed: dict[str, str] = {}
    for gap in gaps:
        label = _gap_driver_label(gap)
        driver_id = (
            canonical.get(_normalise_label(label)) or _canonical_driver_key(label)
        )
        if driver_id and driver_id not in failed:
            failed[driver_id] = label
    return {
        "economic_driver_mapping_status": "PARTIAL" if failed else "COMPLETE",
        "failed_driver_mappings": len(failed),
        "failed_driver_mapping_ids": sorted(failed),
    }


def rank(
    spec: ModelSpec, top: int = 5, *, eps_verified: bool = True, pe_verified: bool = True
) -> tuple[list[Sensitivity], list[str]]:
    """``(ranked sensitivities, research gaps)`` for the spec's own assumptions."""
    from . import drivers

    drivers.normalize(spec)
    try:
        base_model = kernel.run(spec)
        base_valuation = valuation_module.value(base_model)
    except ModelError:
        return [], ["the model does not tie"]
    base_row = next(
        (row for row in base_model.rows if row.label == base_valuation.period), None
    )
    basis = spec.valuation.fair_value_basis or spec.eps_basis
    base_eps = base_row.eps.get(basis) if base_row else None
    multiple_mid = base_valuation.multiple_base or (
        spec.valuation.fair_value_multiple_low + spec.valuation.fair_value_multiple_high
    ) / 2
    # Fair value is EPS x the model's own mid multiple: a declared band is a
    # static number and would show every shock as zero impact.
    base_fair = (
        base_eps * multiple_mid
        if base_eps is not None and multiple_mid
        else _midpoint(base_valuation)
    )
    try:
        base_price = float(spec.valuation.price)
    except (TypeError, ValueError, AttributeError):
        base_price = 0.0

    results: list[Sensitivity] = []
    gaps: list[str] = []
    seen: set[str] = set()
    for bridge in spec.bridges:
        for line in bridge.lines:
            if not line.driver or line.alternative is None:
                if line.driver:
                    gaps.append(
                        f"RESEARCH_GAP_NO_PROPAGATION: {line.label} has a driver but no "
                        "alternative assumption, so no path to EPS or fair value exists"
                    )
                elif abs(line.value) > 0:
                    gaps.append(f"RESEARCH_GAP_NO_PROPAGATION: {line.label} names no driver")
                continue
            if abs(line.alternative - line.value) < 1e-9:
                continue
            shock = copy.deepcopy(spec)
            # A group-level shock tests the assumption, not the segment
            # decomposition: keeping the old segment split would reject every
            # operating-profit move as a segment-sum error.
            shock.segments = {}
            # The declared band and scenarios are outputs of the base case; a
            # shock re-derives the band from EPS x the model's own multiples.
            shock.valuation.fair_value_low = None
            shock.valuation.fair_value_high = None
            shock.scenarios = []
            target = next(
                (b for b in shock.bridges
                 if b.metric == bridge.metric
                 and b.base_period == bridge.base_period
                 and b.target_period == bridge.target_period),
                None,
            )
            if target is None:
                continue
            changed = next((c for c in target.lines if c.label == line.label), None)
            if changed is None:
                continue
            changed.value = line.alternative
            delta = line.alternative - line.value
            # The shock changes a level, so every later period built on it moves
            # too: rebase each downstream bridge and carry the delta forward.
            _apply_shift(
                shock, base_model, spec, bridge.metric, bridge.target_period, delta,
                line=line, bridge=bridge,
            )
            try:
                model = kernel.run(shock)
                value = valuation_module.value(model)
            except ModelError as exc:
                # A shock that cannot be recomputed is a named failure, never a
                # silent zero: the driver would otherwise look irrelevant.
                gaps.append(
                    f"SENSITIVITY_PROPAGATION_FAILED: {line.label}: the shock could "
                    f"not be recomputed ({exc})"
                )
                continue
            row = next((r for r in model.rows if r.label == base_valuation.period), None)
            if row is None:
                continue
            # A display string is not a key. The id names the bridge and the
            # assumption line; the driver slug is kept only as a legacy alias,
            # so a review written before this change still resolves.
            bridge_id = f"{_slug(bridge.metric)}_{_slug(bridge.target_period)}"
            model_field_id = _slug(line.label)
            shocked = str(
                line.shocked_input
                or ("operating_profit" if bridge.metric == "operating_profit" else bridge.metric)
            )
            value_id = _slug(
                line.economic_driver_id if line.explicit_contract and line.economic_driver_id
                else line.label
            )
            display_driver = line.driver or line.label
            economic_id = value_id
            misleading_capacity_name = bool(
                re.search(
                    r"utilis|utiliz|loading|capacity",
                    f"{line.driver or ''} {line.label or ''}",
                    re.IGNORECASE,
                )
            )
            if (
                bridge.metric == "operating_profit"
                and not line.capacity_source
                and line.utilization is None
                and shocked == "operating_profit"
                and (line.explicit_contract or line.shocked_input or misleading_capacity_name)
                and not value_id.endswith("op_contribution")
            ):
                # A shock applied directly to operating profit is not capacity
                # utilisation: name the input it actually moves.
                value_id = f"{value_id}_op_contribution"
                display_driver = f"{display_driver} (operating-profit contribution)"
            sensitivity_id = f"{bridge_id}_{value_id}"
            if sensitivity_id in seen:
                sensitivity_id = f"{sensitivity_id}_{len(seen)}"
            seen.add(sensitivity_id)
            legacy = _slug(line.driver)
            aliases = [legacy, economic_id, _slug(line.driver_id), _slug(line.label)]
            aliases.extend(_slug(alias) for alias in (line.driver_aliases or []))
            if legacy != model_field_id:
                aliases.append(f"{legacy}_{_slug(line.label)}")
            base_eps = base_row.eps.get(basis) if base_row else None
            new_eps = row.eps.get(basis)
            fair_value = (
                new_eps * multiple_mid
                if new_eps is not None and multiple_mid
                else _midpoint(value)
            )
            reported_eps = new_eps if eps_verified else None
            reported_fair = fair_value if (eps_verified and pe_verified) else None
            net_income_impact = _delta(
                base_row.net_profit if base_row else None, row.net_profit
            )
            item = Sensitivity(
                    sensitivity_id=sensitivity_id,
                    driver=display_driver,
                    driver_id=line.driver_id or value_id,
                    economic_driver_id=line.economic_driver_id or economic_id,
                    shocked_input=shocked,
                    model_field=f"{bridge.metric} bridge {bridge.target_period}: {line.label}",
                    base_assumption=line.value,
                    alternative_assumption=line.alternative,
                    revenue_impact=_delta(base_row.revenue if base_row else None, row.revenue),
                    operating_profit_impact=_delta(
                        base_row.operating_profit if base_row else None, row.operating_profit
                    ),
                    eps_impact=_delta(base_eps, reported_eps) if eps_verified else None,
                    fair_value_impact=(
                        fair_value - base_fair if reported_fair is not None else None
                    ),
                    expected_return_impact=(
                        (fair_value - base_fair) / base_price
                        if reported_fair is not None and base_price and base_price > 0
                        else None
                    ),
                    pretax_profit_impact=_delta(
                        base_row.ordinary_profit if base_row else None, row.ordinary_profit
                    ),
                    net_income_impact=net_income_impact,
                    # D&A and working capital are unchanged by the shock, so the
                    # cash-flow move equals the net-income move.
                    cash_flow_impact=net_income_impact,
                    base_revenue=base_row.revenue if base_row else None,
                    base_operating_profit=base_row.operating_profit if base_row else None,
                    base_net_income=base_row.net_profit if base_row else None,
                    base_eps=base_eps,
                    base_fair_value=base_fair,
                    base_expected_return=(
                        (base_fair / base_price - 1) if base_price and base_fair else None
                    ),
                    propagation_path=_propagation_path(bridge.metric),
                    evidence_refs=[c.document_id for c in line.cite],
                    valuation_method=(
                        "pe" if (eps_verified and pe_verified) else "unavailable"
                    ),
                    verification_status=(
                        "VERIFIED" if (eps_verified and pe_verified) else "SUPPRESSED"
                    ),
                    bridge_id=bridge_id,
                    model_field_id=model_field_id,
                    metric=bridge.metric,
                    target_period=bridge.target_period,
                    link_key=_driver_link_key(line),
                    controlling_share=(
                        abs(float(line.value or 0))
                        / max(
                            1.0,
                            sum(abs(float(getattr(candidate, "value", 0) or 0))
                                for candidate in bridge.lines),
                        )
                    ),
                    aliases=[alias for alias in aliases if alias and alias != sensitivity_id],
                )
            failure = _propagation_failure(item, bridge.metric, line)
            if failure:
                # Keep the row so the driver stays visible, but its zero is
                # not a result: mark it unverified and render it unavailable.
                item.verification_status = "UNVERIFIED"
                item.valuation_method = "unavailable"
                gaps.append(
                    f"SENSITIVITY_PROPAGATION_FAILED: {line.driver or line.label}: the "
                    f"shock produced no {failure} effect"
                )
            results.append(item)
    # A revenue line and an operating-profit line can state the same economic
    # driver (price/mix, volume) on two statements. Run one shock, publish the
    # more direct OP representation, and keep the revenue id as an alias.
    linked_components: set[str] = set()
    operating_by_link = {
        (item.target_period, item.link_key): item
        for item in results
        if item.metric == "operating_profit" and item.link_key
    }
    for item in results:
        if item.metric != "revenue" or not item.link_key:
            continue
        operating_item = operating_by_link.get((item.target_period, item.link_key))
        if operating_item is None:
            continue
        item.linked_to = operating_item.sensitivity_id
        item.duplicate_of = operating_item.sensitivity_id
        item.verification_status = "LINKED_COMPONENT"
        if item.sensitivity_id not in operating_item.aliases:
            operating_item.aliases.append(item.sensitivity_id)
        linked_components.add(item.sensitivity_id)

    # A changed assumption whose outputs are all zero is not a sensitivity: it is
    # a broken propagation. Record it as a gap so the driver cannot look harmless.
    surviving: list[Sensitivity] = []
    for item in results:
        if item.sensitivity_id in linked_components:
            continue
        if item.verification_status == "UNVERIFIED" or has_effect(item):
            surviving.append(item)
        else:
            gaps.append(
                f"SENSITIVITY_PROPAGATION_FAILED: {item.driver}: the shock produced no "
                "revenue, profit, EPS or fair-value change"
            )
    # 1. Controlling candidates: a rule on the unshocked bridge-line share,
    # fixed before verification. The magnitude top-N remains only the fallback
    # for a synthetic spec with no bridge shares.
    ordered = mark_controlling_by_share(
        surviving, top, valuation_period=base_valuation.period
    )
    # 2. Display order: decision-eligible first, then magnitude, stable ties.
    published = sorted(
        ordered,
        key=lambda item: (
            not item.decision_eligible,
            -abs(item.fair_value_impact or 0),
            item.sensitivity_id,
        ),
    )
    # A canonical verified result suppresses a stale failure recorded under one
    # of its aliases; the same driver may not be both verified and failed.
    gaps = filter_gaps(spec, published, gaps)
    return published, gaps


def _controlling_threshold() -> float:
    """The bridge-line share at which a driver is controlling evidence.

    Config-driven: no ticker or sector branch. A line below the threshold is a
    ranked sensitivity, not a controlling input.
    """
    try:
        from tradingagents.dataflows.config import get_config

        value = (get_config() or {}).get("sensitivity_controlling_share_threshold", 0.25)
        return max(0.0, min(1.0, float(value)))
    except Exception:  # noqa: BLE001 - a missing config uses the universal default
        return 0.25


def mark_controlling_by_share(
    items: list[Sensitivity], top: int, threshold: float | None = None,
    valuation_period: str = "",
) -> list[Sensitivity]:
    """Flag the rule-based controlling set, independent of the shocked impact.

    A driver is controlling when its unshocked bridge line carries at least
    ``threshold`` of its target-period bridge. The magnitude top-N is retained
    as a fallback only when no line share is available (synthetic specs).
    """
    cut = _controlling_threshold() if threshold is None else threshold
    ordered = sorted(
        items,
        key=lambda item: (-abs(item.fair_value_impact or 0), item.sensitivity_id),
    )
    top_n = max(1, top)
    for position, item in enumerate(ordered):
        # A high-share row that failed propagation is still controlling only
        # when it is also in the magnitude top-N. Otherwise it is a published
        # qualification, not a reason to withhold the validated decision.
        share_based = item.controlling_share >= cut
        top_row = position < top_n
        # A later-period bridge does not feed the valuation period's EPS; a
        # failed row there is a qualification unless it is a magnitude top-N.
        same_period = (
            not valuation_period
            or not item.target_period
            or item.target_period == valuation_period
        )
        item.controlling_candidate = bool(
            share_based and (item.decision_eligible or top_row or same_period)
        )
        if item.controlling_candidate:
            item.controlling_reason = (
                f"bridge line share {item.controlling_share:.0%} >= {cut:.0%}"
                + ("" if item.decision_eligible else f"; magnitude top-{top_n}")
            )
    if not any(item.controlling_candidate for item in ordered):
        for item in ordered[:top_n]:
            item.controlling_candidate = True
            item.controlling_reason = f"magnitude top-{top_n} fallback"
    return ordered


def mark_controlling(items: list[Sensitivity], top: int) -> list[Sensitivity]:
    """Flag the magnitude top-N before any verification-aware reordering.

    A failed row keeps its candidacy: replacing it with the next verified row
    would hide that the intended controlling evidence is incomplete.
    """
    ordered = sorted(
        items,
        key=lambda item: (-abs(item.fair_value_impact or 0), item.sensitivity_id),
    )
    for position, item in enumerate(ordered):
        item.controlling_candidate = position < top
    return ordered


def alias_map(items: list[Sensitivity]) -> dict[str, str]:
    """Legacy id → canonical id, for reviews written before the key change.

    An alias that would map to more than one item is dropped rather than
    guessed: two different assumptions sharing a display slug is exactly the
    ambiguity that made the old ids unstable.
    """
    counts: dict[str, list[str]] = {}
    for item in items:
        for alias in item.aliases:
            counts.setdefault(alias, []).append(item.sensitivity_id)
    return {
        alias: ids[0] for alias, ids in counts.items()
        if len(set(ids)) == 1 and alias not in {item.sensitivity_id for item in items}
    }


def canonical_id(value: str, items: list[Sensitivity]) -> str:
    """The canonical id for a cited value; raises when it names nothing ranked.

    A legacy alias resolves to its canonical id — the caller records the
    canonical value, so an alias never becomes a second sensitivity.
    """
    value = str(value or "").strip()
    for item in items:
        if value == item.sensitivity_id:
            return value
    mapping = alias_map(items)
    if value in mapping:
        return mapping[value]
    raise SensitivityError(
        f"SENSITIVITY_FIELD_NOT_FOUND: {value!r} names no ranked sensitivity",
        value=value,
    )


def render(items: list[Sensitivity]) -> str:
    """A compact ranked table for the package and the reviewer."""
    if not items:
        return ""
    lines = [
        "Ranked sensitivities (verified model, largest fair-value impact first):",
        "| ID | Driver | Base | Alternative | Δ revenue | Δ operating profit | "
        "Δ net profit | Δ EPS | Δ fair value | Status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for item in items:
        if not item.decision_eligible:
            lines.append(
                f"| {item.sensitivity_id} | {item.driver} | {_fmt(item.base_assumption)} | "
                f"{_fmt(item.alternative_assumption)} | unavailable | unavailable | "
                f"unavailable | unavailable | unavailable | {item.verification_status} |"
            )
            continue
        lines.append(
            f"| {item.sensitivity_id} | {item.driver} | {_fmt(item.base_assumption)} | "
            f"{_fmt(item.alternative_assumption)} | {_fmt(item.revenue_impact)} | "
            f"{_fmt(item.operating_profit_impact)} | {_fmt(item.net_income_impact)} | "
            f"{_fmt(item.eps_impact)} | {_fmt(item.fair_value_impact)} | VERIFIED |"
        )
    lines.append(
        "These are the model's own assumptions shocked one at a time. A driver with no "
        "explicit assumption in the model has no sensitivity, and is reported as a "
        "research gap rather than estimated."
    )
    return "\n".join(lines)


def _delta(before: float | None, after: float | None) -> float | None:
    # Keep full precision: a display-rounded zero is not evidence that the
    # shock failed to propagate.
    if before is None or after is None:
        return None
    return after - before


def _fmt(value: float | None) -> str:
    return rounding.fmt(value)
