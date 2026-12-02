"""Reasoning effort: one provider-neutral default, sent where the model accepts it.

A thinking model can spend the whole completion budget on reasoning and return
empty content (``finish_reason=length``). The effort level bounds that share,
and a model whose published effort list excludes the configured value keeps its
own default instead of rejecting the request.
"""

from __future__ import annotations

import pytest
from langchain_core.messages import HumanMessage

import tradingagents.default_config as default_config_module
from tradingagents.llm_clients.factory import (
    build_llm_kwargs,
    create_review_client,
    create_tier_client,
)
from tradingagents.llm_clients.openai_client import OpenAIClient


def _config_with_env(monkeypatch, **overrides):
    for key in list(default_config_module._ENV_OVERRIDES):
        monkeypatch.delenv(key, raising=False)
    for key, value in overrides.items():
        monkeypatch.setenv(key, value)
    return default_config_module.build_default_config()


def test_the_default_is_medium(monkeypatch):
    config = _config_with_env(monkeypatch)

    assert config["reasoning_effort"] == "medium"


def test_the_environment_overrides_the_default(monkeypatch):
    config = _config_with_env(monkeypatch, TRADINGAGENTS_REASONING_EFFORT="low")

    assert config["reasoning_effort"] == "low"


def test_openrouter_receives_the_neutral_effort(monkeypatch):
    config = _config_with_env(monkeypatch)

    kwargs = build_llm_kwargs({**config, "llm_provider": "openrouter"})

    assert kwargs["reasoning_effort"] == "medium"


def test_a_misconfigured_effort_fails_at_startup():
    with pytest.raises(ValueError, match="reasoning_effort must be one of"):
        build_llm_kwargs(
            {"llm_provider": "openrouter", "reasoning_effort": "medum"}
        )


def test_the_effort_is_normalised():
    kwargs = build_llm_kwargs(
        {"llm_provider": "openrouter", "reasoning_effort": " LOW "}
    )

    assert kwargs["reasoning_effort"] == "low"


def test_the_openai_specific_key_wins_where_it_applies(monkeypatch):
    config = _config_with_env(monkeypatch, TRADINGAGENTS_OPENAI_REASONING_EFFORT="high")

    kwargs = build_llm_kwargs({**config, "llm_provider": "openai"})

    assert kwargs["reasoning_effort"] == "high"


def test_anthropic_and_google_keep_their_own_knobs(monkeypatch):
    config = _config_with_env(monkeypatch)

    assert "reasoning_effort" not in build_llm_kwargs({**config, "llm_provider": "anthropic"})
    assert "reasoning_effort" not in build_llm_kwargs({**config, "llm_provider": "google"})


def test_the_quick_tier_can_override_the_global_effort(monkeypatch):
    config = _config_with_env(monkeypatch)
    config.update(
        {
            "llm_provider": "openrouter",
            "quick_think_llm": "x-ai/grok-4.7",
            "backend_url": "https://openrouter.ai/api/v1",
            "quick_reasoning_effort": "low",
        }
    )

    client = create_tier_client(config, "quick")

    assert client.kwargs["reasoning_effort"] == "low"


def test_the_reviewer_keeps_its_own_effort(monkeypatch):
    config = _config_with_env(monkeypatch)
    config.update(
        {
            "llm_provider": "openrouter",
            "deep_think_llm": "x-ai/grok-4.7",
            "backend_url": "https://openrouter.ai/api/v1",
            "fundamentals_review_provider": "openrouter",
            "fundamentals_review_llm": "qwen/qwen4-max",
            "fundamentals_review_backend_url": "https://openrouter.ai/api/v1",
            "reasoning_effort": "high",
        }
    )

    client = create_review_client(config)

    # The reviewer reasons at its own configured level, not the writer's...
    assert client.kwargs["reasoning_effort"] == "medium"
    # ...and carries no output ceiling of its own.
    assert "max_tokens" not in client.kwargs


def _client(monkeypatch, model: str, effort: str) -> OpenAIClient:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    return OpenAIClient(
        model,
        "https://openrouter.ai/api/v1",
        provider="openrouter",
        reasoning_effort=effort,
    )


def test_openrouter_payload_carries_the_effort_as_a_reasoning_object(monkeypatch):
    llm = _client(monkeypatch, "acme/some-reasoner", "medium").get_llm()

    payload = llm._get_request_payload([HumanMessage(content="hi")])

    assert payload["extra_body"]["reasoning"]["effort"] == "medium"


def test_deepseek_receives_the_default_effort(monkeypatch):
    # OpenRouter accepts the value even where the model's published effort list
    # omits it (verified live: it returns 200, not 400).
    llm = _client(monkeypatch, "deepseek/deepseek-v4.1-flash-1017", "medium").get_llm()

    payload = llm._get_request_payload([HumanMessage(content="hi")])

    assert payload["extra_body"]["reasoning"]["effort"] == "medium"


def test_a_supported_effort_is_sent_to_deepseek(monkeypatch):
    llm = _client(monkeypatch, "deepseek/deepseek-v4.1-flash-1017", "low").get_llm()

    payload = llm._get_request_payload([HumanMessage(content="hi")])

    assert payload["extra_body"]["reasoning"]["effort"] == "low"


@pytest.mark.parametrize("effort", ["max", "high", "low", "none"])
def test_every_published_deepseek_effort_is_accepted(monkeypatch, effort):
    llm = _client(monkeypatch, "deepseek/deepseek-v4.1-flash-1017", effort).get_llm()

    payload = llm._get_request_payload([HumanMessage(content="hi")])

    assert payload["extra_body"]["reasoning"]["effort"] == effort
