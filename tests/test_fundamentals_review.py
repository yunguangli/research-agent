"""The second Fundamentals LLM: one review, one revision, no second review."""

from __future__ import annotations

import pytest
from langchain_core.messages import AIMessage

from tradingagents.agents.analysts import fundamentals_analyst, fundamentals_review
from tradingagents.agents.tools import CORPUS_TOOLS
from tradingagents.dataflows.config import set_config

DRAFT = """# Fundamental Analysis: TEST

## 1. Executive conclusion
P/E 10.0x and P/FCF 20.0x. Rating: Neutral.

## 2. Actual results
Revenue 100.

## 3. Industry and product drivers
Volume.

## 4. Forecast and bridges
Assumptions and bridges.

## 5. Cash flow and inventory
OCF 10, capex 2, FCF 8.

## 6. Consensus and variant view
No consensus.

## 7. Valuation
Fair value 90-110.

## 8. Catalysts, risks
No material catalyst.
"""

REVISED = DRAFT.replace("Revenue 100.", "Revenue 101.")
NO8 = DRAFT.split("## 8. Catalysts, risks")[0].rstrip()


class _FakeEvidence:
    def __init__(self, text: str) -> None:
        self.clean_text = text
        self.source = "STRUCTURED"
        self.schema_missing = False

    def to_dict(self) -> dict:
        return {
            "facts": [],
            "disclosure_status": "NO_SEGMENT_DISCLOSURE",
            "schema_missing": False,
        }


def _node(monkeypatch, tmp_path):
    set_config(
        {
            "data_cache_dir": str(tmp_path / "cache"),
            "fundamentals_cache_enabled": False,
            "fundamentals_review_enabled": True,
            "fundamentals_review_provider": "review-provider",
            "fundamentals_review_llm": "review-model",
            "fundamentals_review_max_tool_rounds": 6,
            "output_language": "English",
            "fundamental_rating_vocabulary": "Positive, Neutral, Negative",
            "llm_provider": "openai",
            "deep_think_llm": "deep-model",
        }
    )
    monkeypatch.setattr(
        fundamentals_analyst, "get_instrument_context_from_state", lambda state: ""
    )
    monkeypatch.setattr(
        fundamentals_analyst,
        "resolve_instrument_identity",
        lambda ticker: {"company_name": "Test"},
    )
    monkeypatch.setattr(
        fundamentals_analyst, "corpus_digest", lambda *args, **kwargs: "digest"
    )
    monkeypatch.setattr(
        fundamentals_analyst,
        "take_turn",
        lambda *args, **kwargs: (AIMessage(content=DRAFT), DRAFT),
    )

    def fake_ensure(llm, report, enabled=True):
        return _FakeEvidence(report), {"attempted": False}

    monkeypatch.setattr(fundamentals_analyst, "ensure_segment_evidence", fake_ensure)
    return fundamentals_analyst.create_fundamentals_analyst(
        object(),
        tools=list(fundamentals_analyst.TOOLS) + list(CORPUS_TOOLS),
        review_llm=object(),
    )


def _state():
    return {
        "trade_date": "2026-11-30",
        "company_of_interest": "TEST.TW",
        "decision_horizon": "3-6 months",
        "research_package": "model package",
        "portfolio_context": "",
        "messages": [],
        "research_model_path": "spec.json",
    }


