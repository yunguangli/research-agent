"""Tests for TRADINGAGENTS_* env-var overlay onto DEFAULT_CONFIG."""

from __future__ import annotations

import os

import pytest

import tradingagents.default_config as default_config_module


def _config_with_env(monkeypatch, **overrides):
    """The defaults as the environment given here would set them."""
    for key in list(default_config_module._ENV_OVERRIDES):
        monkeypatch.delenv(key, raising=False)
    for key, val in overrides.items():
        monkeypatch.setenv(key, val)
    return default_config_module.build_default_config()


def test_no_env_uses_built_in_defaults(monkeypatch):
    config = _config_with_env(monkeypatch)
    assert config["llm_provider"] == "openai"
    assert config["deep_think_llm"] == "gpt-6-sol"
    assert config["quick_think_llm"] == "gpt-6-luna"
    assert config["backend_url"] is None
    assert config["max_debate_rounds"] == 1
    assert config["checkpoint_enabled"] is False


def test_string_overrides(monkeypatch):
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_LLM_PROVIDER="google",
        TRADINGAGENTS_DEEP_THINK_LLM="gemini-3-pro-preview",
        TRADINGAGENTS_QUICK_THINK_LLM="gemini-3-flash-preview",
        TRADINGAGENTS_LLM_BACKEND_URL="https://example.invalid/v1",
        TRADINGAGENTS_OUTPUT_LANGUAGE="Chinese",
    )
    assert config["llm_provider"] == "google"
    assert config["deep_think_llm"] == "gemini-3-pro-preview"
    assert config["quick_think_llm"] == "gemini-3-flash-preview"
    assert config["backend_url"] == "https://example.invalid/v1"
    assert config["output_language"] == "Chinese"


def test_decision_horizon_defaults_and_overrides(monkeypatch):
    """Optional question with a default: unset keeps 3-6 months, the env var
    answers it for automation (and skips the CLI's Step 9)."""
    config = _config_with_env(monkeypatch)
    assert config["decision_horizon"] == "3-6 months"
    config = _config_with_env(monkeypatch, TRADINGAGENTS_DECISION_HORIZON="intraday")
    assert config["decision_horizon"] == "intraday"


def test_int_coercion(monkeypatch):
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_MAX_DEBATE_ROUNDS="3",
        TRADINGAGENTS_MAX_RISK_ROUNDS="2",
    )
    assert config["max_debate_rounds"] == 3
    assert isinstance(config["max_debate_rounds"], int)
    assert config["max_risk_discuss_rounds"] == 2
    assert isinstance(config["max_risk_discuss_rounds"], int)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("true", True), ("True", True), ("1", True), ("yes", True), ("on", True),
        ("false", False), ("False", False), ("0", False), ("no", False), ("off", False),
    ],
)
def test_bool_coercion(monkeypatch, raw, expected):
    config = _config_with_env(monkeypatch, TRADINGAGENTS_CHECKPOINT_ENABLED=raw)
    assert config["checkpoint_enabled"] is expected


def test_reasoning_thinking_overrides(monkeypatch):
    """The provider reasoning/thinking knobs are env-configurable (non-interactive runs)."""
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_OPENAI_REASONING_EFFORT="high",
        TRADINGAGENTS_GOOGLE_THINKING_LEVEL="minimal",
        TRADINGAGENTS_ANTHROPIC_EFFORT="low",
    )
    assert config["openai_reasoning_effort"] == "high"
    assert config["google_thinking_level"] == "minimal"
    assert config["anthropic_effort"] == "low"


def test_reasoning_effort_defaults_to_none(monkeypatch):
    """Unset reasoning/thinking knobs stay None so each provider uses its own default."""
    config = _config_with_env(monkeypatch)
    assert config["openai_reasoning_effort"] is None
    assert config["google_thinking_level"] is None
    assert config["anthropic_effort"] is None


def test_empty_env_value_is_passthrough(monkeypatch):
    """Empty TRADINGAGENTS_* values must not clobber the built-in default."""
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_LLM_PROVIDER="",
        TRADINGAGENTS_MAX_DEBATE_ROUNDS="",
    )
    assert config["llm_provider"] == "openai"
    assert config["max_debate_rounds"] == 1


