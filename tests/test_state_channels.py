"""Declared state channels: a node update must survive LangGraph's state filter.

LangGraph silently drops a key a node writes when the state schema does not
declare it. Two real failures came from that: the Portfolio Manager's typed
actions (and its advisory flag) never reached the report or the decision-process
check, and the Fundamentals reviewer's status never left the analyst subgraph.
These tests pin both channels so a new node output cannot regress the same way.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from tradingagents.agents.state import AgentState
from tradingagents.graph.analyst_execution import ANALYST_NODE_SPECS
from tradingagents.graph.setup import _analyst_graph


def test_the_portfolio_manager_action_channels_survive_a_graph_step():
    update = {
        "action_status": "advisory",
        "new_investor_action": "Wait",
        "holder_action": "Hold",
        "technical_timing": "Unfavorable",
        "fundamental_view": "Positive",
        "valuation_view": "Fair",
        "decision_confidence": "Medium",
        "decision_time_horizon": "3-6 months",
        "decision_entry_condition": "A close above the SMA cluster.",
    }

    def node(state):
        return dict(update)

    graph = StateGraph(AgentState)
    graph.add_node("node", node)
    graph.add_edge(START, "node")
    graph.add_edge("node", END)

    out = graph.compile().invoke({"messages": []})

    assert {key: out.get(key) for key in update} == update


def test_the_fundamentals_review_channels_leave_the_analyst_subgraph():
    spec = ANALYST_NODE_SPECS["fundamentals"]

    def agent(state):
        return {
            "messages": [],
            "fundamentals_report": "report",
            "segment_evidence": "{}",
            "segment_evidence_source": "STRUCTURED",
            "segment_evidence_schema_missing": False,
            "segment_evidence_retry": "{}",
            "fundamentals_cache_status": "MISS",
            "fundamentals_review_status": "REVISED",
            "fundamentals_review_model": "openrouter/qwen/qwen4-max",
            "fundamentals_review": "diagnostics",
        }

    out = _analyst_graph(spec, agent, 3, tools=[]).invoke({"messages": []})

    assert out["fundamentals_review_status"] == "REVISED"
    assert out["fundamentals_review_model"] == "openrouter/qwen/qwen4-max"
    assert out["fundamentals_review"] == "diagnostics"
