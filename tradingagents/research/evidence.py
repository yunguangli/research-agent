"""Evidence attributes and source classes.

A tag may carry metadata after a pipe: ``[fundamental|source_type=model_assumption]``.
The checks are deterministic: a model assumption cannot be presented as
reported, a read-through must name its comparable and limitation, an unsupported
claim cannot support an action, and "all three brokers" needs three sources.

The same module classifies the model's material inputs into five source classes
and polices how a forecast may be described. The classes are computed from the
spec's own sections, so a forecast cannot be relabelled by prose.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

COMPANY_ACTUAL = "COMPANY_ACTUAL"
COMPANY_GUIDANCE = "COMPANY_GUIDANCE"
AGENT_DERIVED = "AGENT_DERIVED"
AGENT_FORECAST = "AGENT_FORECAST"
EXTERNAL_ESTIMATE = "EXTERNAL_ESTIMATE"

SOURCE_CLASSES = (
    COMPANY_ACTUAL, COMPANY_GUIDANCE, AGENT_DERIVED, AGENT_FORECAST, EXTERNAL_ESTIMATE,
)

CLASS_LABELS = {
    COMPANY_ACTUAL: "company actual",
    COMPANY_GUIDANCE: "company-issued guidance",
    AGENT_DERIVED: "agent-derived (computed from the model)",
    AGENT_FORECAST: "agent forecast (internally modelled)",
    EXTERNAL_ESTIMATE: "external estimate",
}

_METRICS = ("revenue", "operating_profit", "ordinary_profit", "net_profit", "eps")
_GUIDANCE = re.compile(
    r"\b(?:company|management)(?:'s)?\s+(?:guidance|guided|commitments?)\b|\bguidance\b|"
    r"\bverified consensus\b|\bcompany commitments?\b|\bcommitments?\b",
    re.IGNORECASE,
)
_SOURCE_WORD = re.compile(r"guidance|guided|commitments?|verified consensus", re.IGNORECASE)
_HURDLE = re.compile(
    r"\b(?:beat|miss|upgrade|downgrade|catalyst|hurdle|clear|clears|cleared)\b", re.IGNORECASE
)
_MECHANICAL = re.compile(
    r"\bmechanically\b|\bderived directly\b|\bcalculated mechanically\b", re.IGNORECASE
)
_NEGATED = re.compile(
    r"\bno (?:company |management )?(?:guidance|commitments?)\b|\bwithout guidance\b|"
    r"issued no guidance|not (?:an? )?(?:company |management )?(?:guidance|commitments?)",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
# A figure is attributed to guidance only inside this narrow window; a number
# elsewhere in the sentence ("implies 762.1 to reach guidance of 1,375") is not
# a mislabelled guidance figure.
_RADIUS = 12

# A beat/miss claim needs a benchmark word and a comparison verb. The negation
# pattern is checked first: "a consensus beat cannot be established" is a
# disclosure, not a claim, and must not produce a finding.
_BEAT = re.compile(
    r"\b(?:beat|beats|beaten|miss|missed|misses|ahead of|behind|"
    r"exceed(?:ed|s)?|short of|upgrade(?:d|s)?|downgrade(?:d|s)?)\b",
    re.IGNORECASE,
)
_BENCHMARK_CLAIM = re.compile(
    r"\bbenchmarks?\b|\bconsensus\b|\bguidance\b|\bcompany commitments?\b",
    re.IGNORECASE,
)
_NOT_ESTABLISHED = re.compile(
    r"\b(?:cannot|can't|can not|not|no|isn't|wasn't|unable|without)\b"
    r"[^.]{0,60}\b(?:established|available|comparable|known|determined|possible)\b",
    re.IGNORECASE,
)
_PERIOD = re.compile(
    r"\b(?:FY\s?\d{1,2}/\d{4}|FY\s?\d{4}|[QH][1-4]\s?(?:FY)?\s?\d{2,4}|\d{4})\b",
    re.IGNORECASE,
)

SOURCE_TYPES = (
    "company_reported", "management_comment", "primary_calculation",
    "broker_interpretation", "model_assumption", "read_through", "unsupported",
)
_TAG = re.compile(
    r"\[(fundamental|valuation|technical|news_sentiment|portfolio_action)"
    r"((?:\|[^\]]+)?)\]",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
_BROKERS = re.compile(r"\b(three|four|3|4)\s+(?:houses|brokers?)\b", re.IGNORECASE)
_CLAIMED = {"three": 3, "3": 3, "four": 4, "4": 4}


def parse_attributes(text: str) -> list[dict[str, str]]:
    """Every tagged claim with its attributes, in order."""
    entries: list[dict[str, str]] = []
    for match in _TAG.finditer(text or ""):
        attributes = {"tag": match.group(1).lower()}
        for part in match.group(2).lstrip("|").split("|"):
            if "=" in part:
                key, _, value = part.partition("=")
                attributes[key.strip().lower()] = value.strip()
        entries.append(attributes)
    return entries


def _sentence_for(text: str, position: int) -> str:
    start = 0
    for match in _SENTENCE.finditer(text or ""):
        if match.start() > position:
            return text[start:match.start()]
        start = match.end()
    return text[start:]


@dataclass(frozen=True)
class ClassifiedValue:
    """One material model input with the source class it belongs to."""

    period: str
    metric: str
    value: float
    source_class: str
    source: str


def classify_inputs(spec) -> list[ClassifiedValue]:
    """Every material input in the spec, labelled with its source class.

    The class comes from the spec's section, never from prose: actuals are
    company actuals, the guidance block is company guidance, the forecast block
    is an agent forecast, consensus is an external estimate, and scenario values
    are agent-derived.
    """
    rows: list[ClassifiedValue] = []
    for source_class, block in (
        (COMPANY_ACTUAL, spec.actuals),
        (COMPANY_GUIDANCE, spec.guidance),
        (AGENT_FORECAST, spec.forecast),
    ):
        for label, financials in (block or {}).items():
            for metric in _METRICS:
                value = financials.get(metric) if hasattr(financials, "get") else None
                if value is not None:
                    rows.append(ClassifiedValue(label, metric, float(value), source_class,
                                                source_class.lower()))
    consensus = getattr(spec, "consensus", None)
    for label, period in ((consensus.periods if consensus else {}) or {}).items():
        for metric, value in (period or {}).items():
            if value is not None:
                rows.append(ClassifiedValue(label, metric, float(value), EXTERNAL_ESTIMATE,
                                            consensus.source or "consensus"))
    for scenario in getattr(spec, "scenarios", []) or []:
        for metric in ("eps", "multiple"):
            value = getattr(scenario, metric, None)
            if value is not None:
                rows.append(ClassifiedValue(
                    getattr(scenario, "period", ""), metric, float(value), AGENT_DERIVED,
                    f"scenario {getattr(scenario, 'name', '')}".strip(),
                ))
    return rows


def derived_guidance(spec) -> bool:
    """Whether the spec's annual guidance row was constructed from actuals + a guided quarter."""
    warnings = getattr(spec, "warnings", None) or []
    return any(
        "guidance row is derived" in str(warning).lower()
        or "did not publish an explicit" in str(warning).lower()
        for warning in warnings
    )