def test_a_review_with_findings_leads_to_one_revision(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    calls = {"review": 0, "revision": 0}

    def fake_review(review_llm, tools, values, draft, dossier="", max_rounds=3, tool_state=None):
        calls["review"] += 1
        assert draft == DRAFT
        assert dossier == "dossier"
        assert tool_state == {"ticker": "TEST.TW", "trade_date": "2026-11-30"}
        return (
            "REVIEW_VERDICT: REVISE\n\n"
            "| R1 | BLOCKING | FACT_ERROR | Actual results | Revenue is 101 | doc p.1 | Fix |",
            "TOOLS",
        )

    def fake_revision(llm, tools, values, draft, findings, max_rounds=4, tool_state=None):
        calls["revision"] += 1
        assert "Revenue is 101" in findings
        return (
            REVISED
            + "\n\nREVIEW_RESPONSE:\n"
            '{"responses": [{"id": "R1", "disposition": "ACCEPTED", '
            '"reason": "filed revenue", "evidence": ["doc p.1"]}]}',
            "TOOLS",
        )

    monkeypatch.setattr(
        fundamentals_review,
        "run_pre_read",
        lambda *args, **kwargs: ("dossier", "TOOLS"),
    )
    monkeypatch.setattr(fundamentals_review, "run_review", fake_review)
    monkeypatch.setattr(fundamentals_review, "run_revision", fake_revision)

    result = node(_state())

    assert calls == {"review": 1, "revision": 1}
    assert result["fundamentals_review_status"] == "REVISED"
    assert result["fundamentals_review_model"] == "review-provider/review-model"
    assert result["fundamentals_report"] == REVISED.rstrip()
    assert "Reviewer findings" in result["fundamentals_review"]
    assert "Analyst response" in result["fundamentals_review"]
    assert result["messages"][0].content == REVISED.rstrip()


def test_a_revision_that_needs_a_model_rerun_is_published_as_unresolved(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)

    def fake_review(*args, **kwargs):
        return (
            "REVIEW_VERDICT: REVISE\n\n"
            "| R1 | BLOCKING | ARITHMETIC | Valuation | EV uses an unavailable "
            "input | model | Recompute |",
            "TOOLS",
        )

    def fake_revision(*args, **kwargs):
        return (
            REVISED
            + "\n\nREVIEW_RESPONSE:\n"
            '{"responses": [{"id": "R1", "disposition": "ACCEPTED", '
            '"reason": "deleted the EV row", "evidence": ["model"]}], '
            '"audit_notes": ["EV row deleted: gross debt is not in the model"], '
            '"model_rerun_required": true}',
            "TOOLS",
        )

    monkeypatch.setattr(
        fundamentals_review, "run_pre_read", lambda *a, **k: ("dossier", "TOOLS")
    )
    monkeypatch.setattr(fundamentals_review, "run_review", fake_review)
    monkeypatch.setattr(fundamentals_review, "run_revision", fake_revision)

    result = node(_state())

    assert result["fundamentals_review_status"] == "UNRESOLVED"


def test_a_clean_review_skips_the_revision_call(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    calls = {"revision": 0}

    monkeypatch.setattr(
        fundamentals_review,
        "run_review",
        lambda *args, **kwargs: ("REVIEW_VERDICT: PASS", "TOOLS"),
    )

    def fake_revision(*args, **kwargs):
        calls["revision"] += 1
        return REVISED, "TOOLS"

    monkeypatch.setattr(fundamentals_review, "run_revision", fake_revision)

    result = node(_state())

    assert calls["revision"] == 0
    assert result["fundamentals_review_status"] == "PASS"
    assert result["fundamentals_report"] == DRAFT


def test_a_reviewer_failure_keeps_the_draft(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)

    def fail(*args, **kwargs):
        raise RuntimeError("reviewer down")

    monkeypatch.setattr(fundamentals_review, "run_review", fail)

    result = node(_state())

    assert result["fundamentals_review_status"] == "REVIEW_FAILED"
    assert result["fundamentals_report"] == DRAFT


def test_a_revision_failure_keeps_the_draft(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    monkeypatch.setattr(
        fundamentals_review,
        "run_review",
        lambda *args, **kwargs: ("REVIEW_VERDICT: REVISE\n| R1 | MINOR | WRITING | x | y | z | fix |", "TOOLS"),
    )

    def fail(*args, **kwargs):
        raise RuntimeError("revision down")

    monkeypatch.setattr(fundamentals_review, "run_revision", fail)

    result = node(_state())

    assert result["fundamentals_review_status"] == "REVISION_FAILED"
    assert result["fundamentals_report"] == DRAFT


def test_review_response_is_stripped_and_marked_unresolved_on_a_blocking_rejection():
    findings = "REVIEW_VERDICT: REVISE\n| R1 | BLOCKING | FACT_ERROR | x | y | z | fix |"
    response = '{"responses": [{"id": "R1", "disposition": "REJECTED"}]}'
    report, block = fundamentals_review.strip_review_response(
        REVISED + "\n\nREVIEW_RESPONSE:\n" + response
    )
    assert report == REVISED.rstrip()
    assert block == response
    assert fundamentals_review.rejects_blocking(block, findings)
    assert fundamentals_review.has_findings(findings)
    assert not fundamentals_review.has_findings("REVIEW_VERDICT: PASS")


def test_a_response_block_before_later_sections_keeps_them():
    text = (
        "## 1. Executive conclusion\nBody.\n\n"
        "REVIEW_RESPONSE:\n"
        '{"responses": [{"id": "R1", "disposition": "ACCEPTED"}]}\n\n'
        "## 6. Consensus and variant view\nBody.\n\n"
        "## 7. Valuation\nBody.\n\n"
        "## 8. Catalysts, risks\nBody."
    )

    report, response = fundamentals_review.strip_review_response(text)

    assert "REVIEW_RESPONSE" not in report
    assert "## 6. Consensus and variant view" in report
    assert "## 7. Valuation" in report
    assert "## 8. Catalysts, risks" in report
    assert response.startswith('{"responses"')


def test_review_client_defaults_to_the_deep_tier(monkeypatch):
    from tradingagents.llm_clients import factory

    captured = {}
    monkeypatch.setattr(
        factory,
        "create_llm_client",
        lambda **kwargs: captured.update(kwargs) or object(),
    )
    config = {
        "llm_provider": "openai",
        "backend_url": "https://main.invalid/v1",
        "deep_think_provider": None,
        "deep_think_llm": "deep-model",
        "fundamentals_review_enabled": True,
        "fundamentals_review_provider": None,
        "fundamentals_review_llm": None,
        "fundamentals_review_backend_url": None,
        "fundamentals_review_temperature": 0.0,
    }
    factory.create_review_client(config)
    assert captured["provider"] == "openai"
    assert captured["model"] == "deep-model"
    assert captured["base_url"] == "https://main.invalid/v1"


def test_the_reviewer_has_its_own_output_cap(monkeypatch):
    from tradingagents.llm_clients import factory

    captured = {}
    monkeypatch.setattr(
        factory,
        "create_llm_client",
        lambda **kwargs: captured.update(kwargs) or object(),
    )
    config = {
        "llm_provider": "openai",
        "backend_url": "https://main.invalid/v1",
        "deep_think_provider": None,
        "deep_think_llm": "deep-model",
        "max_tokens": 32_768,
        "fundamentals_review_enabled": True,
        "fundamentals_review_provider": None,
        "fundamentals_review_llm": None,
        "fundamentals_review_backend_url": None,
        "fundamentals_review_temperature": 0.0,
        "fundamentals_review_max_tokens": 16_384,
    }

    factory.create_review_client(config)

    assert captured["max_tokens"] == 16_384


def test_a_different_review_provider_needs_its_own_model():
    import pytest

    from tradingagents.llm_clients import factory

    config = {
        "llm_provider": "openai",
        "deep_think_provider": None,
        "deep_think_llm": "deep-model",
        "fundamentals_review_enabled": True,
        "fundamentals_review_provider": "anthropic",
        "fundamentals_review_llm": None,
    }
    with pytest.raises(ValueError, match="reviewer model is required"):
        factory.create_review_client(config)

def test_the_review_prompts_are_filled_and_keep_the_contract():
    from langchain_core.messages import AIMessage

    class Capture:
        def __init__(self):
            self.messages = []

        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            self.messages = messages
            return AIMessage(content="REVIEW_VERDICT: PASS")

    values = {
        "analysis_date": "2026-11-30",
        "instrument_ticker": "TEST.TW",
        "decision_horizon_or_null": "3-6 months",
        "report_language_or_null": "English",
        "rating_vocabulary_or_null": "Positive, Neutral, Negative",
        "available_tools": "read_research_document",
        "corpus_digest_or_null": "digest",
        "corpus_index_or_null": "index",
        "verified_model_or_null": "model",
        "citation_format_or_null": "[doc p.1]",
    }
    llm = Capture()
    findings, mode = fundamentals_review.run_review(llm, [], values, DRAFT)
    assert mode == "DIGEST_ONLY"
    assert findings == "REVIEW_VERDICT: PASS"
    system = llm.messages[0].content
    assert "{{" not in system and "}}" not in system
    assert "P/E" in system and "P/FCF" in system
    assert "reviewer" in system.lower()

    revised, mode = fundamentals_review.run_revision(
        llm, [], values, DRAFT, "REVIEW_VERDICT: REVISE"
    )
    assert mode == "DIGEST_ONLY"
    assert "REVIEW_RESPONSE" in llm.messages[0].content

def test_the_reviewer_can_execute_a_bounded_tool_loop():
    from langchain_core.messages import AIMessage

    class Tool:
        name = "read_research_document"

        def invoke(self, args):
            return "document evidence"

    class LoopLLM:
        def __init__(self):
            self.calls = 0
            self.messages = []

        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            self.messages = messages
            self.calls += 1
            if self.calls == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "read_research_document",
                            "args": {"document_id": "doc"},
                            "id": "call-1",
                        }
                    ],
                )
            return AIMessage(content="REVIEW_VERDICT: PASS")

    values = {
        "analysis_date": "2026-11-30",
        "instrument_ticker": "TEST.TW",
        "decision_horizon_or_null": "3-6 months",
        "report_language_or_null": "English",
        "rating_vocabulary_or_null": "Positive, Neutral, Negative",
        "available_tools": "read_research_document",
        "corpus_digest_or_null": "digest",
        "corpus_index_or_null": "index",
        "verified_model_or_null": "model",
        "citation_format_or_null": "[doc p.1]",
    }
    llm = LoopLLM()
    findings, mode = fundamentals_review.run_review(llm, [Tool()], values, DRAFT)
    assert mode == "TOOLS"
    assert findings == "REVIEW_VERDICT: PASS"
    assert llm.calls == 2
    assert any(getattr(message, "name", "") == "read_research_document" for message in llm.messages)

