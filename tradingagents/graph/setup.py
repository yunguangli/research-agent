import logging
from collections import Counter
from typing import Any, TypedDict

from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import RetryPolicy

from tradingagents.agents import (
    create_adversarial_reviewer,
    create_aggressive_debator,
    create_conservative_debator,
    create_fundamentals_analyst,
    create_market_analyst,
    create_neutral_debator,
    create_news_analyst,
    create_portfolio_manager,
    create_research_manager,
    create_sentiment_analyst,
    create_trader,
)
from tradingagents.agents.analysts.turn import WRAP_UP
from tradingagents.agents.state import AgentState
from tradingagents.agents.tools import CORPUS_TOOLS
from tradingagents.dataflows.vendors.research_corpus import research_dir_from_env

from .analyst_execution import build_analyst_execution_plan
from .conditional_logic import ConditionalLogic

logger = logging.getLogger(__name__)


def _is_transient_llm_error(exc: Exception) -> bool:
    """Retry provider capacity/transport failures, never request errors.

    A 429 from a provider (OpenRouter surfaces upstream overload as one) or a
    5xx is transient: the same request usually succeeds after a short backoff.
    A 400/401/404 is not — retrying only burns time and tokens. LangGraph's
    default policy retries every ``Exception`` outside a small blacklist, which
    would include a 400; this keeps the retry budget for the failures that heal.
    """
    try:
        import openai
    except ImportError:  # pragma: no cover - openai is a runtime dependency
        openai = None
    if openai is not None and isinstance(
        exc,
        (
            openai.RateLimitError,
            openai.APIConnectionError,
            openai.APITimeoutError,
            openai.InternalServerError,
        ),
    ):
        return True
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status == 429 or 500 <= status < 600
    name = type(exc).__name__
    if any(token in name for token in ("RateLimit", "InternalServer", "APIConnection", "Timeout")):
        return True
    return isinstance(exc, (ConnectionError, TimeoutError))


# A node-level retry sits above the provider SDK's own retry budget: a 429 that
# outlives the SDK's backoff is retried here with the same exponential spacing,
# so a burst of provider throttling no longer aborts the run (#1091).
LLM_RETRY_POLICY = RetryPolicy(
    max_attempts=5,
    initial_interval=2.0,
    backoff_factor=2.0,
    max_interval=60.0,
    jitter=True,
    retry_on=_is_transient_llm_error,
)

# Every target a shared conditional router can return. Each edge driven by the
# router maps all of them, so a fall-through return (e.g. under prompt/i18n/
# refactor drift in the speaker labels) can never hit a missing path_map entry
# and crash LangGraph mid-run (#1088).
DEBATE_PATH_MAP = {
    "Adversarial Reviewer": "Adversarial Reviewer",
    "Research Manager": "Research Manager",
}
RISK_ANALYSIS_PATH_MAP = {
    "Aggressive Analyst": "Aggressive Analyst",
    "Conservative Analyst": "Conservative Analyst",
    "Neutral Analyst": "Neutral Analyst",
    "Portfolio Manager": "Portfolio Manager",
}


def _tools_or_done(state) -> str:
    """Route an analyst's turn: run its tool calls, or finish with its report."""
    return "tools" if state["messages"][-1].tool_calls else END


def _analyst_graph(spec, agent, max_tool_rounds: int, tools=None):
    """One analyst as a graph of its own: the model and its tools, on a private message history.

    It returns only its report, so analysts running side by side never write the
    same key, and its tool calls never reach the other analysts' messages. After
    ``max_tool_rounds`` rounds of tool calls it is told to write its report, and
    that turn ends it whatever it answers, so a model that keeps calling tools
    cannot run the graph into its recursion limit (#1420).

    ``tools`` overrides the analyst's default set, which is how the optional
    research-corpus tools are added to the fundamentals analyst alone.
    """
    tool_list = list(tools if tools is not None else spec.tools)
    output = TypedDict(
        f"{spec.key.capitalize()}Report",
        {spec.report_key: str, **dict(spec.extra_output)},
    )
    graph = StateGraph(AgentState, output_schema=output)
    graph.add_node("agent", agent, retry_policy=LLM_RETRY_POLICY)
    graph.add_edge(START, "agent")
    if not tool_list:
        graph.add_edge("agent", END)
        return graph.compile()

    def calls(messages):
        return [call["name"] for m in messages for call in (getattr(m, "tool_calls", None) or [])]

    def rounds(messages) -> int:
        return sum(1 for m in messages if getattr(m, "tool_calls", None))

    def more_or_wrap_up(state) -> str:
        return "wrap_up" if rounds(state["messages"]) >= max_tool_rounds else "agent"

    def wrap_up(state):
        repeated = ", ".join(f"{name} x{n}" for name, n in Counter(calls(state["messages"])).most_common())
        logger.warning("%s used its %d tool rounds (%s); asking for its report",
                       spec.agent_node, max_tool_rounds, repeated)
        return agent({**state, "messages": [*state["messages"], HumanMessage(WRAP_UP)]})

    graph.add_node("tools", ToolNode(tool_list), retry_policy=LLM_RETRY_POLICY)
    graph.add_node("wrap_up", wrap_up, retry_policy=LLM_RETRY_POLICY)
    graph.add_conditional_edges("agent", _tools_or_done, ["tools", END])
    graph.add_conditional_edges("tools", more_or_wrap_up, ["agent", "wrap_up"])
    graph.add_edge("wrap_up", END)
    return graph.compile()


