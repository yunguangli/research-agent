"""Token accounting from a chat result, for diagnostics only.

A provider can return no text because it spent the whole completion budget on
reasoning tokens. The log then needs the split between visible and reasoning
output, not just the absence of text.
"""

from __future__ import annotations


def _number(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def completion_usage(message) -> dict[str, int | None]:
    """Visible and reasoning output tokens the provider reported.

    LangChain normalises the counts into ``usage_metadata``. Proxies and older
    providers only carry ``token_usage`` in ``response_metadata``. Either may
    be absent, so every field is optional; ``visible_tokens`` is what remained
    for the answer.
    """
    usage = getattr(message, "usage_metadata", None) or {}
    output = _number(usage.get("output_tokens"))
    details = usage.get("output_token_details") or {}
    reasoning = _number(details.get("reasoning"))
    if output is None or reasoning is None:
        metadata = getattr(message, "response_metadata", {}) or {}
        raw = metadata.get("token_usage") or metadata.get("usage") or {}
        if output is None:
            output = _number(raw.get("completion_tokens"))
        if reasoning is None:
            raw_details = raw.get("completion_tokens_details") or {}
            reasoning = _number(raw_details.get("reasoning_tokens"))
    visible = None if output is None else output - (reasoning or 0)
    return {
        "output_tokens": output,
        "reasoning_tokens": reasoning,
        "visible_tokens": visible,
    }
