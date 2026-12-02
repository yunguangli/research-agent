"""Reuse the Fundamentals Analyst's report when its inputs are unchanged.

The report is the most expensive analyst call in a run. A corpus folder is the
evidence set, so the report is reusable only when that evidence set is byte-for-
byte identical, the analysis date and the model package are the same, and the
prompt-relevant configuration has not moved. The corpus fingerprint detects an
added, deleted or modified evidence file; the context digest covers everything
else.

A cache hit returns the report *and* the structured segment evidence, so the
debate, reviewer and Portfolio Manager read exactly what a fresh run would have
produced. The report is never synthesized from a summary.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tradingagents.dataflows.symbols import safe_ticker_component

logger = logging.getLogger(__name__)

CACHE_VERSION = 2
# Bump when the Fundamentals Analyst prompt or its input assembly changes in a
# way that would make an older report read differently. The corpus fingerprint
# and model-package digest cover the data; this covers the instructions.
# Version 2 is the eight-section report with the P/E/P/FCF snapshot and
# mandatory assumptions, bridges and OCF/FCF calculations.
PROMPT_VERSION = 4

CACHE_DIR_NAME = "fundamentals"


def enabled(config: Mapping[str, Any] | None = None) -> bool:
    """Whether the report cache is enabled for this run."""
    if config is None:
        from tradingagents.dataflows.config import get_config

        config = get_config()
    return bool(config.get("fundamentals_cache_enabled", True))


def _text_digest(text: str) -> str:
    if not text:
        return ""
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _feature_evidence_attributes() -> bool:
    return os.environ.get("TRADINGAGENTS_FEATURE_EVIDENCE_ATTRIBUTES_V1", "").strip().lower() in {
        "1", "true", "yes", "on",
    }


@dataclass
class CacheContext:
    """Every non-corpus input that changes what the report says."""

    ticker: str
    analysis_date: str
    corpus_digest: str
    corpus_enabled: bool
    package_digest: str
    decision_horizon: str
    output_language: str
    rating_vocabulary: str
    portfolio_digest: str
    feature_evidence_attributes: bool
    prompt_version: int = PROMPT_VERSION
    cache_version: int = CACHE_VERSION
    review_enabled: bool = False
    review_provider: str = ""
    review_model: str = ""
    review_prompt_version: int = 0
    pre_read_prompt_version: int = 0
    revision_prompt_version: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def digest(self) -> str:
        payload = json.dumps(
            self.to_dict(), sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class CachedFundamentals:
    report: str
    segment_evidence: str
    segment_evidence_source: str
    segment_evidence_schema_missing: bool
    segment_evidence_retry: str
    context_digest: str
    created_at: str = ""
    adopted: bool = False
    review_status: str = "DISABLED"
    review_model: str = ""
    review_markdown: str = ""

    def as_state(self) -> dict[str, Any]:
        return {
            "fundamentals_report": self.report,
            "segment_evidence": self.segment_evidence,
            "segment_evidence_source": self.segment_evidence_source,
            "segment_evidence_schema_missing": self.segment_evidence_schema_missing,
            "segment_evidence_retry": self.segment_evidence_retry,
            "fundamentals_review_status": self.review_status,
            "fundamentals_review_model": self.review_model,
            "fundamentals_review": self.review_markdown,
        }


def context_for_state(
    state: Mapping[str, Any],
    *,
    corpus_digest: str,
    corpus_enabled: bool,
    config: Mapping[str, Any],
) -> CacheContext:
    """The cache key for one run, from the state and the run config."""
    ticker = str(state.get("company_of_interest") or "").strip()
    analysis_date = str(state.get("trade_date") or "").strip()[:10]
    package = str(state.get("research_package") or "")
    portfolio = str(state.get("portfolio_context") or "")
    review_enabled = bool(corpus_enabled) and bool(
        config.get("fundamentals_review_enabled")
    )
    try:
        from tradingagents.agents.analysts.fundamentals_review import (
            PRE_READ_PROMPT_VERSION,
            REVIEW_PROMPT_VERSION,
            REVISION_PROMPT_VERSION,
        )
    except ImportError:  # pragma: no cover - the module ships with the package
        PRE_READ_PROMPT_VERSION = 0
        REVIEW_PROMPT_VERSION = 0
        REVISION_PROMPT_VERSION = 0
    review_provider = ""
    review_model = ""
    if review_enabled:
        review_provider = str(
            config.get("fundamentals_review_provider")
            or config.get("deep_think_provider")
            or config.get("llm_provider")
            or ""
        )
        review_model = str(
            config.get("fundamentals_review_llm")
            or config.get("deep_think_llm")
            or ""
        )
    return CacheContext(
        ticker=ticker,
        analysis_date=analysis_date,
        corpus_digest=str(corpus_digest or ""),
        corpus_enabled=bool(corpus_enabled),
        package_digest=_text_digest(package),
        decision_horizon=str(state.get("decision_horizon") or "").strip(),
        output_language=str(config.get("output_language") or "English"),
        rating_vocabulary=str(
            config.get("fundamental_rating_vocabulary") or "Positive, Neutral, Negative"
        ),
        portfolio_digest=_text_digest(portfolio),
        feature_evidence_attributes=_feature_evidence_attributes(),
        review_enabled=review_enabled,
        review_provider=review_provider,
        review_model=review_model,
        review_prompt_version=REVIEW_PROMPT_VERSION if review_enabled else 0,
        pre_read_prompt_version=PRE_READ_PROMPT_VERSION if review_enabled else 0,
        revision_prompt_version=REVISION_PROMPT_VERSION if review_enabled else 0,
    )


def cache_path(context: CacheContext, config: Mapping[str, Any]) -> Path:
    base = Path(
        str(config.get("data_cache_dir") or (Path.home() / ".tradingagents" / "cache"))
    ).expanduser()
    ticker = safe_ticker_component(context.ticker or "unknown")
    analysis_date = safe_ticker_component(context.analysis_date or "undated")
    return base / CACHE_DIR_NAME / ticker / f"{analysis_date}.json"


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def load(context: CacheContext, config: Mapping[str, Any]) -> CachedFundamentals | None:
    """The cached report for this exact context, or None on any mismatch."""
    path = cache_path(context, config)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if int(data.get("version") or 0) != CACHE_VERSION:
        return None
    if str(data.get("context_digest") or "") != context.digest:
        return None
    report = str(data.get("report") or "")
    if not report.strip():
        return None
    if bool(data.get("segment_evidence_schema_missing")):
        return None
    if context.review_enabled and str(data.get("review_status") or "DISABLED").upper() == "DISABLED":
        return None
    return CachedFundamentals(
        report=report,
        segment_evidence=_as_text(data.get("segment_evidence")),
        segment_evidence_source=_as_text(data.get("segment_evidence_source")),
        segment_evidence_schema_missing=False,
        segment_evidence_retry=_as_text(data.get("segment_evidence_retry")),
        context_digest=context.digest,
        created_at=str(data.get("created_at") or ""),
        adopted=bool(data.get("adopted")),
        review_status=str(data.get("review_status") or "DISABLED"),
        review_model=str(data.get("review_model") or ""),
        review_markdown=_as_text(data.get("review_markdown")),
    )


def save(
    context: CacheContext,
    config: Mapping[str, Any],
    *,
    report: str,
    segment_evidence: str,
    segment_evidence_source: str = "",
    segment_evidence_schema_missing: bool = False,
    segment_evidence_retry: str = "",
    corpus_fingerprint: Any = None,
    adopted: bool = False,
    review_status: str = "DISABLED",
    review_model: str = "",
    review_markdown: str = "",
) -> Path | None:
    """Write the report and its structured evidence, atomically.

    A report with a missing SEGMENT_EVIDENCE schema is not cached: reusing it
    would make the next run fail the same gate without a fresh chance to repair.
    """
    if (
        not str(report or "").strip()
        or not str(segment_evidence or "").strip()
        or segment_evidence_schema_missing
        or (context.review_enabled and str(review_status or "").upper() == "DISABLED")
    ):
        return None
    # A failed reviewer or revision is not cached: a rerun should get another
    # chance instead of silently reusing the draft forever. A successful review
    # (PASS, REVISED, UNRESOLVED) is cached with its diagnostics.
    if context.review_enabled and str(review_status or "").upper() in {
        "REVIEW_FAILED",
        "REVISION_FAILED",
    }:
        return None
    path = cache_path(context, config)
    payload = {
        "version": CACHE_VERSION,
        "ticker": context.ticker,
        "analysis_date": context.analysis_date,
        "context_digest": context.digest,
        "context": context.to_dict(),
        "corpus_digest": context.corpus_digest,
        "corpus_files": dict(getattr(corpus_fingerprint, "files", {}) or {}),
        "corpus_overrides_digest": str(
            getattr(corpus_fingerprint, "overrides_digest", "") or ""
        ),
        "corpus_unreadable": list(getattr(corpus_fingerprint, "unreadable", []) or []),
        "report": str(report),
        "report_chars": len(str(report)),
        "segment_evidence": _as_text(segment_evidence),
        "segment_evidence_source": _as_text(segment_evidence_source),
        "segment_evidence_schema_missing": bool(segment_evidence_schema_missing),
        "segment_evidence_retry": _as_text(segment_evidence_retry),
        "review_status": str(review_status or "DISABLED"),
        "review_model": str(review_model or ""),
        "review_markdown": _as_text(review_markdown),
        "created_at": datetime.now(UTC).isoformat(),
        "adopted": bool(adopted),
    }
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        os.replace(tmp, path)
    except OSError as exc:
        tmp.unlink(missing_ok=True)
        logger.warning("Could not write the Fundamentals cache %s: %s", path, exc)
        return None
    return path


def explain_miss(
    context: CacheContext,
    config: Mapping[str, Any],
    corpus_fingerprint: Any = None,
) -> str:
    """A short reason for a cache miss, naming the changed files when possible."""
    path = cache_path(context, config)
    if not path.is_file():
        return "no cache entry"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "cache entry unreadable"
    if not isinstance(data, dict):
        return "cache entry is not an object"
    if str(data.get("context_digest") or "") == context.digest:
        if bool(data.get("segment_evidence_schema_missing")):
            return "cached entry has no usable SEGMENT_EVIDENCE"
        return "cached entry incomplete"

    parts: list[str] = []
    if corpus_fingerprint is not None:
        diff = corpus_fingerprint.diff_files(dict(data.get("corpus_files") or {}))
        for kind in ("added", "removed", "modified"):
            names = diff[kind]
            if names:
                shown = ", ".join(names[:6]) + (" …" if len(names) > 6 else "")
                parts.append(f"corpus {kind}: {shown}")
    old_context = data.get("context") if isinstance(data.get("context"), dict) else {}
    new_context = context.to_dict()
    for key in (
        "analysis_date",
        "package_digest",
        "decision_horizon",
        "output_language",
        "rating_vocabulary",
        "portfolio_digest",
        "corpus_enabled",
        "feature_evidence_attributes",
        "prompt_version",
        "review_enabled",
        "review_provider",
        "review_model",
        "review_prompt_version",
        "pre_read_prompt_version",
        "revision_prompt_version",
    ):
        if old_context.get(key) != new_context.get(key):
            parts.append(f"{key} changed")
    if str(data.get("corpus_digest") or "") != context.corpus_digest:
        parts.append("corpus digest changed")
    return "; ".join(parts) or "context changed"