class GraphSetup:
    """Handles the setup and configuration of the agent graph."""

    def __init__(
        self,
        quick_thinking_llm: Any,
        deep_thinking_llm: Any,
        conditional_logic: ConditionalLogic,
        max_tool_rounds: int,
        fundamentals_review_llm: Any = None,
    ):
        """Initialize with required components."""
        self.quick_thinking_llm = quick_thinking_llm
        self.deep_thinking_llm = deep_thinking_llm
        self.fundamentals_review_llm = fundamentals_review_llm
        self.conditional_logic = conditional_logic
        self.max_tool_rounds = max_tool_rounds

    def setup_graph(
        self, selected_analysts=("market", "social", "news", "fundamentals"), memory_node=None,
        repair_hook=None,
    ):
        """Set up and compile the agent workflow graph.

        Args:
            selected_analysts (list): List of analyst types to include. Options are:
                - "market": Market analyst
                - "social": Sentiment analyst
                - "news": News analyst
                - "fundamentals": Fundamentals analyst
            memory_node: Node that settles past decisions and returns the run's
                ``past_context``. It runs alongside the analysts.
        """
        plan = build_analyst_execution_plan(selected_analysts)

        # The research corpus is opt-in: with no directory configured the
        # fundamentals analyst gets exactly the tools it had before.
        research_root = research_dir_from_env()
        corpus_tools = list(CORPUS_TOOLS) if research_root is not None else []

        analyst_factories = {
            "market": lambda: create_market_analyst(self.quick_thinking_llm),
            "social": lambda: create_sentiment_analyst(self.quick_thinking_llm),
            "news": lambda: create_news_analyst(self.quick_thinking_llm),
            "fundamentals": lambda tools=None: create_fundamentals_analyst(
                self.quick_thinking_llm,
                tools=tools,
                review_llm=self.fundamentals_review_llm,
            ),
        }

        adversarial_reviewer_node = create_adversarial_reviewer(self.quick_thinking_llm)
        if repair_hook is not None:
            # The repair gate runs at the reviewer's entry, so the graph keeps its
            # nodes and edges: the reviewer sees the repaired package, and the
            # repair's state updates are returned alongside the review.
            reviewer_node = adversarial_reviewer_node

            def reviewer_with_repair(state):
                updates = repair_hook(state) or {}
                result = reviewer_node({**state, **updates}) or {}
                return {**updates, **result}

            adversarial_reviewer_node = reviewer_with_repair
        research_manager_node = create_research_manager(self.deep_thinking_llm)
        trader_node = create_trader(self.quick_thinking_llm)

        aggressive_analyst = create_aggressive_debator(self.quick_thinking_llm)
        neutral_analyst = create_neutral_debator(self.quick_thinking_llm)
        conservative_analyst = create_conservative_debator(self.quick_thinking_llm)
        portfolio_manager_node = create_portfolio_manager(self.deep_thinking_llm)

        workflow = StateGraph(AgentState)

        for spec in plan.specs:
            extra = corpus_tools if spec.key == "fundamentals" else []
            tools = [*spec.tools, *extra]
            if spec.key == "fundamentals":
                agent = analyst_factories[spec.key](tools=tools)
            else:
                agent = analyst_factories[spec.key]()
            # The analyst's own subgraph retries its LLM call internally; retrying
            # the whole subgraph here would multiply the attempts (5x5) and re-run
            # every tool call, so the outer node stays unretried.
            workflow.add_node(
                spec.agent_node,
                _analyst_graph(spec, agent, self.max_tool_rounds, tools),
            )

        workflow.add_node("Adversarial Reviewer", adversarial_reviewer_node, retry_policy=LLM_RETRY_POLICY)
        workflow.add_node("Research Manager", research_manager_node, retry_policy=LLM_RETRY_POLICY)
        workflow.add_node("Trader", trader_node, retry_policy=LLM_RETRY_POLICY)
        workflow.add_node("Aggressive Analyst", aggressive_analyst, retry_policy=LLM_RETRY_POLICY)
        workflow.add_node("Neutral Analyst", neutral_analyst, retry_policy=LLM_RETRY_POLICY)
        workflow.add_node("Conservative Analyst", conservative_analyst, retry_policy=LLM_RETRY_POLICY)
        workflow.add_node("Portfolio Manager", portfolio_manager_node, retry_policy=LLM_RETRY_POLICY)

        # The analysts work at the same time; the research debate starts once
        # every one of them has filed its report. The memory log settles past
        # decisions alongside them: only the Portfolio Manager reads its lessons.
        first_steps = [spec.agent_node for spec in plan.specs]
        if memory_node is not None:
            workflow.add_node("Memory Log", memory_node, retry_policy=LLM_RETRY_POLICY)
            first_steps.append("Memory Log")
        for node in first_steps:
            workflow.add_edge(START, node)
        workflow.add_edge(first_steps, "Adversarial Reviewer")

        # The single review edge shares the complete DEBATE_PATH_MAP (#1088).
        workflow.add_conditional_edges(
            "Adversarial Reviewer",
            self.conditional_logic.should_continue_debate,
            DEBATE_PATH_MAP,
        )
        workflow.add_edge("Research Manager", "Trader")
        workflow.add_edge("Trader", "Aggressive Analyst")
        # All three risk edges share the complete RISK_ANALYSIS_PATH_MAP (#1088).
        for risk_node in ("Aggressive Analyst", "Conservative Analyst", "Neutral Analyst"):
            workflow.add_conditional_edges(
                risk_node,
                self.conditional_logic.should_continue_risk_analysis,
                RISK_ANALYSIS_PATH_MAP,
            )

        workflow.add_edge("Portfolio Manager", END)

        return workflow
