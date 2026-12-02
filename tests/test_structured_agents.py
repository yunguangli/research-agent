"""Tests for structured-output agents (Trader, Research Manager, Sentiment Analyst).

The Portfolio Manager has its own coverage in tests/test_memory_log.py
(which exercises the full memory-log → PM injection cycle).  This file
covers the parallel schemas, render functions, and graceful-fallback
behavior we added for the Trader, Research Manager, and Sentiment Analyst
so they share the same deterministic output shape.
"""

import importlib
import inspect
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from tradingagents.agents.analysts.sentiment_analyst import create_sentiment_analyst
from tradingagents.agents.managers.research_manager import create_research_manager
from tradingagents.agents.schemas import (
    DecisionConfidence,
    HolderAction,
    NewInvestorAction,
    PortfolioDecision,
    PortfolioRating,
    ResearchPlan,
    SentimentBand,
    SentimentReport,
    TraderProposal,
    render_research_plan,
    render_sentiment_report,
    render_trader_proposal,
)
from tradingagents.agents.trader.trader import create_trader

# ---------------------------------------------------------------------------
# Render functions
# ---------------------------------------------------------------------------


@pytest.mark.unit
class TestRenderTraderProposal:
    def _proposal(self, **overrides):
        base = {
            "new_investor_action": NewInvestorAction.WAIT,
            "holder_action": HolderAction.HOLD,
            "entry_condition": "A close above the 50-day average on volume.",
            "deterioration_condition": "A close below the 200-day average.",
            "evidence_ids": ["tech_close_below_50sma"],
            "confidence": DecisionConfidence.MEDIUM,
        }
        base.update(overrides)
        return TraderProposal(**base)

    def test_the_six_fields_render(self):
        md = render_trader_proposal(self._proposal())

        assert "**New Investor Action**: Wait" in md
        assert "**Holder Action**: Hold" in md
        assert "**Entry Condition**: A close above" in md
        assert "**Deterioration Condition**: A close below" in md
        assert "**Evidence**: tech_close_below_50sma" in md
        assert "**Confidence**: Medium" in md
        assert "FINAL TRANSACTION PROPOSAL: **HOLD**" in md

    def test_no_execution_levels_are_published(self):
        md = render_trader_proposal(
            self._proposal(
                new_investor_action=NewInvestorAction.INITIATE, holder_action=HolderAction.ADD
            )
        )

        for field in ("Entry Price", "Stop Loss", "Position Sizing", "Intent"):
            assert field not in md

    def test_missing_evidence_is_named(self):
        md = render_trader_proposal(self._proposal(evidence_ids=[]))

        assert "**Evidence**: not provided" in md

    def test_the_action_pair_drives_the_legacy_signal_line(self):
        add = render_trader_proposal(
            self._proposal(holder_action=HolderAction.ADD)
        )
        exit_ = render_trader_proposal(
            self._proposal(holder_action=HolderAction.EXIT)
        )
        hold = render_trader_proposal(self._proposal())

        assert "FINAL TRANSACTION PROPOSAL: **BUY**" in add
        assert "FINAL TRANSACTION PROPOSAL: **SELL**" in exit_
        assert "FINAL TRANSACTION PROPOSAL: **HOLD**" in hold


@pytest.mark.unit
class TestRatingAlignment:
    def _decision(self, **overrides):
        base = {
            "rating": PortfolioRating.BUY,
            "executive_summary": "s",
            "investment_thesis": "t",
        }
        base.update(overrides)
        return PortfolioDecision(**base)

    def test_a_reduce_action_turns_a_buy_into_canonical_underweight(self):
        from tradingagents.agents.managers.portfolio_manager import (
            _align_rating_with_holder_action,
        )

        decision = self._decision(existing_holder_action=HolderAction.REDUCE)
        notes = _align_rating_with_holder_action(decision)

        assert decision.rating == PortfolioRating.UNDERWEIGHT
        assert decision.downgrade_applicability == "APPLICABLE"
        assert any("Reduce" in note for note in notes)

    def test_an_exit_reserves_sell_and_needs_no_further_downgrade(self):
        from tradingagents.agents.managers.portfolio_manager import (
            _align_rating_with_holder_action,
        )

        decision = self._decision(
            existing_holder_action=HolderAction.EXIT,
            evidence_to_downgrade=["stale data"],
        )
        _align_rating_with_holder_action(decision)

        assert decision.rating == PortfolioRating.SELL
        assert decision.downgrade_applicability == "ALREADY_AT_LOWEST_RATING"
        assert decision.evidence_to_downgrade is None


@pytest.mark.unit
class TestOptionalCoercion:
    def test_pm_nullish_price_target_coerces_to_none(self):
        d = PortfolioDecision(
            rating=PortfolioRating.OVERWEIGHT,
            executive_summary="s",
            investment_thesis="t",
            price_target="N/A",
        )
        assert d.price_target is None


