"""Seed the Fundamentals report cache from an existing run.

The cache cannot prove what a past run read unless that run stored a corpus
fingerprint. This one-time migration does the next best thing: it takes the
latest saved Fundamentals report and full-state log, checks that no evidence
file has been modified since the report, checks that every cited document still
exists, and records the current corpus fingerprint. After that, a normal run can
reuse the report while the corpus remains unchanged.

Usage (PowerShell):

    $env:TRADINGAGENTS_RESEARCH_DIR = "C:\\path\\to\\corpus"
    python scripts/adopt_fundamentals_cache.py 2383.TW 4062.T --date 2026-11-27

Use ``--dry-run`` to inspect, and ``--force`` only when you have independently
confirmed that the corpus has not changed since the report.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from tradingagents.dataflows.config import get_config
from tradingagents.dataflows.symbols import canonical_ticker
from tradingagents.dataflows.vendors.research_corpus import (
    CorpusStore,
    corpus_fingerprint,
    research_dir_from_env,
    resolve_corpus_root,
)
from tradingagents.research import fundamentals_cache

_DOC_ID = re.compile(r"doc-[A-Za-z0-9][A-Za-z0-9.\-]*")


def _latest_report_dir(results_dir: Path, ticker: str) -> Path | None:
    root = results_dir / "reports"
    if not root.is_dir():
        return None
    candidates = [path for path in root.glob(f"{ticker}_*") if path.is_dir()]
    if not candidates:
        return None
    return max(candidates, key=lambda path: (path.stat().st_mtime, path.name))


def _state_path(results_dir: Path, ticker: str, analysis_date: str) -> Path | None:
    base = results_dir / ticker / "TradingAgentsStrategy_logs"
    exact = base / f"full_states_log_{analysis_date}.json"
    if exact.is_file():
        return exact
    if not base.is_dir():
        return None
    candidates = sorted(base.glob("full_states_log_*.json"))
    return candidates[-1] if candidates else None


def _latest_corpus_mtime(root: str, files: dict[str, str]) -> float:
    latest = 0.0
    for relative in files:
        path = Path(root) / relative
        try:
            latest = max(latest, path.stat().st_mtime)
        except OSError:
            continue
    return latest


def _adopt(ticker: str, analysis_date: str, *, force: bool, dry_run: bool) -> int:
    ticker = canonical_ticker(str(ticker).strip().upper()) or str(ticker).strip()
    config = get_config()
    results_dir = Path(str(config.get("results_dir") or "")).expanduser()
    state_path = _state_path(results_dir, ticker, analysis_date)
    report_dir = _latest_report_dir(results_dir, ticker)
    report_file = report_dir / "1_analysts" / "fundamentals.md" if report_dir else None
    if state_path is None:
        print(f"{ticker}: no full-state log for {analysis_date} under {results_dir}")
        return 1
    if report_file is None or not report_file.is_file():
        print(f"{ticker}: no saved 1_analysts/fundamentals.md under {results_dir / 'reports'}")
        return 1

    state = json.loads(state_path.read_text(encoding="utf-8"))
    report = str(state.get("fundamentals_report") or "").strip()
    if not report:
        report = report_file.read_text(encoding="utf-8")
    if not report.strip():
        print(f"{ticker}: the saved report is empty")
        return 1
    if bool(state.get("segment_evidence_schema_missing")):
        print(f"{ticker}: the saved run has no usable SEGMENT_EVIDENCE; refusing to adopt")
        return 1

    corpus_root = research_dir_from_env()
    if corpus_root is None:
        print("TRADINGAGENTS_RESEARCH_DIR is not set; point it at the corpus root")
        return 1
    resolved = resolve_corpus_root(corpus_root, ticker)
    fingerprint = corpus_fingerprint(resolved, ticker)
    corpus_latest = _latest_corpus_mtime(fingerprint.root, fingerprint.files)
    report_latest = max(
        state_path.stat().st_mtime,
        report_file.stat().st_mtime,
    )
    if corpus_latest > report_latest + 1 and not force:
        print(
            f"{ticker}: an evidence file was modified after the saved report "
            f"({corpus_latest:g} > {report_latest:g}); refusing without --force"
        )
        return 1

    cited = {match.rstrip(".") for match in _DOC_ID.findall(report)}
    if cited:
        current_ids = {record.document_id for record in CorpusStore(fingerprint.root, ticker).records}
        missing = sorted(cited - current_ids)
        if missing and not force:
            print(
                f"{ticker}: the report cites documents that are no longer in the corpus: "
                + ", ".join(missing[:8])
                + "; refusing without --force"
            )
            return 1

    segment_value = state.get("segment_evidence")
    if isinstance(segment_value, (dict, list)):
        segment_json = json.dumps(segment_value, ensure_ascii=False)
    else:
        segment_json = str(segment_value or "")
    if not segment_json.strip():
        print(f"{ticker}: the saved run has no segment_evidence payload")
        return 1

    context = fundamentals_cache.context_for_state(
        state,
        corpus_digest=fingerprint.digest,
        corpus_enabled=True,
        config=config,
    )
    path = fundamentals_cache.cache_path(context, config)
    print(
        f"{ticker}: report {len(report):,} chars; corpus {len(fingerprint.files)} file(s); "
        f"cache context {context.digest[:20]}…"
    )
    if dry_run:
        print(f"{ticker}: would write {path}")
        return 0
    saved = fundamentals_cache.save(
        context,
        config,
        report=report,
        segment_evidence=segment_json,
        segment_evidence_source=str(state.get("segment_evidence_source") or ""),
        segment_evidence_schema_missing=False,
        segment_evidence_retry=str(state.get("segment_evidence_retry") or "{}"),
        corpus_fingerprint=fingerprint,
        adopted=True,
    )
    if saved is None:
        print(f"{ticker}: cache write failed")
        return 1
    print(f"{ticker}: wrote {saved}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tickers", nargs="+", help="Ticker(s) to adopt, e.g. 2383.TW")
    parser.add_argument("--date", required=True, help="Analysis date, YYYY-MM-DD")
    parser.add_argument("--force", action="store_true", help="Adopt despite the mtime/citation guards")
    parser.add_argument("--dry-run", action="store_true", help="Check and print the target path only")
    args = parser.parse_args()
    failures = 0
    for ticker in args.tickers:
        try:
            failures += _adopt(
                ticker, args.date, force=args.force, dry_run=args.dry_run
            )
        except Exception as exc:  # noqa: BLE001 - a migration must report, not traceback
            print(f"{ticker}: {type(exc).__name__}: {exc}")
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
