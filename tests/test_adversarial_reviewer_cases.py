"""The Adversarial Reviewer must leave a quantified case table behind."""

from __future__ import annotations

import json
from types import SimpleNamespace

from tradingagents.agents.researchers.adversarial_reviewer import (
    create_adversarial_reviewer,
)

REVIEW = """## Strongest Bull Case
[fundamental] Sold-out 2027 capacity supports the volume bridge.

## Strongest Bear Case
[fundamental] Negative free cash flow is the main risk.

## What the Bull Fails to Explain
The cash conversion timing.

## What the Bear Fails to Explain
The sold-out capacity and the guide beat.

## Decisive Disagreement
The FY2028 operating-profit growth assumption.

## Evidence That Would Resolve It
The Q4 FY2026 report and the capacity disclosure.

## Strongest Opposing Argument
The stock is below its 200-day average.

## Rebuttal or Concession
The valuation floor still supports the rating; the timing point is conceded.

## Confidence
Medium.
"""

CASES = "\n".join([
    json.dumps({
        "stance": "aggressive",
        "probability": 0.4,
        "revenue_pct": 3.0,
        "operating_profit_pct": 4.0,
        "multiple": 12.0,
        "momentum": "improving",
        "sentiment": "constructive",
        "evidence": ["model"],
    }),
    json.dumps({
        "stance": "bearish",
        "probability": 0.3,
        "revenue_pct": -3.0,
        "operating_profit_pct": -4.0,
        "multiple": 10.0,
        "momentum": "weak",
        "sentiment": "cautious",
        "evidence": ["model"],
    }),
])


class ScriptedLLM:
    def __init__(self, *responses: str):
        self.responses = list(responses)
        self.calls = 0

    def invoke(self, _prompt):
        self.calls += 1
        return SimpleNamespace(content=self.responses.pop(0))


def _state() -> dict:
    return {
        "company_of_interest": "TEST",
        "trade_date": "2026-01-01",
        "market_report": "Technical report.",
        "fundamentals_report": "Fundamental report.",
        "news_report": "",
        "sentiment_report": "",
        "portfolio_context": "",
        "decision_horizon": "3-6 months",
        "research_package": "Model package.",
        "sensitivity_ids": "[]",
        "investment_debate_state": {
            "count": 0,
            "history": "",
            "challenge_history": "",
        },
        "debate_cases": "",
    }


def test_a_review_without_cases_gets_one_focused_retry():
    llm = ScriptedLLM(REVIEW, CASES)

    result = create_adversarial_reviewer(llm)(_state())

    assert llm.calls == 2
    cases = json.loads(result["debate_cases"])
    assert {case["stance"] for case in cases} == {"aggressive", "bearish"}
    assert '{"stance"' in result["investment_debate_state"]["first_review"]


def test_a_failed_case_retry_leaves_the_gap_visible():
    llm = ScriptedLLM(REVIEW, "No cases are available.")

    result = create_adversarial_reviewer(llm)(_state())

    assert llm.calls == 2
    assert result.get("debate_cases") is None


def test_cases_already_in_the_review_are_not_retried():
    llm = ScriptedLLM(REVIEW + "\n\n" + CASES)

    result = create_adversarial_reviewer(llm)(_state())

    assert llm.calls == 1
    cases = json.loads(result["debate_cases"])
    assert {case["stance"] for case in cases} == {"aggressive", "bearish"}