@pytest.mark.unit
class TestRenderResearchPlan:
    def test_required_fields(self):
        p = ResearchPlan(
            recommendation=PortfolioRating.OVERWEIGHT,
            rationale="Bull case carried; tailwinds intact.",
            strategic_actions="Build position over two weeks; cap at 5%.",
        )
        md = render_research_plan(p)
        assert "**Recommendation**: Overweight" in md
        assert "**Rationale**: Bull case carried" in md
        assert "**Strategic Actions**: Build position" in md

    def test_all_5_tier_ratings_render(self):
        for rating in PortfolioRating:
            p = ResearchPlan(
                recommendation=rating,
                rationale="r",
                strategic_actions="s",
            )
            md = render_research_plan(p)
            assert f"**Recommendation**: {rating.value}" in md


# ---------------------------------------------------------------------------
# Trader agent: structured happy path + fallback
# ---------------------------------------------------------------------------


def _make_trader_state():
    return {
        "company_of_interest": "NVDA",
        "investment_plan": "**Recommendation**: Buy\n**Rationale**: ...\n**Strategic Actions**: ...",
        "market_report": "Current price $189.5; 14-day ATR 4.2; support $178, resistance $196.",
    }


def _structured_trader_llm(captured: dict, proposal: TraderProposal | None = None):
    """Build a MagicMock LLM whose with_structured_output binding captures the
    prompt and returns a real TraderProposal so render_trader_proposal works.
    """
    if proposal is None:
        proposal = TraderProposal(
            new_investor_action=NewInvestorAction.INITIATE, holder_action=HolderAction.ADD,
            entry_condition="A close above the 50-day average.",
            deterioration_condition="A close below the 200-day average.",
            evidence_ids=["tech_close_above_50sma"],
        )
    structured = MagicMock()
    structured.invoke.side_effect = lambda prompt: (
        captured.__setitem__("prompt", prompt) or proposal
    )
    llm = MagicMock()
    llm.with_structured_output.return_value = structured
    return llm


@pytest.mark.unit
def test_structured_fallbacks_from_several_agents_are_merged():
    """The Trader, the manager and the PM can each fall back; none may erase another."""
    from langgraph.graph import END, START, StateGraph

    from tradingagents.agents.state import AgentState

    graph = StateGraph(AgentState)
    graph.add_node("first", lambda state: {"structured_fallbacks": {"Trader": "x"}})
    graph.add_node("second", lambda state: {"structured_fallbacks": {"Portfolio Manager": "y"}})
    graph.add_edge(START, "first")
    graph.add_edge("first", "second")
    graph.add_edge("second", END)
    out = graph.compile().invoke({"messages": [], "structured_fallbacks": {}})
    assert out["structured_fallbacks"] == {"Trader": "x", "Portfolio Manager": "y"}


@pytest.mark.unit
def test_invoke_structured_falls_back_when_result_is_none():
    # A thinking model can answer in plain text, leaving the parser with None.
    # That must fall back to free text, not crash on render(None) (#1051).
    from tradingagents.agents.structured import invoke_structured_or_freetext

    structured = MagicMock()
    structured.invoke.return_value = None
    plain = MagicMock()
    plain.invoke.return_value = MagicMock(content="FREETEXT")

    status: dict = {}
    out = invoke_structured_or_freetext(
        structured, plain, "prompt", render=lambda r: r.rating, agent_name="t",
        status=status,
    )
    assert out == "FREETEXT"
    assert "structured output returned no parsed result" in status["reason"]
    plain.invoke.assert_called_once()