def test_empty_path_value_keeps_the_default_path(monkeypatch):
    """.env.example lists the path variables blank; uncommenting one made the
    path empty, and the graph failed creating its directories."""
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_RESULTS_DIR="",
        TRADINGAGENTS_CACHE_DIR="",
        TRADINGAGENTS_MEMORY_LOG_PATH="",
    )
    home = default_config_module._TRADINGAGENTS_HOME
    assert config["results_dir"] == os.path.join(home, "logs")
    assert config["data_cache_dir"] == os.path.join(home, "cache")
    assert config["memory_log_path"] == os.path.join(home, "memory", "trading_memory.md")


def test_invalid_int_raises(monkeypatch):
    """Garbage int values should surface a ValueError at import, not silently misconfigure."""
    monkeypatch.setenv("TRADINGAGENTS_MAX_DEBATE_ROUNDS", "not-a-number")
    with pytest.raises(ValueError, match="TRADINGAGENTS_MAX_DEBATE_ROUNDS"):
        default_config_module.build_default_config()


@pytest.mark.parametrize("bad", ["treu", "flase", "maybe", "2", "enabled"])
def test_invalid_bool_raises(monkeypatch, bad):
    """A misspelled boolean must fail loudly (like ints) instead of silently False."""
    monkeypatch.setenv("TRADINGAGENTS_CHECKPOINT_ENABLED", bad)
    with pytest.raises(ValueError, match="TRADINGAGENTS_CHECKPOINT_ENABLED"):
        default_config_module.build_default_config()


def test_unknown_env_var_is_ignored(monkeypatch):
    """Env vars outside _ENV_OVERRIDES must not bleed into DEFAULT_CONFIG."""
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_NONEXISTENT_KEY="oops",
    )
    assert "nonexistent_key" not in config


def test_vendor_chains_can_be_overridden_per_category(monkeypatch):
    """Dropping Yahoo for prices and fundamentals while keeping it for news."""
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_DATA_VENDORS=(
            '{"core_stock_apis": "alpha_vantage", "technical_indicators": "alpha_vantage",'
            ' "fundamental_data": "sec_edgar", "news_data": "yfinance"}'
        ),
    )
    assert config["data_vendors"]["core_stock_apis"] == "alpha_vantage"
    assert config["data_vendors"]["technical_indicators"] == "alpha_vantage"
    assert config["data_vendors"]["fundamental_data"] == "sec_edgar"
    assert config["data_vendors"]["news_data"] == "yfinance"
    assert config["data_vendors"]["prediction_markets"] == "polymarket"   # untouched


def test_a_single_method_can_override_its_category(monkeypatch):
    config = _config_with_env(
        monkeypatch, TRADINGAGENTS_TOOL_VENDORS='{"get_news": "alpha_vantage"}'
    )
    assert config["tool_vendors"]["get_news"] == "alpha_vantage"


def test_invalid_vendor_json_fails_loudly(monkeypatch):
    monkeypatch.setenv("TRADINGAGENTS_DATA_VENDORS", "{not json")
    with pytest.raises(ValueError, match="TRADINGAGENTS_DATA_VENDORS"):
        default_config_module.build_default_config()


def test_vendor_env_is_ignored_when_unset(monkeypatch):
    config = _config_with_env(monkeypatch)
    assert config["data_vendors"]["core_stock_apis"] == "bloomberg,yfinance"
    assert config["tool_vendors"] == {}

def test_fundamentals_review_env(monkeypatch):
    config = _config_with_env(
        monkeypatch,
        TRADINGAGENTS_FUNDAMENTALS_REVIEW="true",
        TRADINGAGENTS_FUNDAMENTALS_REVIEW_PROVIDER="openai",
        TRADINGAGENTS_FUNDAMENTALS_REVIEW_LLM="gpt-review",
        TRADINGAGENTS_FUNDAMENTALS_REVIEW_BACKEND_URL="https://review.invalid/v1",
        TRADINGAGENTS_FUNDAMENTALS_REVIEW_TEMPERATURE="0.2",
        TRADINGAGENTS_FUNDAMENTALS_REVIEW_MAX_TOOL_ROUNDS="4",
        TRADINGAGENTS_FUNDAMENTALS_REVIEW_MAX_TOKENS="8192",
    )
    assert config["fundamentals_review_enabled"] is True
    assert config["fundamentals_review_provider"] == "openai"
    assert config["fundamentals_review_llm"] == "gpt-review"
    assert config["fundamentals_review_backend_url"] == "https://review.invalid/v1"
    assert config["fundamentals_review_temperature"] == 0.2
    assert config["fundamentals_review_max_tool_rounds"] == 4
    assert config["fundamentals_review_max_tokens"] == 8192
