"""A cached fundamental model may be reused only after a verified report.

The corpus digest says the inputs are unchanged; the receipt says the earlier
run actually produced a publishable, verified report from them. Both are needed.
"""

from __future__ import annotations

import json

import pytest

from tradingagents.dataflows.vendors.research_corpus.extract import ExtractedText
from tradingagents.graph import trading_graph as graph_module
from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.reporting import _header
from tradingagents.research import builder, provenance
from tradingagents.research.schemas import ModelError


def _doc(document_id: str, published_at: str = "2026-10-01", content_hash: str = "1") -> dict:
    return {
        "document_id": document_id,
        "content_hash": content_hash,
        "published_at": published_at,
        "date_precision": "day",
        "license": "public",
        "llm_use": "full",
        "doc_type": "filing",
        "excluded": False,
        "doc_quality": "ok",
        "retrieved_at": "2026-11-23",
    }


def _corpus(tmp_path, documents=None):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "_corpus_manifest.json").write_text(
        json.dumps({"version": 1, "documents": documents or [_doc("doc-a")]}),
        encoding="utf-8",
    )
    return corpus


def _spec(tmp_path) -> str:
    path = tmp_path / "2383.TW.json"
    path.write_text(json.dumps({"ticker": "2383.TW", "unit": "TWD_bn"}), encoding="utf-8")
    return str(path)


def _verified_state(spec_path: str, **overrides) -> dict:
    state = {
        "company_of_interest": "2383.TW",
        "run_purpose": "production",
        "model_status": "VERIFIED",
        "publication_status": "OK",
        "verification_status": "PASS",
        "decision_safety_check": "PASS",
        "decision_process_check": "PASS",
        "production_decision_allowed": True,
        "decision_integrity": "validated",
        "source_evidence_status": "OK",
        "active_model_version": "v1",
        "decision_model_version": "v1",
        "model_corrections": "",
        "blocking_issue": "",
        "final_trade_decision": "**Rating**: Hold",
        "research_model_path": spec_path,
    }
    state.update(overrides)
    return state


def _write(tmp_path, spec_path: str, corpus, as_of="2026-11-23", config=None, **overrides):
    provenance.write_receipt(
        spec_path,
        final_state=_verified_state(spec_path, **overrides),
        corpus=corpus,
        as_of=as_of,
        config=config or {"segment_profit_share_threshold": 0.60},
    )


def _validate(spec_path, corpus, as_of="2026-11-23", config=None):
    return provenance.validate_receipt(
        spec_path,
        corpus=corpus,
        as_of=as_of,
        config=config or {"segment_profit_share_threshold": 0.60},
    )


def test_a_verified_run_marks_the_spec_reusable(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus)

    ok, reason = _validate(spec_path, corpus)

    assert ok is True
    assert "verified" in reason
    assert provenance.receipt_path(spec_path).is_file()


def test_a_rescan_does_not_invalidate_the_receipt(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus)
    manifest = corpus / "_corpus_manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["documents"][0]["retrieved_at"] = "2026-11-24"
    manifest.write_text(json.dumps(data), encoding="utf-8")

    ok, _reason = _validate(spec_path, corpus)

    assert ok is True


def test_a_changed_corpus_content_invalidates_the_receipt(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus)
    manifest = corpus / "_corpus_manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["documents"][0]["content_hash"] = "changed"
    manifest.write_text(json.dumps(data), encoding="utf-8")

    ok, reason = _validate(spec_path, corpus)

    assert ok is False
    assert "corpus content changed" in reason


def test_a_newly_visible_document_invalidates_the_receipt(tmp_path):
    """Same files, later analysis date: a document becomes visible."""
    corpus = _corpus(tmp_path, [_doc("doc-a"), _doc("doc-b", published_at="2026-11-20")])
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus, as_of="2026-11-01")

    ok, reason = _validate(spec_path, corpus, as_of="2026-11-23")

    assert ok is False
    assert "visible" in reason


def test_installing_the_docs_extra_invalidates_the_receipt(tmp_path, monkeypatch):
    """The 2383.TW failure: a spec built while pypdf/docx were missing."""
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    with monkeypatch.context() as patch:
        patch.setattr(
            provenance, "extraction_capability",
            lambda: {"pypdf": False, "python-docx": False},
        )
        _write(tmp_path, spec_path, corpus)

    ok, reason = _validate(spec_path, corpus)

    assert ok is False
    assert "extraction capability" in reason


def test_editing_the_spec_invalidates_the_receipt(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus)
    with open(spec_path, "w", encoding="utf-8") as handle:
        handle.write('{"ticker": "2383.TW", "unit": "TWD_bn", "edited": true}')

    ok, reason = _validate(spec_path, corpus)

    assert ok is False
    assert "spec changed" in reason


def test_an_unverified_run_does_not_authorise_reuse():
    ok, reason = TradingAgentsGraph._receipt_verdict(
        _verified_state("x.json", publication_status="BLOCKED")
    )
    assert ok is False
    assert "publication" in reason

    ok, reason = TradingAgentsGraph._receipt_verdict(
        _verified_state("x.json", source_evidence_status="EXTRACTION_FAILED")
    )
    assert ok is False
    assert "extracted" in reason

    ok, reason = TradingAgentsGraph._receipt_verdict(
        _verified_state("x.json", run_purpose="research")
    )
    assert ok is False
    assert "production run" in reason

    ok, reason = TradingAgentsGraph._receipt_verdict(
        _verified_state("x.json", final_trade_decision="")
    )
    assert ok is False
    assert "final decision" in reason

    # A publishable but provisional report still authorises reuse of its spec.
    ok, _reason = TradingAgentsGraph._receipt_verdict(
        _verified_state("x.json", production_decision_allowed=False,
                        decision_process_check="DEGRADED")
    )
    assert ok is True