@pytest.mark.unit
class TestTraderAgent:
    def test_structured_path_produces_rendered_markdown(self):
        captured = {}
        proposal = TraderProposal(
            new_investor_action=NewInvestorAction.INITIATE, holder_action=HolderAction.ADD,
            entry_condition="A close above 189.5 with volume expansion.",
            deterioration_condition="A close below 178.0.",
            evidence_ids=["tech_close_above_50sma"],
            confidence=DecisionConfidence.HIGH,
        )
        llm = _structured_trader_llm(captured, proposal)
        trader = create_trader(llm)
        state = _make_trader_state()
        state["portfolio_context"] = "Current position in NVDA: 100 units"
        result = trader(state)
        plan = result["trader_investment_plan"]
        assert "**New Investor Action**: Initiate" in plan
        assert "**Holder Action**: Add" in plan
        assert "**Entry Condition**: A close above 189.5" in plan
        assert "FINAL TRANSACTION PROPOSAL: **BUY**" in plan
        # The same rendered markdown is also added to messages for downstream agents.
        assert plan in result["messages"][0].content

    def test_prompt_includes_investment_plan(self):
        captured = {}
        llm = _structured_trader_llm(captured)
        trader = create_trader(llm)
        trader(_make_trader_state())
        # The investment plan is in the user message of the captured prompt.
        prompt = captured["prompt"]
        assert any("Proposed Investment Plan" in m["content"] for m in prompt)

    def test_prompt_includes_market_report_for_price_levels(self):
        # #1167: the Trader must see the technical market report so entry/stop
        # levels are grounded in real price structure, not just the digested plan.
        captured = {}
        trader = create_trader(_structured_trader_llm(captured))
        trader(_make_trader_state())
        user = " ".join(m["content"] for m in captured["prompt"] if m["role"] == "user")
        system = " ".join(m["content"] for m in captured["prompt"] if m["role"] == "system")
        assert "Technical Market Report:" in user
        assert "14-day ATR 4.2" in user            # the actual report content reached the Trader
        assert "support $178, resistance $196" in user
        assert "Ground concrete price levels" in system

    def test_empty_market_report_omits_the_section_and_grounding(self):
        # #1167: when the market analyst wasn't selected the report is empty, so
        # don't tell the Trader to ground levels in a report it doesn't have.
        captured = {}
        state = _make_trader_state()
        state["market_report"] = ""
        create_trader(_structured_trader_llm(captured))(state)
        text = " ".join(m["content"] for m in captured["prompt"])
        assert "Technical Market Report:" not in text
        assert "Ground concrete price levels" not in text
        assert "Proposed Investment Plan" in text  # still present

    def test_no_portfolio_context_does_not_add_execution_fields(self):
        captured = {}
        proposal = TraderProposal(
            new_investor_action=NewInvestorAction.AVOID, holder_action=HolderAction.EXIT,
            entry_condition="A close below support.",
            deterioration_condition="A close back above resistance.",
        )
        result = create_trader(_structured_trader_llm(captured, proposal))(_make_trader_state())
        plan = result["trader_investment_plan"]
        assert "**Position Sizing**" not in plan
        assert "**Entry Price**" not in plan
        assert "**Stop Loss**" not in plan

    def test_an_unverified_valuation_downgrades_a_buy(self):
        captured = {}
        proposal = TraderProposal(
            new_investor_action=NewInvestorAction.INITIATE, holder_action=HolderAction.ADD,
            entry_condition="A close above 189.5.",
            deterioration_condition="A close below 178.0.",
        )
        state = _make_trader_state()
        state["research_model_source"] = "unavailable"
        plan = create_trader(_structured_trader_llm(captured, proposal))(state)[
            "trader_investment_plan"
        ]
        assert "**New Investor Action**: Wait" in plan
        assert "downgraded to Wait" in plan

    def test_an_unverified_valuation_forces_low_confidence(self):
        from tradingagents.agents.managers.portfolio_manager import create_portfolio_manager
        from tradingagents.agents.schemas import (
            DecisionConfidence,
            PortfolioDecision,
            PortfolioRating,
        )

        decision = PortfolioDecision(
            rating=PortfolioRating.HOLD,
            executive_summary="Hold.",
            investment_thesis="Valuation unverified.",
            confidence=DecisionConfidence.HIGH,
        )
        state = {
            "company_of_interest": "TEST", "trade_date": "2026-01-01",
            "market_report": "m", "sentiment_report": "", "news_report": "",
            "fundamentals_report": "f",
            "investment_debate_state": {"challenge_history": "", "history": ""},
            "investment_plan": "plan", "trader_investment_plan": "trade",
            "risk_debate_state": {
                "history": "", "aggressive_history": "", "conservative_history": "",
                "neutral_history": "", "count": 1, "latest_speaker": "Judge",
                "current_aggressive_response": "", "current_conservative_response": "",
                "current_neutral_response": "",
            },
            "portfolio_context": "", "decision_horizon": "3-6 months",
            "research_model_source": "unavailable",
        }
        result = create_portfolio_manager(
            _pm_llm(decision)
        )(state)
        assert "| Confidence | Low |" in result["final_trade_decision"]

    def test_the_prompt_does_not_map_underweight_to_sell(self):
        captured = {}
        create_trader(_structured_trader_llm(captured))(_make_trader_state())
        text = " ".join(message["content"] for message in captured["prompt"])
        assert "Underweight means reduce an existing long" in text

    def test_falls_back_to_freetext_when_structured_unavailable(self):
        plain_response = (
            "**Action**: Sell\n\nGuidance cut hits margins.\n\n"
            "FINAL TRANSACTION PROPOSAL: **SELL**"
        )
        llm = MagicMock()
        llm.with_structured_output.side_effect = NotImplementedError("provider unsupported")
        llm.invoke.return_value = MagicMock(content=plain_response)
        trader = create_trader(llm)
        result = trader(_make_trader_state())
        assert result["trader_investment_plan"] == plain_response
        # The fallback is visible: the report header can say the proposal was
        # not schema-validated instead of presenting it like a typed decision.
        assert "Trader" in result["structured_fallbacks"]
        assert "structured" in result["structured_fallbacks"]["Trader"]


