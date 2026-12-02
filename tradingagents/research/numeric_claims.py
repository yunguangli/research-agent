"""A registry of the figures that are allowed to be *checked*.

The number audit must not infer the provenance of every number in prose: a
sentence mixes the model's figures, a vendor's snapshot, a computed ratio and a
label, and guessing which is which produced more false findings than real ones.

Only these figures are registered, and therefore only these may be checked:

* ``[[...]]``-marked model figures (the agent explicitly claimed them as the
  model's);
* controlling drivers (named bridge/sensitivity assumptions);
* valuation inputs (price, multiples, share bases, net-debt components);
* decision-critical outputs (the controlling fair value and expected return).

Each registered figure preserves source/formula lineage, period, unit, currency
and status. Unmarked prose is deliberately out of scope. The rules are universal:
no company, ticker, currency, product or threshold is named here.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from . import contracts

# The agent's own marks: [[229.5]] and [[computed: 130 = 13/10*100]].
_MARK = re.compile(r"\[\[([^\]]+)\]\]")
_LEADING_NUMBER = re.compile(r"^\s*(computed\s*:\s*)?(-?\d[\d,]*(?:\.\d+)?)")
_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")

_METRICS = ("revenue", "operating_profit", "ordinary_profit", "net_profit", "eps")

# Decision-critical state fields. Their lineage comes from the structured
# authority fields beside them, never from prose.
_DECISION_FIELDS = (
    "research_price",
    "controlling_fair_value_low",
    "controlling_fair_value_base",
    "controlling_fair_value_high",
)


def mark_numbers(text: str) -> list[float]:
    """Numbers the agent explicitly marked as the model's; unmarked prose is ignored."""
    values: list[float] = []
    for match in _MARK.finditer(str(text or "")):
        inner = match.group(1)
        number = _LEADING_NUMBER.match(inner)
        if number:
            try:
                values.append(float(number.group(2).replace(",", "")))
            except ValueError:
                continue
    return values


def unmarked_numbers(text: str) -> list[float]:
    """Every number in prose, including unmarked ones (for the 'never checked' test)."""
    return [
        float(match.group(0).replace(",", ""))
        for match in _NUMBER.finditer(str(text or ""))
    ]


def _figure(value, kind, period, unit, currency, status, source_ref="", formula=""):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return contracts.RegisteredFigure(
        value=number,
        kind=kind,
        period=str(period or ""),
        unit=str(unit or ""),
        currency=str(currency or ""),
        status=str(status or ""),
        source_ref=str(source_ref or ""),
        formula=str(formula or ""),
    )


@dataclass
class NumericClaimRegistry:
    """The complete set of figures a deterministic check may examine."""

    figures: list[contracts.RegisteredFigure] = field(default_factory=list)

    def values(self) -> list[float]:
        return [figure.value for figure in self.figures]

    def has(self, value: float, tolerance: float = 0.005) -> bool:
        return any(
            abs(value - candidate) <= max(1e-6, abs(candidate) * tolerance)
            for candidate in self.values()
        )

    def mark_findings(self, *texts: str) -> list[str]:
        """Only marked figures are checked; a mark with no registry entry is a defect."""
        reasons: list[str] = []
        for text in texts:
            for value in mark_numbers(text):
                if not self.has(value):
                    reasons.append(
                        f"CLAIM: the model figure {value:g} is marked as the model's "
                        "but is not registered with source or formula lineage"
                    )
        return list(dict.fromkeys(reasons))

    def lineage_gaps(self) -> list[dict]:
        """Registered controlling/valuation/decision figures with no lineage (advisory)."""
        return [
            figure.to_dict()
            for figure in self.figures
            if figure.kind in contracts.LINEAGE_REQUIRED_KINDS
            and not figure.lineage_complete
        ]

    def render(self) -> str:
        """A clean summary for the number audit: counts, never 'problems' when clean."""
        if not self.figures:
            return "No figures were registered in this run."
        kinds = sorted({figure.kind for figure in self.figures})
        gaps = len(self.lineage_gaps())
        parts = [
            f"{len(self.figures)} registered figure(s) "
            f"({', '.join(kinds)}). Only these figures are checked.",
        ]
        if gaps:
            parts.append(f"{gaps} registered figure(s) carry no source or formula lineage.")
        else:
            parts.append("Every controlling, valuation and decision figure carries lineage.")
        return " ".join(parts)

    def to_dict(self) -> dict:
        return {
            "figures": [figure.to_dict() for figure in self.figures],
            "lineage_gaps": self.lineage_gaps(),
            "summary": self.render(),
        }