def guidance_records(spec) -> list[dict]:
    """Structured guidance records the model actually holds.

    A record is a figure the company itself guided, with the period and metric
    it belongs to. The annual ``guidance`` block is the primary source; when the
    builder left it empty but the quarterly block carries a guided quarter, that
    quarter is a guidance record too. The Benchmark line and every guidance
    claim are generated from this list, so an empty annual block can no longer
    read as "the company issued no guidance" while the text cites a guided
    quarter.
    """
    records: list[dict] = []
    for basis, block in (
        ("annual", getattr(spec, "guidance", None) or {}),
        ("quarterly", getattr(spec, "quarterly", None) or {}),
    ):
        for label, financials in block.items():
            for metric in _METRICS:
                value = financials.get(metric) if hasattr(financials, "get") else None
                if value is not None:
                    records.append({
                        "period": str(label),
                        "metric": metric,
                        "value": float(value),
                        "basis": basis,
                    })
    return records


def benchmark_statement(spec) -> str:
    """The visible statement of whether the benchmark is company-issued or modelled."""
    records = guidance_records(spec)
    quarterly = [row for row in records if row["basis"] == "quarterly"]
    derived = derived_guidance(spec)
    if spec.guidance and spec.forecast and derived:
        text = (
            "Benchmark: management's quarterly guidance is company-issued; the annual "
            "guidance row is a model-derived construction from reported actuals plus that "
            "guided quarter, not company-issued annual guidance. The model's forecast is an "
            "agent forecast (AGENT_FORECAST)."
        )
    elif spec.guidance and spec.forecast:
        text = (
            "Benchmark: company-issued guidance for the guided period; the model's forecast "
            "is an agent forecast (AGENT_FORECAST), not company guidance."
        )
    elif spec.guidance and derived:
        text = (
            "Benchmark: management's quarterly guidance is company-issued; the annual row "
            "is a model-derived construction, not company-issued annual guidance."
        )
    elif spec.guidance:
        text = "Benchmark: company-issued guidance (COMPANY_GUIDANCE)."
    elif quarterly and spec.forecast:
        text = (
            "Benchmark: management's quarterly guidance is company-issued for the guided "
            "quarters; no annual guidance is recorded in this model, so the annual forecast "
            "is an agent forecast (AGENT_FORECAST)."
        )
    elif quarterly:
        text = "Benchmark: management's quarterly guidance is company-issued (COMPANY_GUIDANCE)."
    elif spec.forecast:
        text = (
            "Benchmark: internally modelled forecast (AGENT_FORECAST); the company issued no "
            "guidance in this model, so the forecast is not company guidance."
        )
    else:
        text = "Benchmark: not established; no company guidance or model forecast is present."
    consensus = getattr(spec, "consensus", None)
    if consensus and consensus.periods:
        text += (
            " External consensus is an external estimate (EXTERNAL_ESTIMATE), not company "
            "guidance."
        )
    if getattr(spec, "quarterly_plan", None):
        text += (
            " The Q3/Q4 allocation is internally modelled (AGENT_FORECAST), not company "
            "guidance."
        )
    return text