# ---------------------------------------------------------------------------
# Research Manager agent: structured happy path + fallback
# ---------------------------------------------------------------------------


def _make_rm_state():
    return {
        "company_of_interest": "NVDA",
        "investment_debate_state": {
            "history": "Bull and bear arguments here.",
            "bull_history": "Bull says...",
            "bear_history": "Bear says...",
            "current_response": "",
            "count": 1,
        },
    }


def _pm_llm(decision):
    """An LLM whose structured binding returns the given PortfolioDecision."""
    structured = MagicMock()
    structured.invoke.return_value = decision
    llm = MagicMock()
    llm.with_structured_output.return_value = structured
    return llm


def _structured_rm_llm(captured: dict, plan: ResearchPlan | None = None):
    if plan is None:
        plan = ResearchPlan(
            recommendation=PortfolioRating.HOLD,
            rationale="Balanced view across both sides.",
            strategic_actions="Hold current position; reassess after earnings.",
        )
    structured = MagicMock()
    structured.invoke.side_effect = lambda prompt: (
        captured.__setitem__("prompt", prompt) or plan
    )
    llm = MagicMock()
    llm.with_structured_output.return_value = structured
    return llm


@pytest.mark.unit
class TestResearchManagerAgent:
    def test_structured_path_produces_rendered_markdown(self):
        captured = {}
        plan = ResearchPlan(
            recommendation=PortfolioRating.OVERWEIGHT,
            rationale="Bull case is stronger; AI tailwind intact.",
            strategic_actions="Build position gradually over two weeks.",
        )
        llm = _structured_rm_llm(captured, plan)
        rm = create_research_manager(llm)
        result = rm(_make_rm_state())
        ip = result["investment_plan"]
        # No benchmark: a relative Overweight is not published; the direction stays.
        assert "**Recommendation**: Hold" in ip
        assert "**Absolute view**: Positive" in ip
        assert "**Rationale**: Bull case" in ip

    def test_a_supplied_benchmark_keeps_the_relative_recommendation(self):
        from tradingagents.dataflows.config import set_config

        set_config({"benchmark_ticker": "SPY"})
        captured = {}
        plan = ResearchPlan(
            recommendation=PortfolioRating.OVERWEIGHT,
            rationale="Bull case is stronger.",
            strategic_actions="Build position gradually.",
        )
        result = create_research_manager(_structured_rm_llm(captured, plan))(_make_rm_state())
        assert "**Recommendation**: Overweight" in result["investment_plan"]

    def test_prompt_uses_5_tier_rating_scale(self):
        """With a benchmark, the RM prompt lists all five tiers."""
        from tradingagents.dataflows.config import set_config

        set_config({"benchmark_ticker": "SPY"})
        captured = {}
        llm = _structured_rm_llm(captured)
        rm = create_research_manager(llm)
        rm(_make_rm_state())
        prompt = captured["prompt"]
        for tier in ("Buy", "Overweight", "Hold", "Underweight", "Sell"):
            assert f"**{tier}**" in prompt, f"missing {tier} in prompt"

    def test_falls_back_to_freetext_when_structured_unavailable(self):
        plain_response = "**Recommendation**: Sell\n\n**Rationale**: ...\n\n**Strategic Actions**: ..."
        llm = MagicMock()
        llm.with_structured_output.side_effect = NotImplementedError("provider unsupported")
        llm.invoke.return_value = MagicMock(content=plain_response)
        rm = create_research_manager(llm)
        result = rm(_make_rm_state())
        assert result["investment_plan"] == plain_response


# ---------------------------------------------------------------------------
# Sentiment Analyst: schema, render, structured happy path + fallback
# ---------------------------------------------------------------------------


@pytest.mark.unit
class TestRenderSentimentReport:
    def test_header_contains_band_and_score(self):
        report = SentimentReport(
            overall_band=SentimentBand.BULLISH,
            overall_score=7.2,
            confidence="high",
            narrative="Source breakdown here.",
        )
        md = render_sentiment_report(report)
        assert "**Overall Sentiment:** **Bullish**" in md
        assert "(Score: 7.2/10)" in md

    def test_header_contains_confidence(self):
        report = SentimentReport(
            overall_band=SentimentBand.NEUTRAL,
            overall_score=5.0,
            confidence="low",
            narrative="Limited data.",
        )
        assert "**Confidence:** Low" in render_sentiment_report(report)

    def test_narrative_preserved_in_output(self):
        narrative = "## Breakdown\n\nStockTwits: 70% bullish.\n\n| Signal | Direction |\n|---|---|\n| News | Neutral |"
        report = SentimentReport(
            overall_band=SentimentBand.MILDLY_BULLISH,
            overall_score=6.0,
            confidence="medium",
            narrative=narrative,
        )
        assert narrative in render_sentiment_report(report)

    def test_all_six_bands_render(self):
        for band in SentimentBand:
            report = SentimentReport(
                overall_band=band, overall_score=5.0,
                confidence="medium", narrative="n",
            )
            assert band.value in render_sentiment_report(report)

    def test_score_out_of_range_rejected(self):
        with pytest.raises(ValidationError):
            SentimentReport(
                overall_band=SentimentBand.BULLISH, overall_score=11.0,
                confidence="high", narrative="n",
            )