def _spec_figures(spec, state: dict) -> list[contracts.RegisteredFigure]:
    if spec is None:
        return []
    figures: list[contracts.RegisteredFigure] = []
    currency = str(getattr(spec, "currency", "") or "")
    unit = str(getattr(spec, "unit", "") or "")

    def add(value, kind, period, status, source_ref="", formula="", value_unit=""):
        item = _figure(value, kind, period, value_unit or unit, currency, status,
                       source_ref=source_ref, formula=formula)
        if item is not None:
            figures.append(item)

    # Reported actuals and source actuals are immutable, primary-sourced figures.
    for label, financials in (getattr(spec, "actuals", None) or {}).items():
        for metric in _METRICS:
            value = financials.get(metric) if hasattr(financials, "get") else None
            if value is not None:
                add(value, contracts.CLAIM_CONTROLLING_DRIVER, label,
                    contracts.REPORTED_ACTUAL, source_ref="reported annual statement")
    for label, row in (getattr(spec, "source_actuals", None) or {}).items():
        for metric in _METRICS:
            value = row.get(metric) if hasattr(row, "get") else None
            if value is not None:
                add(value, contracts.CLAIM_CONTROLLING_DRIVER, label,
                    contracts.REPORTED_ACTUAL, source_ref="locked source-actual layer")
    for label, financials in (getattr(spec, "quarterly", None) or {}).items():
        for metric in _METRICS:
            value = financials.get(metric) if hasattr(financials, "get") else None
            if value is not None:
                add(value, contracts.CLAIM_CONTROLLING_DRIVER, label,
                    contracts.REPORTED_ACTUAL, source_ref="reported quarterly statement")

    # Guidance is company-issued only with a cited filing; otherwise derived.
    guidance_meta = getattr(spec, "guidance_meta", None) or {}
    for label, financials in (getattr(spec, "guidance", None) or {}).items():
        meta = guidance_meta.get(label) or {}
        cited = str(meta.get("source_reference") or "").strip()
        status = (
            contracts.COMPANY_GUIDANCE
            if cited and meta.get("is_company_guidance")
            else contracts.DERIVED_ESTIMATE
        )
        for metric in _METRICS:
            value = financials.get(metric) if hasattr(financials, "get") else None
            if value is not None:
                add(value, contracts.CLAIM_CONTROLLING_DRIVER, label, status,
                    source_ref=cited, formula="reported results plus outlook")
    for label, financials in (getattr(spec, "forecast", None) or {}).items():
        for metric in _METRICS:
            value = financials.get(metric) if hasattr(financials, "get") else None
            if value is not None:
                add(value, contracts.CLAIM_CONTROLLING_DRIVER, label,
                    contracts.SCENARIO_ASSUMPTION, formula="model forecast")

    # Consensus / single-broker estimates are classified by the config rule.
    consensus = getattr(spec, "consensus", None)
    if consensus is not None:
        for label, row in (getattr(consensus, "periods", None) or {}).items():
            for _metric, value in (row or {}).items():
                if value is not None:
                    add(value, contracts.CLAIM_CONTROLLING_DRIVER, label,
                        _consensus_status(consensus, state),
                        source_ref=str(getattr(consensus, "source", "") or ""))

    # Named bridge drivers are controlling assumptions with a formula lineage.
    for bridge in getattr(spec, "bridges", None) or []:
        base_period = getattr(bridge, "base_period", "")
        for line in getattr(bridge, "lines", None) or []:
            value = getattr(line, "value", None)
            driver = getattr(line, "economic_driver_id", "") or getattr(line, "driver", "")
            if value is None or not driver:
                continue
            add(value, contracts.CLAIM_CONTROLLING_DRIVER, base_period,
                contracts.SCENARIO_ASSUMPTION, formula=str(getattr(line, "formula", "") or ""),
                source_ref=str(driver))

    # Valuation inputs: price, multiples, share bases, net-debt components.
    valuation = getattr(spec, "valuation", None)
    if valuation is not None:
        add(getattr(valuation, "price", None), contracts.CLAIM_VALUATION_INPUT, "",
            contracts.REPORTED_ACTUAL,
            source_ref=str(getattr(valuation, "price_source", "") or "")
            or str(state.get("price_source") or ""),
            value_unit="per_share")
        for key in ("fair_value_multiple_low", "fair_value_multiple_high",
                    "ev_ebitda_multiple"):
            add(getattr(valuation, key, None), contracts.CLAIM_VALUATION_INPUT, "",
                contracts.SCENARIO_ASSUMPTION,
                source_ref=str(getattr(valuation, "controlling_valuation_method", "") or ""),
                formula="valuation multiple assumption")
        for base in getattr(spec, "share_bases", None) or []:
            add(getattr(base, "shares_m", None), contracts.CLAIM_VALUATION_INPUT, "",
                contracts.REPORTED_ACTUAL, source_ref=str(getattr(base, "name", "") or ""))
    debt = getattr(spec, "net_debt", None)
    if debt is not None:
        for key in ("gross_debt", "cash_and_equivalents", "lease_liabilities",
                    "minority_interest", "reported_net_debt"):
            add(getattr(debt, key, None), contracts.CLAIM_VALUATION_INPUT, "",
                contracts.REPORTED_ACTUAL, source_ref="balance-sheet components")
    return figures


