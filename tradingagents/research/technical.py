"""Structured technical evidence with stable IDs.

The Market Analyst writes prose, and the Portfolio Manager used to re-state the
technical view as free text in its audit. That made "verified technical
evidence" a claim about prose. This module gives the technical leg the same
shape as every other evidence item: a stable id, two comparable values, a
direction, a timeframe and source refs. The id names the fact, never the value,
so `tech_close_below_50sma` can be true this week and false next week without
changing the audit's vocabulary.

Validation is arithmetic and local: an item verifies only when its direction
follows from the two numbers it prints. It is not a substitute for the
indicator data - it refuses an internally inconsistent claim, which is the
failure mode that reached the decision audit before.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

# id -> (metric, direction the id asserts)
CATALOGUE: dict[str, tuple[str, str]] = {
    "tech_close_below_10ema": ("close_vs_10ema", "below"),
    "tech_close_above_10ema": ("close_vs_10ema", "above"),
    "tech_close_below_50sma": ("close_vs_50sma", "below"),
    "tech_close_above_50sma": ("close_vs_50sma", "above"),
    "tech_close_below_200sma": ("close_vs_200sma", "below"),
    "tech_close_above_200sma": ("close_vs_200sma", "above"),
    "tech_macd_negative": ("macd_histogram", "negative"),
    "tech_macd_positive": ("macd_histogram", "positive"),
    # The MACD line and its histogram are different quantities. A prose label
    # that swaps them is a factual error, so each carries its own typed id.
    "tech_macd_line_negative": ("macd_line", "negative"),
    "tech_macd_line_positive": ("macd_line", "positive"),
    "tech_atr_elevated": ("atr_pct", "above"),
    # Market-relative momentum. The metric is deliberately generic; the
    # benchmark and beta travel on the item so the audit can check the
    # subtraction and, for the beta-adjusted item, the multiplication.
    "tech_excess_return_5d_above": ("excess_return_5d", "above"),
    "tech_excess_return_5d_below": ("excess_return_5d", "below"),
    "tech_excess_return_1m_above": ("excess_return_1m", "above"),
    "tech_excess_return_1m_below": ("excess_return_1m", "below"),
    "tech_excess_return_3m_above": ("excess_return_3m", "above"),
    "tech_excess_return_3m_below": ("excess_return_3m", "below"),
    "tech_excess_return_6m_above": ("excess_return_6m", "above"),
    "tech_excess_return_6m_below": ("excess_return_6m", "below"),
    "tech_beta_adjusted_excess_5d_above": ("beta_adjusted_excess_5d", "above"),
    "tech_beta_adjusted_excess_5d_below": ("beta_adjusted_excess_5d", "below"),
    "tech_beta_adjusted_excess_1m_above": ("beta_adjusted_excess_1m", "above"),
    "tech_beta_adjusted_excess_1m_below": ("beta_adjusted_excess_1m", "below"),
    "tech_beta_adjusted_excess_3m_above": ("beta_adjusted_excess_3m", "above"),
    "tech_beta_adjusted_excess_3m_below": ("beta_adjusted_excess_3m", "below"),
    "tech_beta_adjusted_excess_6m_above": ("beta_adjusted_excess_6m", "above"),
    "tech_beta_adjusted_excess_6m_below": ("beta_adjusted_excess_6m", "below"),
}

VERIFIED = "VERIFIED"
UNVERIFIED = "UNVERIFIED"

# The analyst appends one JSON array under this marker; the reader never sees it.
MARKER = "TECHNICAL_EVIDENCE:"
_BLOCK = re.compile(
    r"TECHNICAL_EVIDENCE:\s*(\[[\s\S]*?\])\s*(?:\n|$)", re.IGNORECASE
)


@dataclass
class TechnicalSnapshot:
    """The one set of technical levels the run uses in every section.

    The Market Analyst's prose is a narrative; the verified evidence items are
    the numbers. Sections that quote an indicator read this object, and a vendor
    value that differs is labelled "not the verified snapshot".
    """

    close: float | None = None
    ema_10: float | None = None
    sma_50: float | None = None
    sma_200: float | None = None
    macd_line: float | None = None
    macd_histogram: float | None = None
    atr_pct: float | None = None
    as_of: str = ""

    @classmethod
    def from_evidence(cls, items: list[TechnicalEvidence], as_of: str = "") -> TechnicalSnapshot:
        values: dict[str, float | None] = {}
        for item in items:
            if item.verification_status != VERIFIED:
                continue
            entry = CATALOGUE.get(item.evidence_id)
            if entry is None:
                continue
            metric, _direction = entry
            if metric.startswith("close_vs_"):
                values.setdefault("close", _number(item.observed_value))
                indicator = metric.removeprefix("close_vs_")
                values.setdefault(indicator, _number(item.comparison_value))
            elif metric in {"macd_histogram", "macd_line"}:
                values.setdefault(metric, _number(item.observed_value))
            elif metric == "atr_pct":
                values.setdefault("atr_pct", _number(item.observed_value))
        return cls(
            close=values.get("close"),
            ema_10=values.get("10ema"),
            sma_50=values.get("50sma"),
            sma_200=values.get("200sma"),
            macd_line=values.get("macd_line"),
            macd_histogram=values.get("macd_histogram"),
            atr_pct=values.get("atr_pct"),
            as_of=as_of,
        )

    def verified(self) -> bool:
        return any(
            value is not None
            for value in (
                self.close, self.ema_10, self.sma_50, self.sma_200,
                self.macd_line, self.macd_histogram,
            )
        )

    def line(self) -> str:
        parts: list[str] = []
        if self.close is not None:
            parts.append(f"close {self.close:,.2f}")
        if self.ema_10 is not None:
            parts.append(f"10-EMA {self.ema_10:,.2f}")
        if self.sma_50 is not None:
            parts.append(f"50-SMA {self.sma_50:,.2f}")
        if self.sma_200 is not None:
            parts.append(f"200-SMA {self.sma_200:,.2f}")
        if self.macd_line is not None:
            parts.append(f"MACD line {self.macd_line:,.2f}")
        if self.macd_histogram is not None:
            parts.append(f"MACD histogram {self.macd_histogram:,.2f}")
        if self.atr_pct is not None:
            parts.append(f"ATR {self.atr_pct:g}% of price")
        return "; ".join(parts)


@dataclass
class TechnicalEvidence:
    evidence_id: str
    metric: str
    observed_value: float | str | None
    comparison_value: float | str | None
    direction: str
    timeframe: str
    source_refs: list[str] = field(default_factory=list)
    verification_status: str = UNVERIFIED
    supports_action: bool = False
    # Relative-momentum items carry their benchmark and beta basis so the
    # comparison is auditable rather than a free-floating percentage.
    benchmark: str = ""
    benchmark_return: float | None = None
    beta: float | None = None
    beta_observations: int | None = None
    beta_r2: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> TechnicalEvidence:
        return cls(
            evidence_id=str(data.get("evidence_id") or ""),
            metric=str(data.get("metric") or ""),
            observed_value=data.get("observed_value"),
            comparison_value=data.get("comparison_value"),
            direction=str(data.get("direction") or ""),
            timeframe=str(data.get("timeframe") or ""),
            source_refs=list(data.get("source_refs") or []),
            verification_status=str(data.get("verification_status") or UNVERIFIED),
            supports_action=bool(data.get("supports_action", False)),
            benchmark=str(data.get("benchmark") or ""),
            benchmark_return=data.get("benchmark_return"),
            beta=data.get("beta"),
            beta_observations=data.get("beta_observations"),
            beta_r2=data.get("beta_r2"),
        )


def _number(value) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace(",", "").replace("x", "").strip().rstrip("%")
    try:
        return float(text)
    except ValueError:
        return None


def _direction_holds(direction: str, observed: float, comparison: float) -> bool:
    if direction == "below":
        return observed < comparison
    if direction == "above":
        return observed > comparison
    if direction == "negative":
        return observed < comparison
    if direction == "positive":
        return observed > comparison
    return False


def validate(
    item: TechnicalEvidence, *, reference_price: float | None = None
) -> TechnicalEvidence:
    """Mark an item VERIFIED only when its own numbers support its direction.

    ``reference_price`` is the run's controlling price. A close-based item whose
    close differs from it is a different price basis (an intraday bar, another
    session, a split-affected series), so it is not verified: the report must
    not derive ATR, EMA distance or a trigger from a price the valuation did not
    use.
    """
    entry = CATALOGUE.get(item.evidence_id)
    if entry is None:
        item.verification_status = f"{UNVERIFIED}: unknown evidence id"
        return item
    metric, direction = entry
    if item.metric != metric:
        # Models often write a generic label ("close", "macd", "atr") while the
        # stable id already names the measured comparison. Accept the synonym
        # only when it is the same quantity; anything else stays unverified.
        generic = str(item.metric or "").strip().lower()
        same_quantity = (
            (generic in {"close", "price", "last"} and metric.startswith("close_vs_"))
            or (generic in {"macd", "histogram"} and metric == "macd_histogram")
            or (generic in {"macd_line", "macd line"} and metric == "macd_line")
            or (generic in {"atr", "volatility"} and metric == "atr_pct")
            or (
                generic in {"excess return", "excess_return", "relative return", "relative_return"}
                and metric.startswith("excess_return_")
            )
            or (
                generic
                in {
                    "beta adjusted excess",
                    "beta-adjusted excess",
                    "alpha",
                    "idiosyncratic momentum",
                }
                and metric.startswith("beta_adjusted_excess_")
            )
        )
        if same_quantity:
            item.metric = metric
        else:
            item.verification_status = (
                f"{UNVERIFIED}: {item.evidence_id} measures {metric}, not {item.metric}"
            )
            return item
    if item.direction != direction:
        item.verification_status = (
            f"{UNVERIFIED}: {item.evidence_id} asserts {direction}, not {item.direction}"
        )
        return item
    observed = _number(item.observed_value)
    comparison = _number(item.comparison_value)
    if observed is None or comparison is None:
        item.verification_status = f"{UNVERIFIED}: the compared values are not numbers"
        return item
    if direction in {"negative", "positive"} and comparison != 0:
        comparison = 0.0
    if metric.startswith("excess_return_") or metric.startswith("beta_adjusted_excess_"):
        benchmark = str(item.benchmark or "").strip()
        if not benchmark:
            item.verification_status = f"{UNVERIFIED}: no benchmark named"
            return item
        benchmark_return = _number(item.benchmark_return)
        if benchmark_return is None:
            item.verification_status = f"{UNVERIFIED}: no benchmark return"
            return item
        if metric.startswith("excess_return_"):
            expected = benchmark_return
        else:
            beta = _number(item.beta)
            if beta is None:
                item.verification_status = f"{UNVERIFIED}: no beta for the adjustment"
                return item
            observations = _number(item.beta_observations)
            if observations is None or observations < 60:
                item.verification_status = (
                    f"{UNVERIFIED}: beta needs at least 60 observations"
                )
                return item
            expected = beta * benchmark_return
        tolerance = max(0.01, abs(expected) * 0.005)
        if abs(comparison - expected) > tolerance:
            item.verification_status = (
                f"{UNVERIFIED}: comparison {comparison:g} does not reconcile with "
                f"the benchmark return {benchmark_return:g}"
                + (f" x beta {_number(item.beta):g}" if _number(item.beta) is not None else "")
            )
            return item
        if item.beta_r2 is not None:
            r2 = _number(item.beta_r2)
            if r2 is not None and not 0.0 <= r2 <= 1.0:
                item.verification_status = f"{UNVERIFIED}: beta R2 must be between 0 and 1"
                return item
    if not _direction_holds(direction, observed, comparison):
        item.verification_status = (
            f"{UNVERIFIED}: {observed:g} does not support {direction} {comparison:g}"
        )
        return item
    if not str(item.timeframe or "").strip():
        item.verification_status = f"{UNVERIFIED}: no timeframe stated"
        return item
    if not item.source_refs:
        item.verification_status = f"{UNVERIFIED}: no source reference"
        return item
    if reference_price and metric.startswith("close_vs_"):
        reference = float(reference_price)
        if reference and abs(observed - reference) > max(0.01, abs(reference) * 0.005):
            item.verification_status = (
                f"{UNVERIFIED}: close {observed:g} differs from the controlling "
                f"price {reference:g}"
            )
            return item
    item.verification_status = VERIFIED
    return item


def parse(
    text: str, *, reference_price: float | None = None
) -> tuple[str, list[TechnicalEvidence]]:
    """``(report without the block, validated evidence)``."""
    match = _BLOCK.search(text or "")
    if not match:
        return text or "", []
    try:
        raw = json.loads(match.group(1))
    except ValueError:
        raw = []
    items: list[TechnicalEvidence] = []
    if isinstance(raw, list):
        for entry in raw:
            if isinstance(entry, dict):
                items.append(
                    validate(
                        TechnicalEvidence.from_dict(entry),
                        reference_price=reference_price,
                    )
                )
    return (text[: match.start()] + text[match.end():]).rstrip() + "\n", items


def _metric_label(item: TechnicalEvidence) -> str:
    label = item.metric
    if item.benchmark:
        label += f" vs {item.benchmark}"
    if item.metric.startswith("beta_adjusted_excess_") and item.beta is not None:
        label += f" (beta {item.beta:.2f}"
        if item.beta_observations:
            label += f", n={item.beta_observations}"
        if item.beta_r2 is not None:
            label += f", R2 {item.beta_r2:.2f}"
        label += ")"
    return label


def render(items: list[TechnicalEvidence]) -> str:
    """The block the Portfolio Manager reads, verified items only."""
    verified = [item for item in items if item.verification_status == VERIFIED]
    if not verified:
        return "No verified technical evidence was produced."
    lines = ["| Evidence ID | Metric | Observed | Comparison | Direction | Timeframe |"]
    lines.append("|---|---|---|---|---|---|")
    for item in verified:
        lines.append(
            f"| {item.evidence_id} | {_metric_label(item)} | {item.observed_value} | "
            f"{item.comparison_value} | {item.direction} | {item.timeframe} |"
        )
    return "\n".join(lines)