def _make_sentiment_state():
    return {
        "company_of_interest": "NVDA",
        "trade_date": "2026-01-15",
        "asset_type": "stock",
        "messages": [],
    }


def _structured_sentiment_llm(captured: dict, report: SentimentReport | None = None):
    """MagicMock LLM whose structured binding captures the prompt and returns
    a real SentimentReport so render_sentiment_report works."""
    if report is None:
        report = SentimentReport(
            overall_band=SentimentBand.BULLISH, overall_score=7.5,
            confidence="high",
            narrative="StockTwits 75% bullish. News constructive. Reddit upbeat.",
        )
    structured = MagicMock()
    structured.invoke.side_effect = lambda prompt: (
        captured.__setitem__("prompt", prompt) or report
    )
    llm = MagicMock()
    llm.with_structured_output.return_value = structured
    return llm


@pytest.mark.unit
class TestSentimentAnalystAgent:
    @pytest.fixture(autouse=True)
    def _stub_prefetched_sources(self, monkeypatch):
        """Stub the sources the analyst pre-fetches before prompting.

        create_sentiment_analyst fetches news, StockTwits and Reddit itself, so
        without this these tests hit the live network. A real Reddit 429 then
        backs the fetcher off for a minute per subreddit, which is what turned
        this file into a multi-minute hang.
        """
        from tradingagents.agents.analysts import sentiment_analyst as sentiment

        monkeypatch.setattr(sentiment, "fetch_stocktwits_messages", lambda *a, **k: "st")
        monkeypatch.setattr(sentiment, "fetch_reddit_posts", lambda *a, **k: "rd")
        monkeypatch.setattr(sentiment.get_news, "func", lambda *a, **k: "news", raising=False)

    def test_structured_path_produces_rendered_markdown(self):
        captured = {}
        report = SentimentReport(
            overall_band=SentimentBand.MILDLY_BEARISH, overall_score=4.0,
            confidence="medium", narrative="Mixed signals across sources.",
        )
        analyst = create_sentiment_analyst(_structured_sentiment_llm(captured, report))
        sr = analyst(_make_sentiment_state())["sentiment_report"]
        assert "**Overall Sentiment:** **Mildly Bearish**" in sr
        assert "(Score: 4.0/10)" in sr
        assert "Mixed signals across sources." in sr

    def test_sentiment_report_also_in_messages(self):
        captured = {}
        analyst = create_sentiment_analyst(_structured_sentiment_llm(captured))
        result = analyst(_make_sentiment_state())
        assert len(result["messages"]) == 1
        assert result["sentiment_report"] == result["messages"][0].content

    def test_prompt_contains_ticker(self):
        captured = {}
        create_sentiment_analyst(_structured_sentiment_llm(captured))(_make_sentiment_state())
        assert any("NVDA" in str(m) for m in captured["prompt"])

    def test_falls_back_to_freetext_when_structured_unavailable(self):
        plain = "**Overall Sentiment:** **Bearish** (Score: 3.0/10)\n**Confidence:** Low\n\nLimited data."
        llm = MagicMock()
        llm.with_structured_output.side_effect = NotImplementedError("provider unsupported")
        llm.invoke.return_value = MagicMock(content=plain)
        assert create_sentiment_analyst(llm)(_make_sentiment_state())["sentiment_report"] == plain

    def test_falls_back_to_freetext_when_structured_call_fails(self):
        plain = "Fallback free-text sentiment."
        structured = MagicMock()
        structured.invoke.side_effect = ValueError("bad JSON from model")
        llm = MagicMock()
        llm.with_structured_output.return_value = structured
        llm.invoke.return_value = MagicMock(content=plain)
        assert create_sentiment_analyst(llm)(_make_sentiment_state())["sentiment_report"] == plain


