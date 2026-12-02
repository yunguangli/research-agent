"""A transient provider failure retries the node instead of aborting the run.

The CLI run died on a 429 from OpenRouter during the Adversarial Reviewer.
The provider SDK retries by default, but its budget is small and a burst of
throttling can outlive it. These tests pin the node-level policy that sits
above the SDK: transient errors retry, request errors do not.
"""

from __future__ import annotations

from types import SimpleNamespace

import openai
import pytest

from tradingagents.graph import setup as graph_setup_module
from tradingagents.graph.conditional_logic import ConditionalLogic
from tradingagents.graph.setup import LLM_RETRY_POLICY, GraphSetup, _is_transient_llm_error


def _response(status_code: int):
    return SimpleNamespace(
        status_code=status_code,
        headers={},
        request=SimpleNamespace(method="POST", url="https://openrouter.ai/api/v1"),
    )


def _error(cls, status_code: int, message: str):
    return cls(message, response=_response(status_code), body=None)


def test_rate_limit_is_retried():
    assert _is_transient_llm_error(_error(openai.RateLimitError, 429, "429 provider returned error")) is True


def test_server_error_is_retried():
    assert _is_transient_llm_error(_error(openai.InternalServerError, 500, "500")) is True


def test_connection_error_is_retried():
    assert _is_transient_llm_error(openai.APIConnectionError(request=None)) is True


def test_bad_request_is_not_retried():
    assert _is_transient_llm_error(_error(openai.BadRequestError, 400, "400")) is False


def test_authentication_error_is_not_retried():
    assert _is_transient_llm_error(_error(openai.AuthenticationError, 401, "401")) is False


def test_plain_value_error_is_not_retried():
    assert _is_transient_llm_error(ValueError("bad schema")) is False


def test_retry_policy_is_bounded_and_backs_off():
    assert LLM_RETRY_POLICY.max_attempts == 5
    assert LLM_RETRY_POLICY.initial_interval == 2.0
    assert LLM_RETRY_POLICY.backoff_factor == 2.0
    assert LLM_RETRY_POLICY.max_interval == 60.0


def test_every_outer_node_carries_the_policy(monkeypatch):
    monkeypatch.setattr(graph_setup_module, "_analyst_graph", lambda *a, **k: lambda state: {})
    workflow = GraphSetup(object(), object(), ConditionalLogic(), max_tool_rounds=5).setup_graph(
        ("market", "fundamentals")
    )
    for name in (
        "Adversarial Reviewer",
        "Research Manager",
        "Trader",
        "Aggressive Analyst",
        "Neutral Analyst",
        "Conservative Analyst",
        "Portfolio Manager",
    ):
        assert workflow.nodes[name].retry_policy is LLM_RETRY_POLICY, name


def test_memory_log_carries_the_policy(monkeypatch):
    monkeypatch.setattr(graph_setup_module, "_analyst_graph", lambda *a, **k: lambda state: {})
    workflow = GraphSetup(object(), object(), ConditionalLogic(), max_tool_rounds=5).setup_graph(
        ("market",), memory_node=lambda state: {}
    )
    assert workflow.nodes["Memory Log"].retry_policy is LLM_RETRY_POLICY


def test_analyst_subgraph_retries_its_own_llm_call():
    from tradingagents.graph.analyst_execution import ANALYST_NODE_SPECS

    spec = ANALYST_NODE_SPECS["market"]
    graph = graph_setup_module._analyst_graph(spec, lambda state: {}, max_tool_rounds=2)
    policies = graph.nodes["agent"].retry_policy
    if not isinstance(policies, tuple):
        policies = (policies,)
    assert LLM_RETRY_POLICY in policies


def test_a_rate_limited_node_is_retried_until_it_succeeds():
    """The policy's wiring is real: a 429 on the first two calls is retried."""
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import RetryPolicy

    calls = {"n": 0}

    def flaky(state):
        calls["n"] += 1
        if calls["n"] < 3:
            raise _error(openai.RateLimitError, 429, "429 provider returned error")
        return {"ok": True}

    fast = RetryPolicy(
        max_attempts=3,
        initial_interval=0.01,
        backoff_factor=1.0,
        max_interval=0.01,
        jitter=False,
        retry_on=_is_transient_llm_error,
    )
    graph = StateGraph(dict)
    graph.add_node("flaky", flaky, retry_policy=fast)
    graph.add_edge(START, "flaky")
    graph.add_edge("flaky", END)
    result = graph.compile().invoke({})
    assert result["ok"] is True
    assert calls["n"] == 3


def test_a_bad_request_is_not_retried():
    """A 400 is deterministic: the node fails once and the run stops."""
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import RetryPolicy

    calls = {"n": 0}

    def broken(state):
        calls["n"] += 1
        raise _error(openai.BadRequestError, 400, "400")

    fast = RetryPolicy(
        max_attempts=3,
        initial_interval=0.01,
        backoff_factor=1.0,
        max_interval=0.01,
        jitter=False,
        retry_on=_is_transient_llm_error,
    )
    graph = StateGraph(dict)
    graph.add_node("broken", broken, retry_policy=fast)
    graph.add_edge(START, "broken")
    graph.add_edge("broken", END)
    with pytest.raises(openai.BadRequestError):
        graph.compile().invoke({})
    assert calls["n"] == 1