def test_a_reviewer_that_never_saw_the_draft_is_not_a_review(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    calls = {"revision": 0}
    monkeypatch.setattr(
        fundamentals_review,
        "run_pre_read",
        lambda *args, **kwargs: ("dossier", "TOOLS"),
    )
    monkeypatch.setattr(
        fundamentals_review,
        "run_review",
        lambda *args, **kwargs: (
            "REVIEW_VERDICT: INVALID\n\n"
            "| F01 | BLOCKING | FORMAT | DRAFT REPORT TO REVIEW | "
            "UNVERIFIED: no draft report was supplied | NO_EVIDENCE_FOUND | "
            "Provide the draft |",
            "TOOL_LIMIT",
        ),
    )

    def fake_revision(*args, **kwargs):
        calls["revision"] += 1
        return REVISED, "TOOLS"

    monkeypatch.setattr(fundamentals_review, "run_revision", fake_revision)

    result = node(_state())

    assert calls["revision"] == 0
    assert result["fundamentals_review_status"] == "REVIEW_FAILED"
    assert result["fundamentals_report"] == DRAFT


def test_the_pre_read_prompt_and_compact_index_keep_the_contract():
    from langchain_core.messages import AIMessage

    class Capture:
        def __init__(self):
            self.messages = []

        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            self.messages = messages
            return AIMessage(content="## Business model\nA test dossier.")

    values = {
        "analysis_date": "2026-11-30",
        "instrument_ticker": "TEST.TW",
        "decision_horizon_or_null": "3-6 months",
        "report_language_or_null": "English",
        "rating_vocabulary_or_null": "Positive, Neutral, Negative",
        "available_tools": "read_research_document",
        "corpus_index_or_null": "--- doc-a | filing | 2026-11-01 | A ---",
        "verified_model_or_null": "model",
        "citation_format_or_null": "[doc p.1]",
    }
    llm = Capture()
    dossier, mode = fundamentals_review.run_pre_read(llm, [], values)
    assert mode == "DIGEST_ONLY"
    assert dossier.startswith("## Business model")
    system = llm.messages[0].content
    assert "{{" not in system and "}}" not in system
    assert "dossier" in system.lower()

    index = fundamentals_review.compact_corpus_index(
        "CORPUS DIGEST - 2 docs\n"
        "--- doc-a | filing | 2026-11-01 | A ---\n"
        "a long excerpt that should not reach the reviewer\n"
        "--- doc-b | note | 2026-11-02 | B ---\n"
        "another long excerpt\n"
    )
    assert "doc-a" in index and "doc-b" in index
    assert "long excerpt" not in index


def test_a_pre_read_that_returns_a_review_verdict_is_discarded():
    from langchain_core.messages import AIMessage

    class Invalid:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            return AIMessage(content="REVIEW_VERDICT: INVALID")

    values = {
        "analysis_date": "2026-11-30",
        "instrument_ticker": "TEST.TW",
        "decision_horizon_or_null": "3-6 months",
        "report_language_or_null": "English",
        "rating_vocabulary_or_null": "Positive, Neutral, Negative",
        "available_tools": "read_research_document",
        "corpus_index_or_null": "--- doc-a | filing | 2026-11-01 | A ---",
        "verified_model_or_null": "model",
        "citation_format_or_null": "[doc p.1]",
    }

    dossier, mode = fundamentals_review.run_pre_read(Invalid(), [], values)

    assert dossier == ""
    assert mode == "DIGEST_ONLY"


def test_an_invalid_pre_read_is_not_passed_to_the_review(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    calls = {"pre_read": 0}
    seen = {}

    def invalid_pre_read(*args, **kwargs):
        calls["pre_read"] += 1
        return ("REVIEW_VERDICT: INVALID", "TOOL_LIMIT")

    def fake_review(
        review_llm, tools, values, draft, dossier="", max_rounds=3, tool_state=None
    ):
        seen["dossier"] = dossier
        return ("REVIEW_VERDICT: PASS", "TOOLS")

    monkeypatch.setattr(fundamentals_review, "run_pre_read", invalid_pre_read)
    monkeypatch.setattr(fundamentals_review, "run_review", fake_review)

    result = node(_state())

    assert calls["pre_read"] == 3
    assert seen["dossier"] == ""
    assert result["fundamentals_review_status"] == "PASS"


def test_a_review_without_a_verdict_is_not_usable():
    assert not fundamentals_review.is_usable_review(
        "The capacity schedule looks inconsistent, so I need to read another document."
    )


def test_a_revise_review_needs_a_findings_table():
    assert not fundamentals_review.is_usable_review(
        "REVIEW_VERDICT: REVISE\n\nNo table follows."
    )
    assert fundamentals_review.is_usable_review(
        "REVIEW_VERDICT: REVISE\n\n"
        "| F1 | BLOCKING | FORMAT | Whole report | Truncated | draft | Complete it |"
    )


def test_a_block_verdict_is_a_revision_with_a_priority():
    findings = (
        "REVIEW_VERDICT: BLOCK\n\n"
        "| R1 | BLOCKING | CONSISTENCY | Valuation | P/E uses two share bases | "
        "model | Recompute on one basis |"
    )

    assert fundamentals_review.is_usable_review(findings)
    assert fundamentals_review.has_findings(findings)


def test_the_alternate_one_line_finding_shape_is_usable():
    findings = (
        "REVIEW_VERDICT: REVISE\n\n"
        '[BLOCKER] | "## 4. Forecast and bridges" | bridge total omits depreciation '
        "| model: bridge | add the missing line"
    )

    assert fundamentals_review.is_usable_review(findings)


def test_a_rejected_blocker_marks_the_report_unresolved():
    findings = "REVIEW_VERDICT: REVISE\n\n[BLOCKER] | quote | issue | evidence | fix"
    response = (
        'REVIEW_RESPONSE:\n{"responses": '
        '[{"id": "R1", "disposition": "REJECTED", "reason": "model", "evidence": []}]}'
    )

    assert fundamentals_review.rejects_blocking(response, findings)


def test_an_unlabelled_review_is_forced_to_a_verdict():
    class Seq:
        def __init__(self, *responses):
            self.responses = list(responses)

        def invoke(self, messages):
            return AIMessage(content=self.responses.pop(0))

    values = {
        "analysis_date": "2026-11-30",
        "instrument_ticker": "TEST.TW",
        "decision_horizon_or_null": "3-6 months",
        "report_language_or_null": "English",
        "rating_vocabulary_or_null": "Positive, Neutral, Negative",
        "available_tools": "read_research_document",
        "corpus_index_or_null": "--- doc-a | filing | 2026-11-01 | A ---",
        "verified_model_or_null": "model",
        "citation_format_or_null": "[doc p.1]",
    }
    llm = Seq("I am still thinking about the capacity schedule.", "REVIEW_VERDICT: PASS")

    findings, mode = fundamentals_review.run_review(llm, [], values, DRAFT)

    assert findings == "REVIEW_VERDICT: PASS"
    assert "FORCED_VERDICT" in mode


def test_an_unlabelled_review_is_not_sent_to_revision(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    called = {"revision": 0}

    monkeypatch.setattr(
        fundamentals_review,
        "run_pre_read",
        lambda *args, **kwargs: ("dossier", "TOOLS"),
    )
    monkeypatch.setattr(
        fundamentals_review,
        "run_review",
        lambda *args, **kwargs: (
            "I am still thinking about the capacity schedule.",
            "TOOLS",
        ),
    )

    def fake_revision(*args, **kwargs):
        called["revision"] += 1
        return (DRAFT, "TOOLS")

    monkeypatch.setattr(fundamentals_review, "run_revision", fake_revision)

    result = node(_state())

    assert called["revision"] == 0
    assert result["fundamentals_review_status"] == "REVIEW_FAILED"
    assert result["fundamentals_report"] == DRAFT


def test_tool_state_is_injected_for_direct_reviewer_tools():
    from langchain_core.messages import AIMessage

    class Schema:
        def model_json_schema(self):
            return {
                "properties": {
                    "document_id": {"type": "string"},
                    "ticker": {"type": "string"},
                    "trade_date": {"type": "string"},
                }
            }

    class Tool:
        name = "read_research_document"

        def __init__(self):
            self.args = {}

        def get_input_schema(self):
            return Schema()

        def invoke(self, args):
            self.args = dict(args)
            return "document evidence"

    class LoopLLM:
        def __init__(self):
            self.calls = 0

        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            self.calls += 1
            if self.calls == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "read_research_document",
                            "args": {"document_id": "doc", "max_chars": 6000},
                            "id": "call-1",
                        }
                    ],
                )
            return AIMessage(content="REVIEW_VERDICT: PASS")

    values = {
        "analysis_date": "2026-11-30",
        "instrument_ticker": "5274.TW",
        "decision_horizon_or_null": "3-6 months",
        "report_language_or_null": "English",
        "rating_vocabulary_or_null": "Positive, Neutral, Negative",
        "available_tools": "read_research_document",
        "corpus_index_or_null": "index",
        "verified_model_or_null": "model",
        "citation_format_or_null": "[doc p.1]",
    }
    tool = Tool()
    findings, mode = fundamentals_review.run_review(
        LoopLLM(),
        [tool],
        values,
        DRAFT,
        tool_state={"ticker": "5274.TW", "trade_date": "2026-11-30"},
    )
    assert mode == "TOOLS"
    assert findings == "REVIEW_VERDICT: PASS"
    assert tool.args["ticker"] == "5274.TW"
    assert tool.args["trade_date"] == "2026-11-30"
    assert tool.args["document_id"] == "doc"