@pytest.mark.unit
@pytest.mark.parametrize("source", [
    pytest.param(lambda: ResearchPlan.model_fields["recommendation"].description, id="ResearchPlan.recommendation"),
    pytest.param(lambda: PortfolioDecision.model_fields["rating"].description, id="PortfolioDecision.rating"),
    pytest.param(lambda: inspect.getsource(create_research_manager), id="research_manager prompt"),
    pytest.param(
        lambda: inspect.getsource(
            importlib.import_module("tradingagents.agents.managers.portfolio_manager")
        ),
        id="portfolio_manager prompt",
    ),
])
def test_conflict_alone_is_not_a_hold_trigger(source):
    # The debate always contains conflicting arguments, so a Hold condition that
    # conflict satisfies fires on every run and swallows directional calls
    # (#1321). All four decision sites must state the same rule.
    text = " ".join(source().split())
    assert "conflict alone is not a reason to Hold" in text or \
        "Conflicting arguments alone are not a reason to Hold" in text
    assert "materially conflicting" not in text


@pytest.mark.unit
@pytest.mark.parametrize("written", ["150-160", "150 to 160", "around 150", "150/160", "~150"])
def test_a_price_written_as_a_range_drops_only_that_field(written):
    """Anything that is not a single number becomes None. Letting it through
    fails the whole decision's validation, and the run falls back to free text,
    losing every other field the model got right."""
    from tradingagents.agents.schemas import PortfolioDecision, PortfolioRating

    decision = PortfolioDecision(rating=PortfolioRating.BUY, executive_summary="s",
                                 investment_thesis="t", price_target=written)
    assert decision.price_target is None


@pytest.mark.unit
def test_a_price_that_is_a_number_survives():
    from tradingagents.agents.schemas import PortfolioDecision, PortfolioRating

    decision = PortfolioDecision(rating=PortfolioRating.BUY, executive_summary="s",
                                 investment_thesis="t", price_target="$1,150.25")
    assert decision.price_target == 1150.25


@pytest.mark.unit
def test_a_field_the_model_did_not_give_says_so():
    """An omitted line and a line never asked for read the same to an analyst."""
    from tradingagents.agents.schemas import PortfolioDecision, PortfolioRating, render_pm_decision

    rendered = render_pm_decision(PortfolioDecision(
        rating=PortfolioRating.HOLD, executive_summary="s", investment_thesis="t"))
    assert "Price Target" in rendered and "not provided" in rendered.lower()


@pytest.mark.unit
def test_the_trader_does_not_publish_execution_levels():
    from tradingagents.agents.schemas import (
        HolderAction,
        NewInvestorAction,
        TraderProposal,
        render_trader_proposal,
    )

    rendered = render_trader_proposal(TraderProposal(
        new_investor_action=NewInvestorAction.WAIT, holder_action=HolderAction.HOLD,
        entry_condition="A close above the 50-day average.",
        deterioration_condition="A close below the 200-day average.",
    ))
    for field in ("Entry Price", "Stop Loss", "Position Sizing", "Intent"):
        assert field not in rendered
    assert rendered.lower().count("not provided") == 1      # evidence only


@pytest.mark.unit
def test_the_decision_framework_is_rendered_separately_from_the_rating():
    from tradingagents.agents.schemas import (
        DecisionConfidence,
        FundamentalView,
        HolderAction,
        NewInvestorAction,
        PortfolioDecision,
        PortfolioRating,
        TimingView,
        ValuationView,
        render_pm_decision,
    )

    decision = PortfolioDecision(
        rating=PortfolioRating.HOLD,
        executive_summary="Hold, no new capital.",
        investment_thesis="Fully valued.",
        fundamental_view=FundamentalView.NEUTRAL,
        valuation_view=ValuationView.FULL,
        technical_timing=TimingView.UNFAVORABLE,
        new_investor_action=NewInvestorAction.WAIT,
        existing_holder_action=HolderAction.HOLD,
        confidence=DecisionConfidence.MEDIUM,
    )
    md = render_pm_decision(decision)
    assert "| Fundamental view | Neutral |" in md
    assert "| Valuation | Full |" in md
    assert "| Technical timing | Unfavorable |" in md
    assert "| New investor | Wait |" in md
    assert "| Existing holder | Hold |" in md
    assert "| Confidence | Medium |" in md


@pytest.mark.unit
def test_the_pm_retries_on_the_minimal_schema_before_free_text():
    from tradingagents.agents.managers.portfolio_manager import create_portfolio_manager
    from tradingagents.agents.schemas import (
        PortfolioDecision,
        PortfolioDecisionMinimal,
        PortfolioRating,
    )

    full = MagicMock()
    full.invoke.side_effect = ValueError("bad json")
    minimal = MagicMock()
    minimal.invoke.return_value = PortfolioDecisionMinimal(
        rating=PortfolioRating.HOLD, executive_summary="Hold, no capital.", investment_thesis=""
    )
    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda schema, **kw: (
        full if schema is PortfolioDecision else minimal
    )
    llm.invoke.return_value = MagicMock(content="FREE TEXT")
    state = {
        "company_of_interest": "TEST", "trade_date": "2026-01-01",
        "market_report": "m", "sentiment_report": "", "news_report": "",
        "fundamentals_report": "f",
        "investment_debate_state": {"challenge_history": "", "history": ""},
        "investment_plan": "plan", "trader_investment_plan": "trade",
        "risk_debate_state": {
            "history": "", "aggressive_history": "", "conservative_history": "",
            "neutral_history": "", "count": 1, "latest_speaker": "Judge",
            "current_aggressive_response": "", "current_conservative_response": "",
            "current_neutral_response": "",
        },
        "portfolio_context": "", "decision_horizon": "3-6 months",
    }

    result = create_portfolio_manager(llm)(state)

    assert "**Rating**: Hold" in result["final_trade_decision"]
    assert "FREE TEXT" not in result["final_trade_decision"]
    assert "minimal schema" in result["structured_fallbacks"]["Portfolio Manager"]


