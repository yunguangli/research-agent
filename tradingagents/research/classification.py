"""Immutable provenance for controlling financial values.

The LLM may write prose, but it may not change what a value *is*. A number is
company guidance only when the spec carries a source reference saying so; a
"consensus" is a consensus only when the contributor count or the provider says
so. Everything else is a derived estimate or a single external estimate, and
the renderer — not the model — chooses the words.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import contracts, values

COMPANY_ACTUAL = "COMPANY_ACTUAL"
COMPANY_GUIDANCE = "COMPANY_GUIDANCE"
DERIVED_ESTIMATE = "DERIVED_ESTIMATE"
AGENT_FORECAST = "AGENT_FORECAST"
EXTERNAL_ESTIMATE = "EXTERNAL_ESTIMATE"

# The full immutable label vocabulary. A model may describe a figure, but it may
# not relabel what the figure *is*; these are the only labels the renderer emits.
REPORTED_ACTUAL = contracts.REPORTED_ACTUAL
MANAGEMENT_COMMENTARY = contracts.MANAGEMENT_COMMENTARY
CONSENSUS = contracts.CONSENSUS
SINGLE_BROKER_ESTIMATE = contracts.SINGLE_BROKER_ESTIMATE
SCENARIO_ASSUMPTION = contracts.SCENARIO_ASSUMPTION
IMMUTABLE_LABELS = contracts.IMMUTABLE_KINDS

REPORTED_9M_PLUS_OUTLOOK = "REPORTED_RESULTS_PLUS_MANAGEMENT_OUTLOOK"

# Fallback only: the authoritative rule is the packaged, config-driven one.
RECOGNISED_CONSENSUS_PROVIDERS = frozenset(
    {"bloomberg", "factset", "lseg", "visible alpha", "refinitiv", "i/b/e/s"}
)


def _consensus_rules() -> tuple[int, set[str]]:
    """Configurable contributor-count / provider rule; never a hardcoded count."""
    try:
        from tradingagents.dataflows.config import get_config

        config = get_config()
        minimum = max(1, int(config.get("consensus_min_contributors", 3)))
        providers = {
            str(item).strip().lower()
            for item in (config.get("consensus_providers") or [])
            if str(item).strip()
        }
        return minimum, providers or set(RECOGNISED_CONSENSUS_PROVIDERS)
    except (ImportError, TypeError, ValueError):
        return 3, set(RECOGNISED_CONSENSUS_PROVIDERS)

_METRICS = ("revenue", "operating_profit", "net_profit", "ordinary_profit")


@dataclass(frozen=True)
class ValueProvenance:
    """One controlling value, with a classification the model cannot override."""

    metric: str
    period: str
    value: float
    unit: str
    data_status: str
    source_type: str
    is_company_guidance: bool
    source_reference: str | None

    @property
    def immutable(self) -> bool:
        return self.data_status in (COMPANY_ACTUAL, COMPANY_GUIDANCE)


@dataclass(frozen=True)
class EstimateProvenance:
    """Whether an external estimate is a consensus or one broker's view."""

    source: str
    estimate_type: str
    contributor_count: int
    consensus_provider: str | None
    is_consensus: bool
    as_of: str

    @property
    def label(self) -> str:
        if self.is_consensus:
            provider = self.consensus_provider or f"{self.contributor_count} contributors"
            return f"Consensus estimate ({provider})"
        return f"Selected broker estimate ({self.source}{', ' + self.as_of if self.as_of else ''})"