def _numbers(text: str) -> list[float]:
    values: list[float] = []
    for token in _NUMBER.findall(text or ""):
        try:
            values.append(float(token.replace(",", "")))
        except ValueError:
            continue
    return values


def _matches(value: float, candidates: set[float]) -> bool:
    return any(abs(value - candidate) <= max(0.01, abs(candidate) * 0.005)
               for candidate in candidates)


def _guidance_window(sentence: str) -> str:
    """The text around each mention of guidance, where a figure can be attributed."""
    windows: list[str] = []
    for match in _SOURCE_WORD.finditer(sentence):
        windows.append(
            sentence[max(0, match.start() - _RADIUS): match.end() + _RADIUS]
        )
    return " ".join(windows)


def _with_sentence(message: str, sentence: str) -> str:
    """Quote the offending sentence with the internal model marks unwrapped.

    A finding is shown in the header and the audit table, so a raw ``[[71.5]]``
    mark would leak into the investor report and fail renderer validation.
    """
    from .audit import strip_marks

    text = " ".join(strip_marks(sentence).split())
    return f"{message}: \"{text[:180]}\""


def _as_record(row) -> dict | None:
    """A benchmark record as a plain dict, from a dict or a dataclass."""
    if isinstance(row, dict):
        return row
    to_dict = getattr(row, "to_dict", None)
    if callable(to_dict):
        try:
            value = to_dict()
        except Exception:  # pragma: no cover - defensive
            return None
        return value if isinstance(value, dict) else None
    return None


def _spec_attr(spec, name: str):
    if isinstance(spec, dict):
        return spec.get(name)
    return getattr(spec, name, None)


