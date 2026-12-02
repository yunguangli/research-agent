"""Empty responses must log the token split, so a reasoning-budget failure is visible."""

from __future__ import annotations

import logging

from langchain_core.messages import AIMessage

from tradingagents.agents.analysts.turn import _log_empty
from tradingagents.llm_clients.usage import completion_usage
from tradingagents.research.builder import _log_empty_build


def _message(**kwargs) -> AIMessage:
    return AIMessage(content="", **kwargs)


def test_langchain_usage_metadata_is_read():
    message = _message(
        usage_metadata={
            "input_tokens": 400,
            "output_tokens": 8192,
            "total_tokens": 8592,
            "output_token_details": {"reasoning": 8000},
        }
    )

    assert completion_usage(message) == {
        "output_tokens": 8192,
        "reasoning_tokens": 8000,
        "visible_tokens": 192,
    }


def test_proxy_token_usage_is_read_when_metadata_is_absent():
    message = _message(
        response_metadata={
            "token_usage": {
                "completion_tokens": 4096,
                "completion_tokens_details": {"reasoning_tokens": 4096},
            }
        }
    )

    assert completion_usage(message) == {
        "output_tokens": 4096,
        "reasoning_tokens": 4096,
        "visible_tokens": 0,
    }


def test_absent_usage_is_reported_as_unknown():
    assert completion_usage(_message()) == {
        "output_tokens": None,
        "reasoning_tokens": None,
        "visible_tokens": None,
    }


def test_the_analyst_empty_log_names_the_reasoning_tokens(caplog):
    message = _message(
        response_metadata={"finish_reason": "length"},
        usage_metadata={
            "input_tokens": 400,
            "output_tokens": 8192,
            "total_tokens": 8592,
            "output_token_details": {"reasoning": 8192},
        },
    )

    with caplog.at_level(logging.WARNING):
        _log_empty(message, "final")

    assert "reasoning_tokens=8192" in caplog.text
    assert "output_tokens=8192" in caplog.text


def test_the_builder_empty_log_names_the_reasoning_tokens(caplog):
    message = _message(
        response_metadata={"finish_reason": "length"},
        usage_metadata={
            "input_tokens": 400,
            "output_tokens": 16384,
            "total_tokens": 16784,
            "output_token_details": {"reasoning": 16000},
        },
    )

    with caplog.at_level(logging.WARNING):
        _log_empty_build(message)

    assert "reasoning_tokens=16000" in caplog.text
    assert "output_tokens=16384" in caplog.text
