import json
from pathlib import Path

from evals.build_golden import COMPANIES
from evals.cases import ANSWER_CASES, NOT_IN_CORPUS
from evals.retrieval_eval import is_relevant

GOLDEN = json.loads(
    (Path(__file__).parents[2] / "evals/datasets/answer_golden.json").read_text(encoding="utf-8")
)


def test_golden_set_has_100_questions_with_ten_that_must_be_refused() -> None:
    kinds = [case["kind"] for case in GOLDEN]
    assert len(GOLDEN) == 100
    assert kinds.count("refuse") == 10
    assert len(ANSWER_CASES) == 100


def test_every_answerable_question_is_self_contained_and_traceable() -> None:
    questions = set()
    for case in (c for c in GOLDEN if c["kind"] == "answerable"):
        assert case["ticker"] in COMPANIES
        assert COMPANIES[case["ticker"]].casefold() in case["question"].casefold()
        assert str(case["fiscal_year"]) in case["question"]
        assert case["reference_answer"] and case["answer_span"] and case["source_chunk_id"]
        questions.add(case["question"].casefold())
    assert len(questions) == 90  # no duplicates


def test_every_company_is_covered() -> None:
    tickers = {case.get("ticker") for case in GOLDEN if case["kind"] == "answerable"}
    assert tickers == set(COMPANIES)


def test_refusals_are_graded_against_the_not_in_corpus_reference() -> None:
    refusals = [c for c in ANSWER_CASES if c["outputs"].get("requires_refusal")]
    assert len(refusals) == 10
    assert all(c["outputs"]["reference_answer"] == NOT_IN_CORPUS for c in refusals)


def test_span_relevance_needs_the_right_company_and_the_verbatim_span() -> None:
    case = {"tickers": ["NVDA"], "answer_span": "Data Center revenue was $47.5  billion"}
    text = "In fiscal 2024, Data Center revenue was $47.5 billion, up 217%."

    assert is_relevant(text, "NVDA", case)  # whitespace differences do not matter
    assert not is_relevant(text, "AMD", case)
    assert not is_relevant("Gaming revenue was $10.4 billion", "NVDA", case)


def test_keyword_relevance_still_works_for_the_hand_written_queries() -> None:
    case = {"tickers": ["AAPL"], "keywords": [["services"], ["net sales", "revenue"]]}

    assert is_relevant("Services net sales increased 13%", "AAPL", case)
    assert not is_relevant("iPhone net sales increased", "AAPL", case)