@pytest.mark.unit
def test_the_pm_minimal_fallback_keeps_the_fair_value_range():
    from tradingagents.agents.managers.portfolio_manager import create_portfolio_manager
    from tradingagents.agents.schemas import (
        PortfolioDecision,
        PortfolioDecisionMinimal,
        PortfolioRating,
        ValuationStatus,
    )

    full = MagicMock()
    full.invoke.side_effect = ValueError("bad json")
    minimal = MagicMock()
    minimal.invoke.return_value = PortfolioDecisionMinimal(
        rating=PortfolioRating.HOLD,
        executive_summary="Hold: fair value is close to the price.",
        investment_thesis="Range used.",
        fair_value_low=6304.0,
        fair_value_base=7984.0,
        fair_value_high=9246.0,
        valuation_status=ValuationStatus.RANGE,
    )
    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda schema, **kw: (
        full if schema is PortfolioDecision else minimal
    )
    llm.invoke.return_value = MagicMock(content="FREE TEXT")
    state = {
        "company_of_interest": "TEST", "trade_date": "2026-01-01",
        "market_report": "m", "sentiment_report": "", "news_report": "",
        "fundamentals_report": "f",
        "investment_debate_state": {"challenge_history": "", "history": ""},
        "investment_plan": "plan", "trader_investment_plan": "trade",
        "risk_debate_state": {
            "history": "", "aggressive_history": "", "conservative_history": "",
            "neutral_history": "", "count": 1, "latest_speaker": "Judge",
            "current_aggressive_response": "", "current_conservative_response": "",
            "current_neutral_response": "",
        },
        "portfolio_context": "", "decision_horizon": "3-6 months",
        "research_model_source": "built",
    }

    decision = create_portfolio_manager(llm)(state)["final_trade_decision"]

    assert "**Fair Value**: 6,304–9,246 (base 7,984)" in decision
    assert "**Valuation status**: range" in decision
    assert "Price Target**: not provided" not in decision


@pytest.mark.unit
def test_a_fallback_that_lost_the_range_gets_it_from_the_model_package():
    from tradingagents.agents.managers.portfolio_manager import create_portfolio_manager
    from tradingagents.agents.schemas import (
        PortfolioDecision,
        PortfolioDecisionMinimal,
        PortfolioRating,
    )

    full = MagicMock()
    full.invoke.side_effect = ValueError("bad json")
    minimal = MagicMock()
    minimal.invoke.return_value = PortfolioDecisionMinimal(
        rating=PortfolioRating.HOLD, executive_summary="Hold.", investment_thesis=""
    )
    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda schema, **kw: (
        full if schema is PortfolioDecision else minimal
    )
    llm.invoke.return_value = MagicMock(content="FREE TEXT")
    state = {
        "company_of_interest": "TEST", "trade_date": "2026-01-01",
        "market_report": "m", "sentiment_report": "", "news_report": "",
        "fundamentals_report": "f",
        "investment_debate_state": {"challenge_history": "", "history": ""},
        "investment_plan": "plan", "trader_investment_plan": "trade",
        "risk_debate_state": {
            "history": "", "aggressive_history": "", "conservative_history": "",
            "neutral_history": "", "count": 1, "latest_speaker": "Judge",
            "current_aggressive_response": "", "current_conservative_response": "",
            "current_neutral_response": "",
        },
        "portfolio_context": "", "decision_horizon": "3-6 months",
        "research_model_source": "built",
        "research_package": "- Fair-value range: 6,304-9,246 JPY",
    }

    decision = create_portfolio_manager(llm)(state)["final_trade_decision"]

    assert "**Fair Value**: 6,304–9,246" in decision
    assert "**Valuation status**: range" in decision