def test_a_tool_call_turn_is_not_reviewed(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    called = {"review": False}
    monkeypatch.setattr(
        fundamentals_analyst,
        "take_turn",
        lambda *args, **kwargs: (
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "read_research_document",
                        "args": {"document_id": "doc"},
                        "id": "call-1",
                    }
                ],
            ),
            "",
        ),
    )
    monkeypatch.setattr(
        fundamentals_review,
        "run_review",
        lambda *args, **kwargs: called.update(review=True) or ("REVIEW_VERDICT: PASS", "TOOLS"),
    )

    result = node(_state())

    assert called["review"] is False
    assert "fundamentals_report" not in result
    assert result["messages"][0].tool_calls


def test_an_empty_analyst_report_fails_before_the_review(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    called = {"review": False}
    monkeypatch.setattr(
        fundamentals_analyst,
        "take_turn",
        lambda *args, **kwargs: (AIMessage(content=""), ""),
    )
    monkeypatch.setattr(
        fundamentals_review,
        "run_review",
        lambda *args, **kwargs: called.update(review=True) or ("REVIEW_VERDICT: PASS", "TOOLS"),
    )

    with pytest.raises(fundamentals_review.FundamentalsReviewError) as caught:
        node(_state())

    assert "EMPTY_REPORT" in caught.value.markdown
    assert called["review"] is False


def test_a_report_over_the_hard_cap_is_rejected():
    report = DRAFT + "\n\n" + ("word " * 4_600)

    problems = fundamentals_review.validate_report(report)

    assert any("hard cap is 4,500" in problem for problem in problems)


def test_the_data_note_is_excluded_from_the_word_cap():
    report = (
        "**Data note.** "
        + ("note " * 400)
        + "\n\n"
        + DRAFT
        + "\n\n"
        + ("word " * 4_300)
    )

    problems = fundamentals_review.validate_report(report)

    assert not any("hard cap" in problem for problem in problems)


def test_an_over_length_complete_report_is_trimmed_not_dropped():
    titles = (
        "Executive conclusion",
        "Actual results",
        "Industry and product drivers",
        "Forecast and bridges",
        "Cash flow and inventory",
        "Consensus and variant view",
        "Valuation",
        "Catalysts, risks",
    )
    parts = []
    for number, title in enumerate(titles, 1):
        body = "P/E 10.0x and P/FCF 20.0x. " + ("prose sentence. " * 350)
        if number == 4:
            body += "\n\n| Driver | Value |\n|---|---:|\n| Volume | 10 |"
        parts.append(f"## {number}. {title}\n\n{body}")
    report = "\n\n".join(parts)

    assert fundamentals_review._word_count(report) > 4_500

    trimmed = fundamentals_review.trim_report(report)

    assert fundamentals_review._word_count(trimmed) <= 4_500
    for number, title in enumerate(titles, 1):
        assert f"## {number}. {title}" in trimmed
    assert "| Driver | Value |" in trimmed
    assert not fundamentals_review.validate_report(trimmed)

def test_the_revision_prompt_states_a_budget_below_the_hard_cap():
    class Capture:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            self.messages = messages
            return AIMessage(content="REVIEW_VERDICT: PASS")

    values = {
        "analysis_date": "2026-11-30",
        "instrument_ticker": "TEST.TW",
        "decision_horizon_or_null": "3-6 months",
        "report_language_or_null": "English",
        "rating_vocabulary_or_null": "Positive, Neutral, Negative",
        "available_tools": "read_research_document",
        "corpus_index_or_null": "index",
        "verified_model_or_null": "model",
        "citation_format_or_null": "[doc p.1]",
    }
    llm = Capture()

    fundamentals_review.run_revision(llm, [], values, DRAFT, "REVIEW_VERDICT: REVISE")

    system = llm.messages[0].content
    assert f"{fundamentals_review.REVISION_WORD_BUDGET:,}" in system
    assert "never longer than the draft" in system
    assert "Fix, don't annotate" in system
    assert "audit_notes" in system
    assert "model_rerun_required" in system
    assert "not a product of" in system
    assert "source class" in system


def test_a_model_rerun_flag_is_read_from_the_response_block():
    assert fundamentals_review.requires_model_rerun(
        '{"responses": [], "model_rerun_required": true}'
    )
    assert not fundamentals_review.requires_model_rerun(
        '{"responses": [], "model_rerun_required": false}'
    )
    assert fundamentals_review.requires_model_rerun(
        '"model_rerun_required": true'
    )


def test_a_table_heavy_report_is_trimmed_in_a_section_without_calculations():
    titles = (
        "Executive conclusion",
        "Actual results",
        "Industry and product drivers",
        "Forecast and bridges",
        "Cash flow and inventory",
        "Consensus and variant view",
        "Valuation",
        "Catalysts, risks",
    )
    rows = "\n".join(f"| Line {index} | {index} |" for index in range(1, 1_200))
    parts = []
    for number, title in enumerate(titles, 1):
        body = "P/E 10.0x and P/FCF 20.0x. " + ("prose sentence. " * 20)
        if number == 2:
            body += "\n\n| Item | Value |\n|---|---:|\n" + rows
        if number == 4:
            body += "\n\n| Driver | Value |\n|---|---:|\n| Volume | 10 |"
        parts.append(f"## {number}. {title}\n\n{body}")
    report = "\n\n".join(parts)

    assert fundamentals_review._word_count(report) > 4_500

    trimmed = fundamentals_review.trim_report(report)

    assert fundamentals_review._word_count(trimmed) <= 4_500
    assert "| Line 1,199 | 1,199 |" not in trimmed
    assert "| Volume | 10 |" in trimmed
    assert not fundamentals_review.validate_report(trimmed)


def test_a_missing_section_is_completed_and_merged():
    completion = "## 8. Catalysts, risks\nNo material catalyst."

    merged = fundamentals_review.merge_sections(NO8, completion)

    assert not fundamentals_review.missing_sections(merged)
    assert merged.index("## 7.") < merged.index("## 8.")


def test_a_missing_section_is_completed_before_the_review(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    monkeypatch.setattr(
        fundamentals_analyst,
        "take_turn",
        lambda *args, **kwargs: (AIMessage(content=NO8), NO8),
    )
    monkeypatch.setattr(
        fundamentals_review,
        "complete_missing_sections",
        lambda *args, **kwargs: "## 8. Catalysts, risks\nNo material catalyst.",
    )
    seen = {}

    def fake_review(
        review_llm, tools, values, draft, dossier="", max_rounds=3, tool_state=None
    ):
        seen["draft"] = draft
        return ("REVIEW_VERDICT: PASS", "TOOLS")

    monkeypatch.setattr(fundamentals_review, "run_review", fake_review)

    result = node(_state())

    assert "## 8. Catalysts, risks" in seen["draft"]
    assert "## 8. Catalysts, risks" in result["fundamentals_report"]
    assert result["fundamentals_review_status"] == "PASS"


def test_an_uncompletable_report_stops_before_the_review(monkeypatch, tmp_path):
    node = _node(monkeypatch, tmp_path)
    monkeypatch.setattr(
        fundamentals_analyst,
        "take_turn",
        lambda *args, **kwargs: (AIMessage(content=NO8), NO8),
    )
    monkeypatch.setattr(
        fundamentals_review,
        "complete_missing_sections",
        lambda *args, **kwargs: "",
    )
    called = {"review": False}
    monkeypatch.setattr(
        fundamentals_review,
        "run_review",
        lambda *args, **kwargs: called.update(review=True) or ("REVIEW_VERDICT: PASS", "TOOLS"),
    )

    with pytest.raises(fundamentals_review.FundamentalsReviewError) as caught:
        node(_state())

    assert "INCOMPLETE_REPORT" in str(caught.value)
    assert called["review"] is False
