"""Agentic search, step one: plan before searching.

A comparison such as "How did Microsoft's and Alphabet's cloud revenue change
from fiscal 2023 to 2024?" is four lookups, not one. The planner splits the
question into standalone sub-queries, each with its own metadata filters; the
turn runs them in parallel and hands every result to the research agent as if
it had already searched. The agent then reflects on that evidence and searches
again only for what is still missing.
"""

import structlog
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field

from app.retrieval.query_analysis import COMPANY_TICKERS, extract_filters
from app.retrieval.schemas import RetrievalFilters

logger = structlog.get_logger(__name__)

MAX_SUB_QUERIES = 4
_TICKERS = sorted(set(COMPANY_TICKERS.values()))


class SubQuery(BaseModel):
    query: str = Field(min_length=1, description="A standalone search query.")
    tickers: list[str] = Field(default_factory=list, description=f"Subset of {_TICKERS}.")
    fiscal_years: list[int] = Field(default_factory=list)

    @property
    def filters(self) -> RetrievalFilters:
        tickers = [t for t in self.tickers if t.upper() in _TICKERS]
        return RetrievalFilters(tickers=tickers, fiscal_years=self.fiscal_years)


class ResearchPlan(BaseModel):
    sub_queries: list[SubQuery] = Field(min_length=1)


PLANNER_INSTRUCTIONS = f"""You plan searches over SEC 10-K filings for {", ".join(_TICKERS)}.
Split the question into 1-{MAX_SUB_QUERIES} standalone search queries, one per company, period
or aspect that needs its own evidence. Each query must make sense on its own: name the company,
the metric and the period. Set tickers and fiscal_years when the question states them.
A simple single-fact question is one query."""


def fallback_plan(question: str) -> ResearchPlan:
    filters = extract_filters(question)
    return ResearchPlan(
        sub_queries=[
            SubQuery(
                query=question,
                tickers=list(filters.tickers),
                fiscal_years=list(filters.fiscal_years),
            )
        ]
    )


async def plan_research(
    question: str, model: Runnable[list[BaseMessage], ResearchPlan]
) -> ResearchPlan:
    try:
        plan = await model.ainvoke([SystemMessage(PLANNER_INSTRUCTIONS), HumanMessage(question)])
    except Exception:
        # Planning is an optimisation; without it the agent still searches itself.
        logger.warning("research_planning_failed", exc_info=True)
        return fallback_plan(question)
    seen: set[str] = set()
    unique = []
    for sub_query in plan.sub_queries:
        key = " ".join(sub_query.query.split()).casefold()
        if key not in seen:
            seen.add(key)
            unique.append(sub_query)
    return ResearchPlan(sub_queries=unique[:MAX_SUB_QUERIES])