@pytest.mark.unit
def test_the_rm_retries_on_the_minimal_schema_before_free_text():
    from tradingagents.agents.managers.research_manager import create_research_manager
    from tradingagents.agents.schemas import (
        PortfolioRating,
        ResearchPlan,
        ResearchPlanMinimal,
    )

    full = MagicMock()
    full.invoke.side_effect = ValueError("bad json")
    minimal = MagicMock()
    minimal.invoke.return_value = ResearchPlanMinimal(
        recommendation=PortfolioRating.HOLD, rationale="Balanced."
    )
    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda schema, **kw: (
        full if schema is ResearchPlan else minimal
    )
    llm.invoke.return_value = MagicMock(content="FREE TEXT")

    result = create_research_manager(llm)(_make_rm_state())

    assert "**Recommendation**: Hold" in result["investment_plan"]
    assert "FREE TEXT" not in result["investment_plan"]
    assert "minimal schema" in result["structured_fallbacks"]["Research Manager"]

@pytest.mark.unit
def test_the_trader_retries_once_then_remains_advisory():
    from langchain_core.messages import AIMessage

    structured = MagicMock()
    structured.invoke.side_effect = ValueError("no parsed result")
    llm = MagicMock()
    llm.with_structured_output.return_value = structured
    llm.invoke.return_value = AIMessage("**Technical Action**: Buy\n\nsomething")

    result = create_trader(llm)(_make_trader_state())

    assert structured.invoke.call_count == 2
    assert result["trader_status"] == "advisory"


@pytest.mark.unit
def test_the_trader_uses_a_plain_json_answer_before_advisory():
    from langchain_core.messages import AIMessage

    payload = {
        "new_investor_action": "Wait",
        "holder_action": "Hold",
        "entry_condition": "A close above the 50-day average on volume.",
        "deterioration_condition": "A close below the 200-day average.",
        "evidence_ids": ["tech_close_below_50sma"],
        "confidence": "Medium",
    }
    structured = MagicMock()
    structured.invoke.side_effect = ValueError("no parsed result")
    llm = MagicMock()
    llm.with_structured_output.return_value = structured
    llm.invoke.return_value = AIMessage(
        "Here is the object:\n```json\n" + str(payload).replace("'", '"') + "\n```"
    )

    result = create_trader(llm)(_make_trader_state())

    assert result["trader_status"] == "structured"
    assert "50-day average" in result["trader_investment_plan"]


@pytest.mark.unit
def test_the_trader_recovers_on_the_second_structured_attempt():
    proposal = TraderProposal(
        new_investor_action=NewInvestorAction.INITIATE, holder_action=HolderAction.ADD,
        entry_condition="A close above the 50-day average.",
        deterioration_condition="A close below the 200-day average.",
    )
    structured = MagicMock()
    structured.invoke.side_effect = [ValueError("no parsed result"), proposal]
    llm = MagicMock()
    llm.with_structured_output.return_value = structured

    result = create_trader(llm)(_make_trader_state())

    assert structured.invoke.call_count == 2
    assert result["trader_status"] == "structured"
    assert "**New Investor Action**: Initiate" in result["trader_investment_plan"]

@pytest.mark.unit
def test_pm_audit_conditions_use_the_structured_decision():
    """The PM should not have to repeat conditions in the audit dict."""
    from tradingagents.agents.managers.portfolio_manager import _audit_conditions
    from tradingagents.agents.schemas import RatingChangeTrigger

    decision = PortfolioDecision(
        rating=PortfolioRating.BUY,
        executive_summary="s",
        investment_thesis="t",
        time_horizon="3-6 months",
        thesis_invalidation=["gross margin below 36%"],
        rating_change_triggers=[
            RatingChangeTrigger(
                direction="UPGRADE",
                metric="gross margin",
                comparator="ABOVE",
                threshold=39,
                unit="%",
                period="Q1 2027",
            ),
            RatingChangeTrigger(
                direction="DOWNGRADE",
                metric="gross margin",
                comparator="BELOW",
                threshold=36,
                unit="%",
                period="Q4 2026",
            ),
        ],
    )
    conditions = _audit_conditions(decision, {"decision_horizon": "3-6 months"})
    assert conditions["horizon"] == "3-6 months"
    assert any(
        "gross margin ABOVE 39%" in text
        for text in conditions["confirmation_conditions"]
    )
    assert "gross margin below 36%" in conditions["invalidation_conditions"]
    assert any(
        "gross margin BELOW 36%" in text
        for text in conditions["invalidation_conditions"]
    )

@pytest.mark.unit
def test_a_sizing_disclaimer_is_moved_out_of_downgrade_evidence():
    from tradingagents.agents.managers.portfolio_manager import _move_sizing_disclaimers

    decision = PortfolioDecision(
        rating=PortfolioRating.HOLD,
        executive_summary="s",
        investment_thesis="t",
        downgrade_evidence=[
            "Exposure guidance is qualitative: no exact position size can be "
            "determined without portfolio weight, cost basis or mandate."
        ],
    )
    _move_sizing_disclaimers(decision)
    assert decision.downgrade_evidence == []
    assert "position size" in decision.position_size_constraint
