"""The last analyst turn: no tools, no empty report."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from pydantic import Field

from tradingagents.agents.analysts.turn import WRAP_UP, take_turn


class ScriptedLLM(BaseChatModel):
    replies: list = Field(default_factory=list)
    tools: tuple = ()
    calls: list = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-turn"

    def bind_tools(self, tools, **kwargs):
        return self.model_copy(update={"tools": tuple(tools)})

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        self.calls.append(list(messages))
        reply = self.replies.pop(0) if self.replies else AIMessage(content="")
        return ChatResult(generations=[ChatGeneration(message=reply)])


def _prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages(
        [
            ("system", "Tools: {tool_names}. Available: {available_tools}."),
            MessagesPlaceholder("messages"),
        ]
    ).partial(tool_names="read_research_document", available_tools="read_research_document")


def test_a_tool_call_on_the_last_turn_is_retried_as_text():
    llm = ScriptedLLM(
        replies=[
            AIMessage(
                content="I will read one more document.",
                tool_calls=[
                    {"name": "read_research_document", "args": {"document_id": "doc"}, "id": "1"}
                ],
            ),
            AIMessage(content="Final report."),
        ]
    )
    messages = [HumanMessage(content="Question"), HumanMessage(content=WRAP_UP)]

    result, report = take_turn(_prompt(), llm, [], messages)

    assert report == "Final report."
    assert result.content == "Final report."
    first_system = str(llm.calls[0][0].content)
    assert "tool rounds are spent" in first_system
    second_turn = llm.calls[1]
    assert not any(getattr(message, "tool_calls", None) for message in second_turn)
    assert any(
        message.content == "I will read one more document." for message in second_turn
    )


def test_an_empty_final_message_is_retried_once():
    llm = ScriptedLLM(
        replies=[AIMessage(content=""), AIMessage(content="Final report.")]
    )

    _, report = take_turn(
        _prompt(),
        llm,
        [],
        [HumanMessage(content="Question")],
    )

    assert report == "Final report."
    assert len(llm.calls) == 2


def test_typed_content_blocks_become_report_text():
    llm = ScriptedLLM(
        replies=[
            AIMessage(
                content=[
                    {"type": "reasoning", "text": "internal"},
                    {"type": "text", "text": "Final report."},
                ]
            )
        ]
    )

    _, report = take_turn(
        _prompt(),
        llm,
        [],
        [HumanMessage(content="Question")],
    )

    assert report == "Final report."


def test_a_length_limited_final_retry_uses_a_bounded_history():
    llm = ScriptedLLM(
        replies=[
            AIMessage(content="", response_metadata={"finish_reason": "length"}),
            AIMessage(content="", response_metadata={"finish_reason": "length"}),
            AIMessage(content="Final report."),
        ]
    )
    messages = [
        HumanMessage(content="Question"),
        HumanMessage(content="x" * 100_000),
    ]

    _, report = take_turn(_prompt(), llm, [], messages)

    assert report == "Final report."
    assert len(llm.calls) == 3
    bounded = "\n".join(str(message.content) for message in llm.calls[2])
    assert len(bounded) < 60_000
    assert "truncated for length" in bounded


def test_an_empty_report_after_retries_is_returned_empty():
    llm = ScriptedLLM(replies=[AIMessage(content=""), AIMessage(content="")])

    _, report = take_turn(
        _prompt(),
        llm,
        [],
        [HumanMessage(content="Question")],
    )

    assert report == ""
    assert len(llm.calls) == 3