def _records_from_spec(spec) -> list[dict] | None:
    """Build benchmark records from a spec's own guidance and consensus.

    ``None`` when the object is not a spec at all (the feature is not tracked);
    otherwise a list, empty when the spec genuinely holds no guidance.
    """
    if isinstance(spec, dict):
        return None
    if not (
        hasattr(spec, "guidance")
        or hasattr(spec, "forecast")
        or hasattr(spec, "consensus")
    ):
        return None
    unit = str(_spec_attr(spec, "unit") or "")
    currency = str(_spec_attr(spec, "currency") or "")
    records: list[dict] = []
    for row in guidance_records(spec):
        records.append({
            "benchmark_type": "GUIDANCE",
            "value": row["value"],
            "period": row["period"],
            "unit": unit,
            "currency": currency,
            "source_ref": "company guidance",
        })
    consensus = _spec_attr(spec, "consensus")
    periods = getattr(consensus, "periods", None) if consensus is not None else None
    source = getattr(consensus, "source", "") if consensus is not None else ""
    for label, period in (periods or {}).items():
        for _metric, value in (period or {}).items():
            if value is not None:
                records.append({
                    "benchmark_type": "CONSENSUS",
                    "value": float(value),
                    "period": str(label),
                    "unit": unit,
                    "currency": currency,
                    "source_ref": str(source or "consensus"),
                })
    return records


def _benchmark_records(spec_or_state) -> list[dict] | None:
    """The stored benchmark registry, or ``None`` when the feature is not tracked.

    ``None`` means no registry was supplied, so a beat/miss claim cannot be
    judged. An empty list means the registry is tracked and genuinely empty, so
    a claim is a finding. A JSON string is decoded; a ``{"records": [...]}``
    wrapper is unwrapped.
    """
    missing = object()
    if spec_or_state is None:
        return None
    if isinstance(spec_or_state, dict):
        raw = spec_or_state.get("benchmark_records", missing)
    elif hasattr(spec_or_state, "benchmark_records"):
        raw = getattr(spec_or_state, "benchmark_records", None)
    else:
        raw = missing
    if raw is missing:
        return _records_from_spec(spec_or_state)
    if raw is None:
        return None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (TypeError, ValueError):
            return None
    if isinstance(raw, dict):
        raw = raw.get("records") or raw.get("benchmarks") or []
    if not isinstance(raw, list):
        return None
    return [record for record in (_as_record(row) for row in raw) if record]


def _record_matches(sentence: str, records: list[dict]) -> bool:
    """Whether a stored record supports the sentence's benchmark claim."""
    lowered = sentence.lower()
    for record in records:
        period = str(record.get("period") or "").strip()
        if period and period.lower() in lowered:
            return True
    # No period is named in the sentence, so any stored record can satisfy it.
    return not _PERIOD.search(sentence)


def benchmark_findings(text: str, spec_or_state=None) -> list[str]:
    """Beat/miss claims with no stored, source-referenced benchmark.

    A claim is satisfied only when a stored benchmark record's period appears in
    the sentence (or the sentence names no period and a record exists). A
    negated or unestablished disclosure is not a claim and is left alone. With
    no registry at all (``None``) the check is silent, because the feature is
    not tracked.
    """
    records = _benchmark_records(spec_or_state)
    if records is None:
        return []
    findings: list[str] = []
    for sentence in _SENTENCE.split(text or ""):
        if not sentence.strip():
            continue
        if not _BEAT.search(sentence) or not _BENCHMARK_CLAIM.search(sentence):
            continue
        if _NOT_ESTABLISHED.search(sentence):
            continue
        if records and _record_matches(sentence, records):
            continue
        findings.append(_with_sentence(
            "a beat/miss claim has no stored, source-referenced benchmark",
            sentence,
        ))
    return list(dict.fromkeys(findings))


