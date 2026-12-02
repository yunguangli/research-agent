"""A length-limited empty report is written in two halves.

A thinking model can spend the whole completion budget on reasoning and return
no text. Two smaller write-ups each get their own budget, so the prose fits
under the same limit.
"""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from pydantic import Field

from tradingagents.agents.analysts.fundamentals_analyst import write_report_in_halves


class ScriptedLLM(BaseChatModel):
    replies: list = Field(default_factory=list)
    calls: list = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-halves"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        self.calls.append(list(messages))
        reply = self.replies.pop(0) if self.replies else AIMessage(content="")
        return ChatResult(generations=[ChatGeneration(message=reply)])


def _prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages(
        [("system", "Write the report."), MessagesPlaceholder("messages")]
    )


def _text(call) -> str:
    return "\n".join(str(message.content) for message in call)


def test_the_two_halves_are_joined_with_their_headings():
    llm = ScriptedLLM(
        replies=[
            AIMessage(content="## 1. Executive conclusion\nBody one."),
            AIMessage(content="## 5. Cash flow and inventory\nBody two."),
        ]
    )

    report = write_report_in_halves(
        _prompt(), llm, [HumanMessage(content="Evidence")]
    )

    assert report.startswith("## 1. Executive conclusion")
    assert "## 5. Cash flow and inventory" in report
    assert len(llm.calls) == 2


def test_the_second_call_is_told_not_to_repeat_the_first():
    llm = ScriptedLLM(
        replies=[AIMessage(content="## 1. A"), AIMessage(content="## 5. B")]
    )

    write_report_in_halves(_prompt(), llm, [HumanMessage(content="Evidence")])

    second = _text(llm.calls[1])
    assert "sections 5 to 8" in second.lower()
    assert "already written" in second


def test_an_empty_half_abandons_the_split():
    llm = ScriptedLLM(replies=[AIMessage(content="## 1. A"), AIMessage(content="")])

    report = write_report_in_halves(
        _prompt(), llm, [HumanMessage(content="Evidence")]
    )

    assert report == ""


def test_the_tool_history_is_bounded_for_each_half():
    llm = ScriptedLLM(
        replies=[AIMessage(content="## 1. A"), AIMessage(content="## 5. B")]
    )
    messages = [
        HumanMessage(content="Question"),
        HumanMessage(content="x" * 100_000),
    ]

    write_report_in_halves(_prompt(), llm, messages)

    first = _text(llm.calls[0])
    assert len(first) < 60_000
    assert "truncated for length" in first