def test_a_receipt_from_a_blocked_run_is_not_reusable(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus, publication_status="BLOCKED")

    ok, reason = _validate(spec_path, corpus)

    assert ok is False
    assert "publication was blocked" in reason


def test_a_kernel_version_bump_invalidates_the_receipt(tmp_path, monkeypatch):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus)
    monkeypatch.setattr(provenance, "KERNEL_VERSION", "999")

    ok, reason = _validate(spec_path, corpus)

    assert ok is False
    assert "kernel_version" in reason


def test_a_missing_receipt_is_not_reusable(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)

    ok, reason = _validate(spec_path, corpus)

    assert ok is False
    assert "no verification receipt" in reason


def test_invalidate_receipt_removes_the_marker(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus)

    provenance.invalidate_receipt(spec_path)

    assert provenance.receipt_path(spec_path).exists() is False
    assert _validate(spec_path, corpus)[0] is False


def test_upgrade_receipt_report_records_the_saved_files(tmp_path):
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    _write(tmp_path, spec_path, corpus)
    complete = tmp_path / "complete_report.md"
    appendix = tmp_path / "appendix.md"
    complete.write_text("main", encoding="utf-8")
    appendix.write_text("appendix", encoding="utf-8")

    provenance.upgrade_receipt_report(spec_path, complete, appendix)
    receipt = provenance.read_receipt(spec_path)

    assert receipt["report"]["saved"] is True
    assert receipt["report"]["complete_sha256"] == provenance._sha256(complete)
    assert receipt["report"]["appendix_sha256"] == provenance._sha256(appendix)
    assert _validate(spec_path, corpus)[0] is True


class _Record:
    document_id = "doc-unreadable"


class _BrokenStore:
    def text_of(self, document_id):
        raise RuntimeError("Text extraction needs the optional dependency 'pypdf'")

    def list_documents(self, as_of):
        return [_Record()]


def test_unreadable_corpus_documents_are_collected_before_the_build():
    failures = builder.extraction_failures(_BrokenStore(), [_Record()])

    assert failures[0]["document_id"] == "doc-unreadable"
    assert "pypdf" in failures[0]["reason"]


def test_build_spec_refuses_an_unreadable_corpus_without_calling_the_llm():
    with pytest.raises(ModelError, match="could not be read"):
        builder.build_spec(
            None,
            ticker="2383.TW",
            company="2383.TW",
            as_of="2026-11-23",
            store=_BrokenStore(),
            facts_text="",
            price=None,
        )


def test_unreadable_corpus_blocks_publication():
    graph = TradingAgentsGraph.__new__(TradingAgentsGraph)
    graph.config = {}
    state = {
        "research_model_source": "unavailable",
        "source_evidence_status": "EXTRACTION_FAILED",
        "resolved_status": "{}",
        "model_status": "UNVERIFIED",
        "price_authority_conflict": "",
        "controlling_valuation_method": "pe",
        "controlling_valuation_conflict": "",
        "trigger_taxonomy_version": 2,
        "deterministic_checks_executed": True,
    }

    status, blockers, _qualifications = graph._publication_status(state)

    assert status == "BLOCKED"
    assert "CORPUS_EXTRACTION_FAILED" in blockers


class _Doc:
    def __init__(self, document_id):
        self.document_id = document_id


class _MixedStore:
    def __init__(self, texts):
        self._texts = texts

    def text_of(self, document_id):
        return self._texts[document_id]

    def list_documents(self, as_of):
        return [_Doc(key) for key in self._texts]

    def search(self, *args, **kwargs):
        return []


def test_one_blank_page_is_not_an_image_only_document():
    """A single empty page in a short PDF must not block a whole corpus."""
    assert ExtractedText("text", pages=3, empty_pages=1).image_only is False
    assert ExtractedText("text", pages=3, empty_pages=2).image_only is True


def test_a_partly_unreadable_corpus_does_not_block_the_build():
    store = _MixedStore({
        "doc-a": ExtractedText("real filing text", pages=4, empty_pages=0),
        "doc-b": ExtractedText("", pages=4, empty_pages=4),
    })

    assert builder.extraction_failures(store, store.list_documents(None)) == []


def test_a_wholly_image_only_corpus_blocks_the_build():
    store = _MixedStore({"doc-a": ExtractedText("", pages=4, empty_pages=4)})

    failures = builder.extraction_failures(store, store.list_documents(None))

    assert len(failures) == 1
    assert "OCR" in failures[0]["reason"]


def test_receipt_write_failure_does_not_break_the_run(tmp_path, monkeypatch):
    """A read-only spec directory must never cost a finished report."""
    corpus = _corpus(tmp_path)
    spec_path = _spec(tmp_path)
    graph = TradingAgentsGraph.__new__(TradingAgentsGraph)
    graph.config = {}
    monkeypatch.setattr(graph_module, "research_dir_from_env", lambda: str(corpus))

    def boom(*_args, **_kwargs):
        raise OSError("read-only spec directory")

    monkeypatch.setattr(provenance, "write_receipt", boom)

    graph._write_or_invalidate_receipt("2383.TW", "2026-11-24", _verified_state(spec_path))

    assert provenance.read_receipt(spec_path) is None


def test_header_omits_source_evidence_for_vanilla_and_clean_runs():
    assert "SOURCE_EVIDENCE" not in _header(
        "TEST", {"source_evidence_status": "NOT_APPLICABLE"}, None
    )
    assert "SOURCE_EVIDENCE" not in _header(
        "TEST", {"source_evidence_status": "OK"}, None
    )
    assert "SOURCE_EVIDENCE: EXTRACTION_FAILED" in _header(
        "TEST", {"source_evidence_status": "EXTRACTION_FAILED"}, None
    )
