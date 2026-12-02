"""Shared helpers for invoking an agent with structured output and a graceful fallback.

The Portfolio Manager, Trader, and Research Manager all follow the same
canonical pattern:

1. At agent creation, wrap the LLM with ``with_structured_output(Schema)``
   so the model returns a typed Pydantic instance. If the provider does
   not support structured output (rare; mostly older Ollama models), the
   wrap is skipped and the agent uses free-text generation instead.
2. At invocation, run the structured call and render the result back to
   markdown. If the structured call itself fails for any reason
   (malformed JSON from a weak model, transient provider issue), fall
   back to a plain ``llm.invoke`` so the pipeline never blocks.

Centralising the pattern here keeps the agent factories small and ensures
all three agents log the same warnings when fallback fires.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

# Schema-only structured output binds exactly one tool (the schema itself), so a
# model that reaches for a search tool emits an unknown tool call and the whole
# structured attempt is discarded for a free-text retry. Agents on this path
# state the constraint explicitly rather than relying on the binding alone
# (#1130).
NO_EXTERNAL_TOOLS = (
    "Use only the evidence provided in this prompt. Do not call external tools "
    "or search the web; if something is missing, say so explicitly."
)

# A thinking model can answer a schema-only call in prose instead of calling the
# one tool that carries the schema, leaving the parser with nothing. One retry
# with the requirement restated recovers most of those before the smaller
# fallback schema is used.
STRUCTURED_RETRY = (
    "\n\nYour previous answer did not call the required output tool. Answer again by "
    "calling that tool with every field the schema asks for. Do not answer in prose."
)


def bind_structured(llm: Any, schema: type[T], agent_name: str) -> Any | None:
    """Return ``llm.with_structured_output(schema)`` or ``None`` if unsupported.

    Logs a warning when the binding fails so the user understands the agent
    will use free-text generation for every call instead of one-shot fallback.
    """
    try:
        return llm.with_structured_output(schema)
    except (NotImplementedError, AttributeError) as exc:
        logger.warning(
            "%s: provider does not support with_structured_output (%s); "
            "falling back to free-text generation",
            agent_name, exc,
        )
        return None


def invoke_structured(
    structured_llm: Any | None,
    prompt: Any,
    agent_name: str,
    status: dict | None = None,
) -> T | None:
    """Run the structured call; ``None`` when there is none or it fails.

    ``prompt`` is whatever the underlying LLM accepts (a string for chat
    invocations, a list of message dicts for chat models that take that
    shape), so a caller can forward the same value to its free-text fallback.
    ``status`` receives a ``reason`` when the fallback fires, so the report can
    say the proposal was not schema-validated.
    """
    if structured_llm is None:
        if status is not None:
            status["reason"] = "provider has no structured-output support"
        return None
    try:
        result = structured_llm.invoke(prompt)
        if result is None:
            # A thinking model can answer in plain text instead of calling
            # the tool, leaving the parser with nothing to return. Treat it
            # as a structured miss and fall back, with a clear reason.
            raise ValueError("structured output returned no parsed result")
        return result
    except Exception as exc:
        if status is not None:
            status["reason"] = f"{type(exc).__name__}: {exc}"[:200]
        logger.warning(
            "%s: structured-output attempt failed (%s)", agent_name, exc
        )
        return None


def _first_json_object(text: str) -> dict | None:
    """The first complete JSON object in a model answer, if there is one."""
    decoder = json.JSONDecoder()
    for index, character in enumerate(str(text or "")):
        if character != "{":
            continue
        try:
            value, _end = decoder.raw_decode(text[index:])
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


def invoke_json_schema(
    llm: Any,
    prompt: Any,
    schema: type[T],
    agent_name: str,
    status: dict | None = None,
) -> T | None:
    """One plain-JSON attempt before free text.

    A model that ignores a tool-call schema may still answer a direct JSON
    request. The object is validated against the same Pydantic schema, so a
    partial answer is rejected rather than published as if structured.
    """
    schema_text = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    instruction = (
        "Return only one JSON object, with no prose and no markdown fence. "
        "It must validate against this JSON Schema:\n" + schema_text
    )
    request = (
        prompt + [{"role": "user", "content": instruction}]
        if isinstance(prompt, list)
        else f"{prompt}\n\n{instruction}"
    )
    try:
        response = llm.invoke(request)
        data = _first_json_object(getattr(response, "content", "") or "")
        if data is None:
            raise ValueError("no JSON object in the plain-JSON answer")
        return schema.model_validate(data)
    except Exception as exc:
        if status is not None:
            status["reason"] = f"{type(exc).__name__}: {exc}"[:200]
        logger.warning("%s: plain-JSON schema attempt failed (%s)", agent_name, exc)
        return None


def invoke_structured_or_freetext(
    structured_llm: Any | None,
    plain_llm: Any,
    prompt: Any,
    render: Callable[[T], str],
    agent_name: str,
    status: dict | None = None,
) -> str:
    """Run the structured call and render to markdown; fall back to free-text on any failure."""
    result = invoke_structured(structured_llm, prompt, agent_name, status=status)
    if result is not None:
        return render(result)
    return plain_llm.invoke(prompt).content
