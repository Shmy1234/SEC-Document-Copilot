import asyncio

import pytest
from langchain_core.runnables import RunnableLambda

from app.chat.memory import MAX_HISTORY_TURNS, StandaloneQuestion, condense, needs_context, recent

HISTORY = [
    ("user", "What was Apple's Services revenue in fiscal 2025?"),
    ("assistant", "Services net sales were $109,158 million."),
]


@pytest.mark.parametrize(
    "question",
    ["What about Microsoft?", "And in 2024?", "Why did it grow?", "Compare that to Amazon"],
)
def test_follow_ups_need_context(question) -> None:
    assert needs_context(question, HISTORY)


@pytest.mark.parametrize(
    "question",
    ["What risks does NVIDIA disclose about export controls in fiscal 2025?"],
)
def test_standalone_questions_skip_the_rewrite(question) -> None:
    assert not needs_context(question, HISTORY)


def test_first_question_never_needs_context() -> None:
    assert not needs_context("What about it?", [])


def test_condense_rewrites_with_recent_history_only() -> None:
    seen = {}

    def model(messages):
        seen["payload"] = messages[1].content
        return StandaloneQuestion(question="What was Microsoft's cloud revenue in fiscal 2025?")

    history = [("user", f"q{n}") for n in range(10)]
    rewritten = asyncio.run(condense("What about Microsoft?", history, RunnableLambda(model)))
    assert rewritten.startswith("What was Microsoft")
    assert '"q3"' not in seen["payload"] and '"q9"' in seen["payload"]
    assert len(recent(history)) == MAX_HISTORY_TURNS


def test_condense_fails_open_to_the_literal_question() -> None:
    def broken(_messages):
        raise TimeoutError

    assert asyncio.run(condense("And 2024?", HISTORY, RunnableLambda(broken))) == "And 2024?"