def _consensus_status(consensus, state: dict) -> str:
    """Configurable contributor-count / provider rule; never a hardcoded list."""
    from tradingagents.dataflows.config import get_config

    config = get_config()
    try:
        minimum = int(config.get("consensus_min_contributors", 3))
    except (TypeError, ValueError):
        minimum = 3
    providers = {
        str(item).strip().lower()
        for item in (config.get("consensus_providers") or [])
    }
    count = int(getattr(consensus, "contributor_count", 1) or 1)
    provider = str(getattr(consensus, "consensus_provider", "") or "").strip().lower()
    if count >= minimum or (provider and provider in providers):
        return contracts.CONSENSUS
    return contracts.SINGLE_BROKER_ESTIMATE


def _decision_figures(state: dict) -> list[contracts.RegisteredFigure]:
    figures: list[contracts.RegisteredFigure] = []
    price_source = str(state.get("price_source") or "").strip()
    method = str(
        state.get("controlling_valuation_method")
        or state.get("controlling_fair_value_method") or ""
    ).strip()
    try:
        registry = json.loads(str(state.get("valuation_registry") or "[]"))
    except (TypeError, ValueError):
        registry = []
    method_ref = method or (
        registry[0].get("name", "") if registry and isinstance(registry[0], dict) else ""
    )
    for key in _DECISION_FIELDS:
        value = state.get(key)
        if value is None:
            continue
        source_ref = price_source if key == "research_price" else str(method_ref)
        item = _figure(
            value, contracts.CLAIM_DECISION_CRITICAL,
            str(state.get("trade_date") or ""), "per_share",
            str(state.get("currency") or ""), contracts.DERIVED_ESTIMATE,
            source_ref=source_ref, formula="controlling valuation" if key != "research_price" else "",
        )
        if item is not None:
            figures.append(item)
    return figures


def build(state: dict, spec=None) -> NumericClaimRegistry:
    """Register exactly the four in-scope categories; never all prose numbers."""
    figures = _spec_figures(spec, state) + _decision_figures(state)
    return NumericClaimRegistry(figures=figures)


def validate_marks(state: dict, spec=None) -> list[str]:
    """Publication check: a marked model figure must be registered.

    Scoped to the decision surfaces where a marked figure would otherwise be
    published unchallenged. Unmarked prose is never scanned.
    """
    registry = build(state, spec)
    return registry.mark_findings(
        str(state.get("final_trade_decision") or ""),
        str(state.get("investment_plan") or ""),
    )


__all__ = [
    "NumericClaimRegistry",
    "build",
    "mark_numbers",
    "unmarked_numbers",
    "validate_marks",
]
