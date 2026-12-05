import asyncio

from langchain_core.runnables import RunnableLambda

from app.assistant.planner import MAX_SUB_QUERIES, ResearchPlan, SubQuery, plan_research
from app.assistant.tools import SearchFilingsArgs
from app.retrieval.schemas import RetrievalFilters


def planner(plan=None, error=None):
    def run(_messages):
        if error:
            raise error
        return plan

    return RunnableLambda(run)


def test_dedupes_and_caps_sub_queries() -> None:
    plan = ResearchPlan(
        sub_queries=[SubQuery(query="a  b"), SubQuery(query="A B")]
        + [SubQuery(query=f"q{n}") for n in range(6)]
    )
    result = asyncio.run(plan_research("x", planner(plan)))
    assert [q.query for q in result.sub_queries] == ["a  b", "q0", "q1", "q2"]
    assert len(result.sub_queries) == MAX_SUB_QUERIES


def test_planner_failure_falls_back_to_one_self_queried_search() -> None:
    result = asyncio.run(
        plan_research("NVIDIA revenue in fiscal 2024", planner(error=TimeoutError()))
    )
    assert len(result.sub_queries) == 1
    assert result.sub_queries[0].filters == RetrievalFilters(tickers=["NVDA"], fiscal_years=[2024])


def test_unknown_tickers_are_dropped_from_filters() -> None:
    sub_query = SubQuery(query="q", tickers=["aapl", "TSLA"])
    assert sub_query.filters.tickers == ("AAPL",)


def test_search_args_use_question_filters_unless_the_model_sets_its_own() -> None:
    default = RetrievalFilters(tickers=["MSFT"])
    assert SearchFilingsArgs(query="q").filters(default) is default
    own = SearchFilingsArgs(query="q", tickers=["googl"], fiscal_years=[2023]).filters(default)
    assert own == RetrievalFilters(tickers=["GOOGL"], fiscal_years=[2023])
