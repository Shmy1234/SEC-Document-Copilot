import asyncio

import langchain_openai
from langchain_core.runnables import RunnableLambda

from evals import run_eval


class FakeChatOpenAI:
    def __init__(self, **kwargs):
        self.prompts = []

    def with_structured_output(self, schema):
        def grade(messages):
            rubric = messages[0].content
            score = 1.0 if rubric == run_eval.FAITHFULNESS_RUBRIC else 0.5
            return schema(score=score, reason="ok")

        return RunnableLambda(grade)


def test_judge_scores_faithfulness_only_when_there_are_quotes(monkeypatch) -> None:
    monkeypatch.setattr(langchain_openai, "ChatOpenAI", FakeChatOpenAI)
    judge = run_eval.judge_evaluator()
    case = {"inputs": {"question": "Apple revenue?"}}

    cited = asyncio.run(judge({"answer": "x", "citations": [{"quoted_text": "q"}]}, case))
    uncited = asyncio.run(judge({"answer": "no evidence", "citations": []}, case))
    failed = asyncio.run(judge({"error": "grounding_failed"}, case))

    assert [r["key"] for r in cited["results"]] == ["faithfulness", "answer_relevance"]
    assert [r["key"] for r in uncited["results"]] == ["answer_relevance"]
    assert failed["results"] == []


def test_answer_suite_grades_correctness_against_the_reference(monkeypatch) -> None:
    monkeypatch.setattr(langchain_openai, "ChatOpenAI", FakeChatOpenAI)
    judge = run_eval.judge_evaluator()
    case = {
        "inputs": {"question": "NVIDIA FY2024 Data Center revenue?"},
        "outputs": {"route": "rag", "reference_answer": "$47.5 billion"},
    }

    graded = asyncio.run(judge({"answer": "$47.5B", "citations": [{"quoted_text": "q"}]}, case))
    failed = asyncio.run(judge({"error": "grounding_failed"}, case))

    keys = [r["key"] for r in graded["results"]]
    assert keys[:2] == ["answer_correct", "accurate"]
    assert failed["results"] == [{"key": "accurate", "score": 0, "comment": "grounding_failed"}]


def test_accurate_needs_full_credit_and_the_right_citation_behaviour() -> None:
    cited, uncited = {"citations": [{"quoted_text": "q"}]}, {"citations": []}
    answerable, refuse = {"route": "rag"}, {"requires_refusal": True}

    assert run_eval.is_accurate(1, cited, answerable) == 1
    assert run_eval.is_accurate(1, uncited, answerable) == 0  # right words, no evidence
    assert run_eval.is_accurate(0.5, cited, answerable) == 0  # partial credit is not accurate
    assert run_eval.is_accurate(1, uncited, refuse) == 1
    assert run_eval.is_accurate(1, cited, refuse) == 0  # a refusal must cite nothing
