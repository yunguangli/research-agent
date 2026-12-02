"""Shared, immutable schemas for deterministic validation.

Every module that classifies a figure, reconciles a bridge, validates a price or
audits a claim speaks the same vocabulary. The records are frozen: an LLM may
write prose about a number, but it cannot change what the number *is*. Nothing
here names a company, ticker, product, currency, exchange, fiscal month or
threshold — those live in the spec or in ``tradingagents/config/*.json``.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Source classification (immutable labels) ------------------------------
REPORTED_ACTUAL = "REPORTED_ACTUAL"
COMPANY_GUIDANCE = "COMPANY_GUIDANCE"
MANAGEMENT_COMMENTARY = "MANAGEMENT_COMMENTARY"
CONSENSUS = "CONSENSUS"
SINGLE_BROKER_ESTIMATE = "SINGLE_BROKER_ESTIMATE"
DERIVED_ESTIMATE = "DERIVED_ESTIMATE"
SCENARIO_ASSUMPTION = "SCENARIO_ASSUMPTION"
EXTERNAL_ESTIMATE = "EXTERNAL_ESTIMATE"

SOURCE_KINDS = (
    REPORTED_ACTUAL,
    COMPANY_GUIDANCE,
    MANAGEMENT_COMMENTARY,
    CONSENSUS,
    SINGLE_BROKER_ESTIMATE,
    DERIVED_ESTIMATE,
    SCENARIO_ASSUMPTION,
    EXTERNAL_ESTIMATE,
)

# A label the model may not relabel by prose. Derived estimates and scenario
# assumptions are explicitly *not* company-issued facts.
IMMUTABLE_KINDS = frozenset(
    {REPORTED_ACTUAL, COMPANY_GUIDANCE, CONSENSUS, SINGLE_BROKER_ESTIMATE}
)
GUIDANCE_KINDS = frozenset({COMPANY_GUIDANCE})
DERIVED_KINDS = frozenset({DERIVED_ESTIMATE, SCENARIO_ASSUMPTION})

# --- Fiscal period kinds ---------------------------------------------------
STANDALONE_QUARTER = "STANDALONE_QUARTER"
YTD = "YTD"
HALF = "HALF"
FULL_YEAR = "FULL_YEAR"
LTM = "LTM"

PERIOD_KINDS = (STANDALONE_QUARTER, YTD, HALF, FULL_YEAR, LTM)

# --- Structured bridge base ------------------------------------------------
# The base of a bridge is a structured field, never parsed from narrative.
BASE_SOURCE_ACTUAL = "SOURCE_ACTUAL"
BASE_LATEST_QUARTER_RUN_RATE = "LATEST_QUARTER_RUN_RATE"
BASE_LTM = "LTM"
BASE_MANAGEMENT_GUIDANCE = "MANAGEMENT_GUIDANCE"
BASE_MODEL_FORECAST = "MODEL_FORECAST"

BRIDGE_BASE_KINDS = (
    BASE_SOURCE_ACTUAL,
    BASE_LATEST_QUARTER_RUN_RATE,
    BASE_LTM,
    BASE_MANAGEMENT_GUIDANCE,
    BASE_MODEL_FORECAST,
)

# Which spec block each base kind is reconciled against. This is the whole
# mapping: no ticker, product or fiscal-month branch is involved.
_BASE_BLOCK = {
    BASE_SOURCE_ACTUAL: "actuals",
    BASE_MANAGEMENT_GUIDANCE: "guidance",
    BASE_MODEL_FORECAST: "forecast",
    BASE_LATEST_QUARTER_RUN_RATE: "quarterly",
    BASE_LTM: "quarterly",
}

# --- Price session status --------------------------------------------------
COMPLETE_OFFICIAL_CLOSE = "COMPLETE_OFFICIAL_CLOSE"
INCOMPLETE = "INCOMPLETE"
PROVISIONAL = "PROVISIONAL"
SINGLE_PRINT = "SINGLE_PRINT"

PRICE_SESSION_STATUSES = (
    COMPLETE_OFFICIAL_CLOSE, INCOMPLETE, PROVISIONAL, SINGLE_PRINT,
)

# --- Numeric claim registry ------------------------------------------------
CLAIM_MODEL_MARK = "MODEL_MARK"
CLAIM_CONTROLLING_DRIVER = "CONTROLLING_DRIVER"
CLAIM_VALUATION_INPUT = "VALUATION_INPUT"
CLAIM_DECISION_CRITICAL = "DECISION_CRITICAL"

CLAIM_KINDS = (
    CLAIM_MODEL_MARK, CLAIM_CONTROLLING_DRIVER,
    CLAIM_VALUATION_INPUT, CLAIM_DECISION_CRITICAL,
)

# Only these kinds must carry a source or formula lineage. Ordinary model marks
# are checked against the registry, not required to be primary-sourced.
LINEAGE_REQUIRED_KINDS = frozenset(
    {CLAIM_CONTROLLING_DRIVER, CLAIM_VALUATION_INPUT, CLAIM_DECISION_CRITICAL}
)

# --- Status tiers (weakest controlling check wins) -------------------------
VERIFIED = "VERIFIED"
QUALIFIED = "PASS_WITH_QUALIFICATION"
DEGRADED = "DEGRADED"
FAILED = "FAILED"
NOT_TESTED = "NOT_TESTED"

STATUS_TIERS = (VERIFIED, QUALIFIED, DEGRADED, FAILED, NOT_TESTED)


@dataclass(frozen=True)
class RegisteredFigure:
    """One registered figure with its lineage, period, unit, currency and status."""

    value: float
    kind: str
    period: str = ""
    unit: str = ""
    currency: str = ""
    status: str = ""
    source_ref: str = ""
    formula: str = ""

    @property
    def lineage_complete(self) -> bool:
        return bool(self.source_ref or self.formula)

    @property
    def immutable_label(self) -> bool:
        return self.status in IMMUTABLE_KINDS

    def to_dict(self) -> dict:
        return {
            "value": self.value,
            "kind": self.kind,
            "period": self.period,
            "unit": self.unit,
            "currency": self.currency,
            "status": self.status,
            "source_ref": self.source_ref,
            "formula": self.formula,
            "lineage_complete": self.lineage_complete,
        }


@dataclass(frozen=True)
class BenchmarkRecord:
    """A stored benchmark behind a beat/miss/upgrade/downgrade claim."""

    benchmark_type: str
    value: float
    period: str
    unit: str
    currency: str
    source_ref: str = ""
    as_of: str = ""
    contributor_count: int = 0
    is_consensus: bool = False

    @property
    def valid(self) -> bool:
        return bool(self.benchmark_type and self.source_ref and self.period)

    def to_dict(self) -> dict:
        return {
            "benchmark_type": self.benchmark_type,
            "value": self.value,
            "period": self.period,
            "unit": self.unit,
            "currency": self.currency,
            "source_ref": self.source_ref,
            "as_of": self.as_of,
            "contributor_count": self.contributor_count,
            "is_consensus": self.is_consensus,
            "valid": self.valid,
        }


__all__ = [
    "base_block",
    "BASE_LATEST_QUARTER_RUN_RATE",
    "BASE_LTM",
    "BASE_MANAGEMENT_GUIDANCE",
    "BASE_MODEL_FORECAST",
    "BASE_SOURCE_ACTUAL",
    "BRIDGE_BASE_KINDS",
    "BenchmarkRecord",
    "CLAIM_CONTROLLING_DRIVER",
    "CLAIM_DECISION_CRITICAL",
    "CLAIM_KINDS",
    "CLAIM_MODEL_MARK",
    "CLAIM_VALUATION_INPUT",
    "COMPANY_GUIDANCE",
    "COMPLETE_OFFICIAL_CLOSE",
    "CONSENSUS",
    "DEGRADED",
    "DERIVED_ESTIMATE",
    "DERIVED_KINDS",
    "EXTERNAL_ESTIMATE",
    "FAILED",
    "FULL_YEAR",
    "GUIDANCE_KINDS",
    "HALF",
    "IMMUTABLE_KINDS",
    "INCOMPLETE",
    "LINEAGE_REQUIRED_KINDS",
    "LTM",
    "MANAGEMENT_COMMENTARY",
    "NOT_TESTED",
    "PERIOD_KINDS",
    "PRICE_SESSION_STATUSES",
    "PROVISIONAL",
    "QUALIFIED",
    "REPORTED_ACTUAL",
    "RegisteredFigure",
    "SCENARIO_ASSUMPTION",
    "SINGLE_BROKER_ESTIMATE",
    "SINGLE_PRINT",
    "SOURCE_KINDS",
    "STANDALONE_QUARTER",
    "STATUS_TIERS",
    "VERIFIED",
    "YTD",
]


def base_block(kind: str) -> str:
    """The spec block a structured bridge base is reconciled against."""
    return _BASE_BLOCK.get(str(kind or ""), "")
