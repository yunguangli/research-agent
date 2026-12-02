"""Re-render a completed run from its saved state, without another LLM run.

The full state log is the frozen run artifact: the analyst prose, the debate,
the PM decision and (for logs written after this field was added) the PM's
decision audit.  The cached model spec and its ``.meta.json`` supply the
research model, price resolution and corpus root.  This script replays those
inputs through the current publication gate and writes a fresh report tree.

It never calls an LLM and never fetches a vendor.  It is a diagnostic replay,
not a new analysis: the prose is the original run's prose, and a replay of a
report that was correctly blocked stays blocked unless the gate itself
classifies the recorded defect differently.

Usage (from the repository root):

    python scripts/replay_report.py ^
        --state C:\\Users\\me\\.tradingagents\\logs\\2383.TW\\TradingAgentsStrategy_logs\\full_states_log_2026-11-26.json ^
        --output C:\\temp\\2383_replay

The ticker and date default to the values in the state log.  The corpus root
comes from the model's ``.meta.json``; pass ``--corpus`` to override it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# A replay is read-only by construction: the saved state is the input and the
# output directory is separate.  Set the environment before importing the
# package, because tradingagents loads .env and builds DEFAULT_CONFIG on import.
os.environ.setdefault("TRADINGAGENTS_REBUILD_MODEL", "0")
os.environ.setdefault("TRADINGAGENTS_RUN_PURPOSE", "production")

from tradingagents.default_config import build_default_config  # noqa: E402
from tradingagents.graph.propagation import Propagator  # noqa: E402
from tradingagents.graph.trading_graph import (  # noqa: E402
    TradingAgentsGraph,
    state_price_resolution,
)
from tradingagents.reporting import write_report_tree  # noqa: E402
from tradingagents.research import vendor_facts  # noqa: E402
from tradingagents.research.report import decision_fair_value  # noqa: E402

# These are recomputed by the current gate; the saved values are evidence of
# what the old gate decided, not inputs to the replay.
DERIVED_KEYS = (
    "publication_status", "publication_reasons", "publication_qualifications",
    "overall_model_status", "overall_model_reasons", "verification_checks",
    "verification_status", "decision_integrity", "decision_status",
    "overall_status", "final_rating", "published_decision", "research_view",
    "production_ready", "production_reasons", "production_decision_allowed",
    "decision_safety_check", "decision_process_check", "report_audit",
    "blocking_issue", "stage_status", "controlling_decision", "decision_conflicts",
    "blocking_checks", "qualification_checks", "report_status", "decision_use",
    "publication_fair_value_status", "verified_label_allowed",
)

# Appended by the old gate; the replay must not carry the old verdict into the
# new report.  The substantive decision sections stay.
GATE_NOTES = (
    "**Decision audit**", "**Publication blocked**", "**Decision integrity**",
    "**Superseded intermediate decisions**", "**Validation warning**",
)

PROSE_KEYS = (
    "market_report", "sentiment_report", "news_report", "fundamentals_report",
    "investment_debate_state", "investment_plan", "trader_investment_plan",
    "risk_debate_state", "final_trade_decision", "provisional_decision",
    "trader_status", "action_status", "decision_triggers",
    "research_rounds_used", "risk_rounds_used", "decision_horizon",
)

MODEL_KEYS = (
    "research_model_path", "research_model_source", "research_model_created_at",
    "model_status", "active_model_version", "decision_model_version",
    "model_challenges", "model_corrections", "model_repair_log",
    "model_repair_addendum", "spec_compatibility", "spec_compatibility_reason",
    "research_package", "research_package_artifact", "research_price",
    "research_fair_value_low", "research_fair_value_high", "research_unit",
    "research_currency", "document_titles", "capacity_schedule_status",
    "technical_evidence", "assumption_status", "valuation_wording",
    "valuation_method_statuses", "resolved_status", "component_status",
    "sensitivity_table", "sensitivity_ids", "sensitivity_alias_map",
    "sensitivity_gaps", "deterministic_issues", "driver_metadata_status",
    "driver_metadata_gaps", "economic_driver_mapping_status",
    "failed_driver_mappings", "segment_reconciliation_status",
    "segment_reconciliation_detail", "segment_build_type", "segment_evidence",
    "bottom_up_claim_allowed", "operating_model_confidence", "run_purpose",
    "price_source", "price_as_of", "price_ref", "price_note", "price_session",
    "price_session_status", "price_session_reasons", "intraday_price",
    "intraday_as_of", "intraday_ref", "case_table", "metrics_table",
    "operating_model_arithmetic", "decision_audit_result",
)


def _load_state(path: Path) -> dict:
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or not state.get("company_of_interest"):
        raise SystemExit(f"{path} is not a full state log")
    return state


def _spec_meta(spec_path: str) -> dict:
    path = Path(spec_path)
    meta = path.with_suffix(".meta.json")
    if not meta.is_file():
        return {}
    try:
        data = json.loads(meta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _config_for(state: dict, results_dir: Path, cache_dir: str | None) -> dict:
    config = build_default_config()
    settings = state.get("run_settings") or {}
    config.update({
        "llm_provider": settings.get("llm_provider"),
        "deep_think_llm": settings.get("deep_think_llm"),
        "quick_think_llm": settings.get("quick_think_llm"),
        "max_debate_rounds": settings.get("max_debate_rounds") or 1,
        "max_risk_discuss_rounds": settings.get("max_risk_discuss_rounds") or 1,
        "decision_horizon": settings.get("decision_horizon") or "3-6 months",
        "run_purpose": state.get("run_purpose") or settings.get("run_purpose") or "production",
        "data_vendors": settings.get("data_vendors") or {},
        "tool_vendors": settings.get("tool_vendors") or {},
        "holding_period_days": settings.get("holding_period_days"),
        "benchmark_ticker": settings.get("benchmark_ticker"),
        "output_language": settings.get("output_language") or "English",
        "results_dir": str(results_dir),
    })
    if cache_dir:
        config["data_cache_dir"] = cache_dir
    return config


def _audit_from_decision(text: str) -> str:
    """Reconstruct the PM audit for a state log written before the field existed.

    Only the documentation conditions can be reconstructed safely.  Any other
    reason is treated as substantive, so a replay cannot launder a real audit
    failure into a qualification.
    """
    match = re.search(
        r"\*\*Decision audit\*\*:\s*failed\s*[—\-]\s*(.*?)"
        r"(?:\.\s*The published action|\n\n|\Z)",
        text,
        re.S,
    )
    if not match:
        return ""
    reasons = [part.strip() for part in match.group(1).split(";") if part.strip()]
    documentation = {
        "no confirmation condition is stated",
        "no invalidation condition is stated",
        "the horizon is not stated",
    }
    is_documentation = bool(reasons) and all(reason in documentation for reason in reasons)
    payload = {
        "validation_passed": False,
        "failure_reasons": reasons,
        "substantive_failures": [] if is_documentation else reasons,
        "documentation_failures": reasons if is_documentation else [],
        "documentation_blocking": False,
        "decision_basis": "fundamental",
        "needs_non_valuation": False,
        "normalized_action": "HOLD",
        "decision_status": "FINAL",
        "replay_reconstructed": True,
    }
    return json.dumps(payload)


def _strip_gate_notes(decision: str) -> str:
    for marker in GATE_NOTES:
        decision = re.split(r"\n\n" + re.escape(marker), decision, maxsplit=1)[0]
    return decision.rstrip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, help="full_states_log_*.json")
    parser.add_argument("--ticker", default=None)
    parser.add_argument("--date", default=None)
    parser.add_argument("--corpus", default=None, help="research corpus root")
    parser.add_argument("--cache", default=None, help="cache directory holding models/")
    parser.add_argument("--output", required=True, help="new report directory")
    parser.add_argument("--html", action="store_true", help="also write the HTML report")
    args = parser.parse_args(argv)

    state_path = Path(args.state)
    saved = _load_state(state_path)
    ticker = args.ticker or str(saved["company_of_interest"])
    date = args.date or str(saved.get("trade_date") or "")
    spec_path = str(saved.get("research_model_path") or "")
    if not spec_path or not Path(spec_path).is_file():
        raise SystemExit(
            "the state log names no usable model spec; a replay cannot rebuild "
            "the valuation without it"
        )

    meta = _spec_meta(spec_path)
    corpus = args.corpus or meta.get("corpus_root")
    if not corpus:
        raise SystemExit(
            "no corpus root recorded beside the spec; pass --corpus to replay "
            "the model's source documents"
        )
    os.environ["TRADINGAGENTS_RESEARCH_DIR"] = str(corpus)
    if args.cache:
        os.environ["TRADINGAGENTS_CACHE_DIR"] = str(args.cache)

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    results_dir = output / "logs"
    config = _config_for(saved, results_dir, args.cache or str(Path(spec_path).parents[1]))

    # The replay must not touch a vendor: the run's reported figures are in the
    # saved state and the model spec.
    vendor_facts.fetch_annual = lambda *a, **k: None

    graph = object.__new__(TradingAgentsGraph)
    graph.config = config
    graph.quick_thinking_llm = None
    graph.selected_analysts = list((saved.get("run_settings") or {}).get("analysts") or [])
    graph.propagator = Propagator()

    resolution = state_price_resolution(saved)
    graph.resolve_instrument_context = lambda *a, **k: f"{ticker} (replay)"
    graph._resolve_price = lambda *a, **k: resolution
    bound_research_model = graph._research_model
    graph._research_model = lambda *a, **k: bound_research_model(
        *a, **{**k, "allow_build": False, "resolution": resolution}
    )

    state = graph.create_run_state(ticker, date, str(saved.get("asset_type") or "stock"))
    for key in PROSE_KEYS + MODEL_KEYS:
        if key in saved:
            state[key] = saved[key]

    # Old logs lack the derived status fields that the current header reads.
    # The fresh create_run_state values are correct for the same model; keep
    # them, and only fill the fields that are not recomputed.
    state.setdefault("eps_basis_quality", "weighted_average")
    state.setdefault("ev_per_share_status", "VERIFIED")
    state.setdefault("research_fair_value_verified", True)
    state.setdefault("controlling_valuation_method", "pe")
    state.setdefault("controlling_valuation_conflict", "")
    state.setdefault("ev_decision_use", "CROSS_CHECK_ONLY")
    state.setdefault("segment_reconciliation_controlling", False)
    state.setdefault("segment_evidence_schema_missing", False)
    if "deterministic_checks_executed" in saved:
        state["deterministic_checks_executed"] = bool(
            saved["deterministic_checks_executed"]
        )
    else:
        # Old logs predate the flag. A verified model or recorded deterministic
        # issues is evidence the checks ran; otherwise leave the fresh False.
        state["deterministic_checks_executed"] = bool(
            saved.get("model_status") == "VERIFIED"
            or state.get("deterministic_issues")
        )
    state.setdefault("trigger_taxonomy_version", 2)
    state.setdefault("decision_basis", "fundamental")
    state.setdefault("decisive_sensitivity_id", "")
    state.setdefault("price_conflict", "")
    state.setdefault("price_authority_conflict", "")
    state.setdefault("price_override", False)
    state.setdefault("unresolved_blocking", 0)
    state.setdefault("unresolved_material", saved.get("unresolved_material", 0))
    state.setdefault("action_status", saved.get("action_status") or "controlling")

    if not state.get("decision_audit_result"):
        state["decision_audit_result"] = _audit_from_decision(
            str(saved.get("final_trade_decision") or "")
        )

    debate = state.get("investment_debate_state") or {}
    debate["count"] = int(saved.get("research_rounds_used") or debate.get("count") or 0)
    state["investment_debate_state"] = debate
    risk = state.get("risk_debate_state") or {}
    risk["count"] = int(
        (saved.get("risk_rounds_used") or 0) * 3
        or risk.get("count")
        or 0
    )
    state["risk_debate_state"] = risk

    state["final_trade_decision"] = _strip_gate_notes(
        str(state.get("final_trade_decision") or "")
    )
    low, base, high = decision_fair_value(state["final_trade_decision"])
    state["controlling_fair_value_low"] = low
    state["controlling_fair_value_base"] = base
    state["controlling_fair_value_high"] = high
    for key in DERIVED_KEYS:
        state.pop(key, None)

    graph.prepare_final_state(state, ticker)
    out_dir = output / "reports" / f"{ticker}_{date or 'replay'}"
    path = write_report_tree(
        state, ticker, out_dir, settings=graph.run_settings(), html=args.html
    )

    print(f"report: {path}")
    for key in (
        "publication_status", "final_rating", "published_decision",
        "overall_model_status", "verification_status", "decision_status",
        "decision_process_check", "production_decision_allowed",
    ):
        print(f"{key}: {state.get(key)!r}")
    if state.get("publication_reasons"):
        print("publication_reasons: " + "; ".join(state["publication_reasons"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
