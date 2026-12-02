"""One turn of a tool-using analyst, and its last turn once its tool rounds are spent."""

import json
import logging

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from tradingagents.llm_clients.usage import completion_usage

logger = logging.getLogger(__name__)

WRAP_UP = (
    "You have used every tool round this report allows. Write your final report "
    "now from the tool results above, and say which data you could not retrieve."
)

WRAP_UP_NO_TOOLS = (
    "No tools are available on this turn. Do not call a tool. Write the complete "
    "final report now as plain text, using the tool results above. Say which data "
    "you could not retrieve."
)

EMPTY_ANSWER = (
    "Your previous reply was empty. Write the complete final report now as plain "
    "text, using the evidence already gathered. Do not call any tool."
)

EMPTY_ANSWER_BOUNDED = (
    "Your previous replies hit the output limit before writing any text; "
    "reasoning tokens count against that same limit. Write the complete final "
    "report now, starting immediately with no preamble, and keep it within the "
    "report's word budget. Some earlier tool output was truncated for length; "
    "state which data is missing. Do not call any tool."
)

# A final retry may still hit the same output limit if it resends an unbounded
# tool history. Keep the task and the most recent evidence, and drop or shorten
# older tool output.
FINAL_HISTORY_CHARS = 48_000


def take_turn(prompt, llm, tools, messages):
    """The analyst's reply and its report, which stays empty while it calls tools.

    Told to wrap up, it answers without tools: a model offered tools may call one
    whatever it is told. Its earlier calls and their results reach it as text,
    since a provider may refuse a history holding tool calls when none are bound.

    A provider can also return an empty final message after a long tool history.
    That is not a report: ask once more without tools, and return the retry's
    text. The caller still checks for an empty result and fails closed.
    """
    if messages and isinstance(messages[-1], HumanMessage) and messages[-1].content == WRAP_UP:
        prompt = _prompt_without_tools(prompt)
        history = _as_text(messages)
        result = None
        for _ in range(3):
            result = (prompt | llm).invoke(history)
            text = _message_text(result)
            if text.strip() and not getattr(result, "tool_calls", None):
                return result, text
            # A model that calls a tool here has no tool to run. Show the turn
            # back as text and ask again, so the history never holds an
            # unanswered tool call.
            if getattr(result, "tool_calls", None):
                logger.warning(
                    "Analyst called a tool on its wrap-up turn; asking for "
                    "report text only."
                )
            else:
                _log_empty(result, "wrap-up")
            history.append(AIMessage(content=text or "[attempted a tool call]"))
            history.append(HumanMessage(content=WRAP_UP_NO_TOOLS))
        return result, _message_text(result)

    result = (prompt | llm.bind_tools(tools)).invoke(messages)
    if getattr(result, "tool_calls", None):
        return result, ""
    text = _message_text(result)
    if text.strip():
        return result, text

    history = _as_text(messages)
    for attempt in range(2):
        _log_empty(result, "final")
        if attempt == 0:
            retry_history = history
            retry_prompt = EMPTY_ANSWER
        elif _finish_reason(result) == "length":
            retry_history = _bounded_history(messages)
            retry_prompt = EMPTY_ANSWER_BOUNDED
        else:
            retry_history = history
            retry_prompt = EMPTY_ANSWER
        retry_history.append(HumanMessage(content=retry_prompt))
        result = (prompt | llm).invoke(retry_history)
        text = _message_text(result)
        if text.strip() or getattr(result, "tool_calls", None):
            return result, text
    return result, text


def finish_reason(result) -> str:
    """The provider's stop reason, empty when it reports none."""
    return _finish_reason(result)


def message_text(message) -> str:
    """The visible text of a provider message."""
    return _message_text(message)


def final_history(messages, max_chars: int = FINAL_HISTORY_CHARS):
    """The tool transcript as text, bounded for a write-up retry."""
    return _bounded_history(messages, max_chars=max_chars)


def _finish_reason(result) -> str:
    metadata = getattr(result, "response_metadata", {}) or {}
    return str(metadata.get("finish_reason") or metadata.get("stop_reason") or "")


def _bounded_history(messages, max_chars: int = FINAL_HISTORY_CHARS):
    """Keep the task and the most recent evidence within a character budget."""
    written = _as_text(messages)
    if not written:
        return written
    total = sum(len(str(getattr(message, "content", "") or "")) for message in written)
    if total <= max_chars:
        return written
    first = written[0]
    remaining = max_chars - len(str(getattr(first, "content", "") or ""))
    kept = []
    for message in reversed(written[1:]):
        content = str(getattr(message, "content", "") or "")
        if remaining <= 0:
            break
        if len(content) > remaining:
            content = content[:remaining] + "\n[Earlier tool output truncated for length.]"
        try:
            kept.append(message.model_copy(update={"content": content}))
        except AttributeError:
            kept.append(HumanMessage(content=content))
        remaining -= len(content)
    return [first] + list(reversed(kept))


def _log_empty(result, turn: str) -> None:
    """Record why a provider returned no report text, without logging content."""
    usage = completion_usage(result)
    logger.warning(
        "Analyst returned an empty %s message (finish_reason=%s, "
        "output_tokens=%s, reasoning_tokens=%s, tool_calls=%d); "
        "retrying without tools.",
        turn,
        _finish_reason(result) or "unknown",
        usage["output_tokens"],
        usage["reasoning_tokens"],
        len(getattr(result, "tool_calls", None) or []),
    )


def _prompt_without_tools(prompt):
    """The prompt with every tool listing replaced, so the model sees none.

    ``tool_names`` and ``available_tools`` are already bound by the time the
    analyst wraps up, so replace them unconditionally; a template without one
    ignores the extra partial variable.
    """
    return prompt.partial(
        tool_names="none; your tool rounds are spent",
        available_tools="none; your tool rounds are spent",
    )


def _message_text(message) -> str:
    """Text of a provider message, including providers that return typed blocks."""
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                parts.append(str(part.get("text") or ""))
        return "\n".join(part for part in parts if part)
    return str(content or "")


def _as_text(messages):
    """The history with its tool calls and tool results written out as plain messages."""
    written = []
    for message in messages:
        if isinstance(message, AIMessage) and message.tool_calls:
            said = _message_text(message)
            calls = "; ".join(f"{c['name']}({json.dumps(c['args'], default=str)})" for c in message.tool_calls)
            written.append(AIMessage(content=f"{said}\n[Called {calls}]".strip()))
        elif isinstance(message, ToolMessage):
            written.append(HumanMessage(content=f"[{message.name or 'Tool'} returned]\n{message.content}"))
        else:
            written.append(message)
    return written