def claim_findings(text: str, spec) -> list[str]:
    """Prose that mislabels an internal forecast, or turns it into a company hurdle.

    High precision by design: a finding needs the claim word and a figure in the
    forecast block *attributed to guidance* within a short window. A sentence
    that quotes guidance — or that explicitly says the forecast is not guidance —
    is left alone.
    """
    rows = classify_inputs(spec)
    guidance_values = {row.value for row in rows if row.source_class == COMPANY_GUIDANCE}
    # Quarterly guidance is a structured company record too. Without it, a text
    # that correctly cites a guided quarter would be reported as "the model
    # contains no guidance" while the Benchmark line simultaneously denied it.
    guidance_values |= {row["value"] for row in guidance_records(spec)}
    forecast_values = {row.value for row in rows if row.source_class == AGENT_FORECAST}
    if not guidance_values and not forecast_values:
        return []
    findings: list[str] = []
    for sentence in _SENTENCE.split(text or ""):
        if not sentence.strip():
            continue
        window = _guidance_window(sentence)
        window_numbers = _numbers(window) if window else []
        guidance_hit = any(_matches(value, guidance_values) for value in window_numbers)
        forecast_hit = any(_matches(value, forecast_values) for value in window_numbers)
        sentence_forecast = any(
            _matches(value, forecast_values) for value in _numbers(sentence)
        )
        claims_guidance = _GUIDANCE.search(sentence) and not _NEGATED.search(sentence)
        if claims_guidance:
            if not guidance_values:
                findings.append(_with_sentence(
                    "the sentence refers to company guidance, but the model contains none",
                    sentence,
                ))
            elif forecast_hit and not guidance_hit:
                findings.append(_with_sentence(
                    "an internally modelled forecast is described as company guidance",
                    sentence,
                ))
        if claims_guidance and _HURDLE.search(sentence):
            if not guidance_values:
                findings.append(_with_sentence(
                    "a beat/miss/upgrade/downgrade hurdle is called company guidance, but "
                    "the company issued none",
                    sentence,
                ))
            elif forecast_hit and not guidance_hit:
                findings.append(_with_sentence(
                    "an internal forecast is used as the company-guided hurdle",
                    sentence,
                ))
        if _MECHANICAL.search(sentence) and sentence_forecast:
            findings.append(_with_sentence(
                "a discretionary forecast is presented as mechanically derived",
                sentence,
            ))
    # One message per kind is enough for the audit table; the sentence keeps it locatable.
    return list(dict.fromkeys(findings))


def _sentence_split(text: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+", text or "")


def enforce_forecast_labels(text: str, spec) -> tuple[str, list[str]]:
    """Relabel an internal forecast that is presented as company guidance.

    Only a sentence that produces a claim finding is rewritten, so a genuine
    guidance quote and a negated disclosure keep their wording.
    """
    findings = claim_findings(text, spec)
    if not findings:
        return text, []
    replacements = (
        (re.compile(r"\b(?:company|management)(?:'s)?\s+(?:guidance|commitments?)\b", re.I),
         "an internal forecast"),
        (re.compile(r"\bverified consensus\b", re.I), "external estimate"),
    )

    def _fix(sentence: str) -> str:
        if not claim_findings(sentence, spec):
            return sentence
        for pattern, replacement in replacements:
            sentence = pattern.sub(replacement, sentence)
        return sentence

    parts = re.split(r"([^.!?\n]+[.!?]?|\n+)", text or "")
    return "".join(_fix(part) if part.strip() else part for part in parts), findings


def broker_summary(text: str) -> dict[str, object]:
    """The broker count and list, generated only from structured source ids."""
    sources: list[str] = []
    for value in re.findall(r"source_id=([^|\]\s]+)", text or ""):
        if value.strip() and value.strip() not in sources:
            sources.append(value.strip())
    return {"count": len(sources), "brokers": sources}


def attribute_findings(text: str) -> list[str]:
    """Named problems with the attributes, or [] when the claims are honest."""
    findings: list[str] = []
    for match in _TAG.finditer(text or ""):
        attributes = {
            part.partition("=")[0].strip().lower(): part.partition("=")[2].strip()
            for part in match.group(2).lstrip("|").split("|") if "=" in part
        }
        source_type = attributes.get("source_type", "").lower()
        sentence = _sentence_for(text, match.start())
        if source_type == "model_assumption" and re.search(r"\breported\b", sentence, re.I):
            findings.append("a model assumption is presented as reported")
        if source_type == "read_through" and not (
            attributes.get("comparable") and attributes.get("limitation")
        ):
            findings.append("a read-through does not name its comparable case and limitation")
        if source_type == "unsupported" and attributes.get("supports_action", "").lower() == "true":
            findings.append("an unsupported claim is marked as supporting the action")
    brokers = _BROKERS.search(text or "")
    if brokers:
        claimed = _CLAIMED[brokers.group(1).lower()]
        # Count every distinct source id in the text: a single tag may carry
        # several, and the parser keeps one value per key.
        sources = {
            value.strip()
            for value in re.findall(r"source_id=([^|\]\s]+)", text or "")
            if value.strip()
        }
        if len(sources) < claimed:
            findings.append(
                f"'{brokers.group(0)}' is claimed but only {len(sources)} distinct "
                "source ids are cited"
            )
    return findings