def classify_spec(spec) -> tuple[list[ValueProvenance], EstimateProvenance | None]:
    """Read the explicit classifications from the spec, falling back safely.

    A guidance row without a source reference is *derived*, not company-issued:
    the old rule classified by section, which labelled derived 9M+Q4 values as
    guidance. Missing metadata is never a licence to assert a stronger status.
    """
    rows: list[ValueProvenance] = []
    guidance_meta = getattr(spec, "guidance_meta", None) or {}

    for financials in (getattr(spec, "actuals", None) or {}).values():
        for metric in _METRICS:
            raw = financials.get(metric) if hasattr(financials, "get") else None
            if raw is not None:
                rows.append(ValueProvenance(
                    metric, "", float(raw), spec.unit, COMPANY_ACTUAL,
                    COMPANY_ACTUAL, False, "reported annual statement",
                ))

    for period, financials in (getattr(spec, "guidance", None) or {}).items():
        meta = guidance_meta.get(period) or {}
        reference = str(meta.get("source_reference") or "").strip() or None
        asserted = bool(meta.get("is_company_guidance", False))
        is_guidance = bool(reference) and asserted
        status = COMPANY_GUIDANCE if is_guidance else DERIVED_ESTIMATE
        for metric in _METRICS:
            raw = financials.get(metric) if hasattr(financials, "get") else None
            if raw is not None:
                rows.append(ValueProvenance(
                    metric, str(period), float(raw), spec.unit, status,
                    str(meta.get("source_type") or REPORTED_9M_PLUS_OUTLOOK),
                    is_guidance, reference,
                ))

    for period, financials in (getattr(spec, "forecast", None) or {}).items():
        for metric in _METRICS:
            raw = financials.get(metric) if hasattr(financials, "get") else None
            if raw is not None:
                rows.append(ValueProvenance(
                    metric, str(period), float(raw), spec.unit, AGENT_FORECAST,
                    AGENT_FORECAST, False, None,
                ))

    consensus = getattr(spec, "consensus", None)
    estimate = None
    if consensus is not None:
        count = int(getattr(consensus, "contributor_count", 1) or 1)
        provider = (getattr(consensus, "consensus_provider", "") or "").strip() or None
        minimum, providers = _consensus_rules()
        is_consensus = count >= minimum or bool(
            provider and provider.lower() in providers
        )
        estimate = EstimateProvenance(
            source=str(getattr(consensus, "source", "") or ""),
            estimate_type="CONSENSUS" if is_consensus else "SINGLE_BROKER_ESTIMATE",
            contributor_count=count,
            consensus_provider=provider,
            is_consensus=is_consensus,
            as_of=str(getattr(consensus, "as_of", "") or ""),
        )
        for period, row in (getattr(consensus, "periods", None) or {}).items():
            for metric, raw in (row or {}).items():
                if raw is None:
                    continue
                rows.append(ValueProvenance(
                    str(metric), str(period), float(raw), spec.unit, EXTERNAL_ESTIMATE,
                    estimate.estimate_type, False, estimate.source,
                ))
    return rows, estimate


def attach_guidance_sources(spec, guidance_facts: dict, document_id: str) -> int:
    """Mark a guided row as company guidance only when the filing states it.

    Deterministic: the model cannot assert ``is_company_guidance``. A row is
    classified as disclosed guidance only when a parsed filing has the same
    period and matching figures; everything else stays a derived estimate.
    """
    meta = dict(getattr(spec, "guidance_meta", None) or {})
    for label, financials in (getattr(spec, "guidance", None) or {}).items():
        reported = guidance_facts.get(label)
        if reported is None:
            continue
        matched = False
        for metric in _METRICS:
            shown = financials.get(metric) if hasattr(financials, "get") else None
            sourced = reported.get(metric) if hasattr(reported, "get") else None
            if shown is None or sourced is None:
                continue
            matched = abs(float(shown) - float(sourced)) <= max(1e-6, abs(float(sourced)) * 0.001)
            break
        if matched and document_id:
            meta[label] = {
                "source_reference": document_id,
                "is_company_guidance": True,
                "source_type": "COMPANY_DISCLOSED_GUIDANCE",
            }
    spec.guidance_meta = meta
    return len(meta)


def _period_text(rows: list[ValueProvenance], status: str) -> str:
    periods = sorted({row.period for row in rows if row.data_status == status and row.period})
    return ", ".join(periods) or "the guided period"


