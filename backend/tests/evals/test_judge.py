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