def guidance_label(spec) -> str:
    """The heading for the guidance block: derived estimates are not guidance."""
    rows, _ = classify_spec(spec)
    derived = [row for row in rows if row.data_status == DERIVED_ESTIMATE]
    if derived:
        return (
            "Derived estimates based on reported results and management outlook "
            "versus the model (not company guidance — reference only):"
        )
    return (
        "Management guidance versus the model (guidance is management's number, kept "
        "for reference — the model forecasts independently):"
    )


def consensus_label(spec) -> str:
    """The heading for the external-estimate table."""
    _, estimate = classify_spec(spec)
    return estimate.label if estimate else "External analyst estimate"


def benchmark_statement(spec) -> str:
    """The visible statement about what the benchmark actually is."""
    rows, estimate = classify_spec(spec)
    parts: list[str] = []
    if any(row.data_status == COMPANY_GUIDANCE for row in rows):
        periods = _period_text(rows, COMPANY_GUIDANCE)
        parts.append(f"company-issued guidance ({COMPANY_GUIDANCE}) for {periods}.")
    if any(row.data_status == DERIVED_ESTIMATE for row in rows):
        periods = _period_text(rows, DERIVED_ESTIMATE)
        parts.append(
            f"Derived {periods} estimate based on reported results and management "
            f"outlook ({DERIVED_ESTIMATE}); not company guidance."
        )
    if any(row.data_status == AGENT_FORECAST for row in rows):
        parts.append(
            f"Internally modelled forecast ({AGENT_FORECAST}), not company guidance."
        )
    if not parts:
        parts.append("Benchmark: not established; no guidance or model forecast is present.")
    if estimate is not None:
        parts.append(
            f"{estimate.label} is an external estimate ({EXTERNAL_ESTIMATE}), "
            "not company guidance."
        )
    quarterly_plan = getattr(spec, "quarterly_plan", None)
    if quarterly_plan:
        parts.append("The quarterly allocation is internally modelled, not company guidance.")
    return " ".join(parts)


def validate_controlled_labels(text: str, spec) -> list[str]:
    """Forbid controlled phrases that the classifications do not support.

    Scoped to machine-rendered sections (the research package and the header).
    Free narrative may still use the word "consensus" colloquially; what it may
    not do is present the *generated* benchmark as company-issued guidance or
    the generated external table as a market consensus.
    """
    rows, estimate = classify_spec(spec)
    has_guidance = any(row.data_status == COMPANY_GUIDANCE for row in rows)
    reasons: list[str] = []
    if not has_guidance and re.search(r"company-issued guidance", str(text or ""), re.I):
        reasons.append("LABEL: company-issued guidance asserted without a cited guidance source")
    if not has_guidance and re.search(r"Management guidance versus the model", str(text or "")):
        reasons.append("LABEL: derived estimates are headed as management guidance")
    if (estimate is not None and not estimate.is_consensus
            and re.search(r"External consensus|market consensus", str(text or ""), re.I)):
        reasons.append("LABEL: a single broker estimate is described as consensus")
    return reasons


def _metric_value(record, metric: str):
    """One metric from a Financials row or a plain dict."""
    if record is None:
        return None
    if isinstance(record, dict):
        return record.get(metric)
    getter = getattr(record, "get", None)
    if callable(getter):
        return getter(metric)
    return getattr(record, metric, None)


def validate_source_actuals(spec) -> list[str]:
    """A displayed 'actual' must reconcile with the locked source layer."""
    source_actuals = getattr(spec, "source_actuals", None) or {}
    quarterly = getattr(spec, "quarterly", None) or {}
    reasons: list[str] = []
    for period, source in source_actuals.items():
        if period not in quarterly or source is None:
            continue
        displayed = quarterly[period]
        for metric in _METRICS:
            shown = _metric_value(displayed, metric)
            stated = _metric_value(source, metric)
            if shown is None or stated is None:
                continue
            if not values.within_rounding_tolerance(float(shown), float(stated)):
                reasons.append(
                    f"ACTUAL: {period} {metric} displays {float(shown):g} against "
                    f"source {float(stated):g}; the displayed value is not a "
                    "rounding of it"
                )
    return reasons
