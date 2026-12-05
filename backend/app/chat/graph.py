"""The chat turn as a LangGraph state graph: guard, route, answer, guard again.

    guard_input ─┬─ blocked ─────────────────────────────────────────────────┐
                 └─ contextualize ─▶ lookup_cache ─┬─ hit ─▶ END                                  │
                                  └─ choose_route ─┬─ instant / direct ─▶ reply_directly ─┤
                                                   ├─ quick_rag ────────▶ quick_rag   ────┼─▶ guard_output
                                                   └─ deep_rag ─▶ plan_research ─▶ approve_plan ─┬▶ deep_rag ─┘
                                                                         (interrupt for a human) └▶ quick_rag (declined)

quick_rag answers from the prefetched passages in one model call; deep_rag runs
the tool-calling research loop and, if the model fails or blows its budget,
degrades to a quick_rag answer over the same evidence instead of failing.

Progress is published through the custom stream ({"stage": ...}, {"route": ...});
the answer lands in state under "answer", already held to the grounding contract.
Persistence is not part of the graph: see app/chat/turn.py.
"""

import asyncio
from dataclasses import dataclass, field
from typing import Protocol, TypedDict
from uuid import UUID

import structlog
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import interrupt

from app.assistant.agent import ResearchLimitExceeded, ResearchLimits, research
from app.assistant.deps import DocumentAgentDeps
from app.assistant.models import ChatModels
from app.assistant.outputs import GroundedAnswer
from app.assistant.planner import SubQuery, plan_research
from app.assistant.tools import SearchFilingsArgs
from app.chat.approval import ApprovalDecision, ApprovalPolicy, approval_request
from app.chat.memory import Turn, condense, needs_context
from app.chat.quick_rag import answer_from_passages
from app.chat.routing import ChatRoute, RouteDecision, instant_response, route_question
from app.chat.stages import RetrievalError, Stage
from app.grounding.validator import GroundingError, GroundingValidator
from app.guardrails import InputGuard, Moderator, OutputGuard
from app.guardrails.input import MODERATION_REPLY
from app.llm.resilience import TRANSIENT_ERRORS, CircuitOpenError
from app.llmops.cache import SemanticAnswerCache
from app.retrieval.query_analysis import extract_filters
from app.retrieval.schemas import ChunkReference, SourcePassage

logger = structlog.get_logger(__name__)

PREFETCH_TOP_K = 5
PREFETCH_CANDIDATE_K = 50
_RAG_ROUTES = frozenset({"quick_rag", "deep_rag"})
# Failures of the research loop that a one-pass answer over the same evidence can
# recover from. Grounding failures are deliberately absent: those fail closed.
_DEGRADABLE = (ResearchLimitExceeded, GroundingError, CircuitOpenError, *TRANSIENT_ERRORS)


class Retriever(Protocol):
    async def retrieve(self, query: str, **kwargs) -> list[SourcePassage]: ...

    async def read_chunk(self, chunk_id: UUID) -> ChunkReference | None: ...

    async def read_surrounding_chunks(
        self, chunk_id: UUID, *, window: int = 1
    ) -> dict[str, list[ChunkReference]] | None: ...


@dataclass
class TurnContext:
    models: ChatModels
    retriever: Retriever
    grounding_validator: GroundingValidator = field(default_factory=GroundingValidator)
    research_limits: ResearchLimits = field(default_factory=ResearchLimits)
    input_guard: InputGuard = field(default_factory=InputGuard)
    output_guard: OutputGuard = field(default_factory=OutputGuard)
    moderator: Moderator | None = None
    answer_cache: SemanticAnswerCache | None = None
    # None: never pause. Set: deep research with a large plan waits for a human.
    approval: ApprovalPolicy | None = None


class TurnState(TypedDict, total=False):
    question: str
    history: list[Turn]
    standalone_question: str
    route: ChatRoute
    reply: str | None
    prefetched: list[SourcePassage] | None
    prefetch_failed: bool
    answer: GroundedAnswer
    guard_findings: list[str]
    degraded: bool
    cache_hit: bool
    plan: list[SubQuery]
    approval: str


def _publish_stage(stage: Stage) -> None:
    get_stream_writer()({"stage": stage})


async def guard_input(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    context = runtime.context
    verdict = context.input_guard.check(state["question"])
    reply, rules = verdict.reply, verdict.rules
    if not verdict.blocked and context.moderator is not None:
        flagged = await context.moderator.flagged_categories(verdict.text)
        if flagged:
            reply = MODERATION_REPLY
            rules = [*rules, *(f"moderation:{category}" for category in flagged)]
    if rules:
        logger.info("input_guard", action="block" if reply else verdict.action, rules=rules)
    if reply is None:
        return {"question": verdict.text, "guard_findings": rules}
    get_stream_writer()({"route": "direct"})
    return {"route": "direct", "answer": GroundedAnswer(answer=reply), "guard_findings": rules}


def after_input_guard(state: TurnState) -> str:
    return "guard_output" if "answer" in state else "contextualize"


async def contextualize(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    model = runtime.context.models.condense
    history = state.get("history") or []
    question = state["question"]
    if model is None or not needs_context(question, history):
        return {}
    standalone = await condense(question, history, model)
    if standalone == question:
        return {}
    # Re-guard the rewrite: it is model output that now drives search.
    verdict = runtime.context.input_guard.check(standalone)
    if verdict.blocked:
        return {}
    logger.info("question_condensed")
    return {"question": verdict.text, "standalone_question": verdict.text}


async def lookup_cache(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    cache = runtime.context.answer_cache
    if cache is None:
        return {}
    hit = await cache.get(state["question"])
    if hit is None:
        return {}
    logger.info("answer_cache_hit", route=hit.route, similarity=hit.similarity)
    get_stream_writer()({"route": hit.route})
    return {"route": hit.route, "answer": hit.answer, "cache_hit": True}


def after_cache(state: TurnState) -> str:
    return END if state.get("cache_hit") else "choose_route"


async def guard_output(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    answer, findings = runtime.context.output_guard.check(state["answer"])
    rules = [finding.rule for finding in findings]
    if rules:
        logger.warning("output_guard", rules=rules)
    cache = runtime.context.answer_cache
    cacheable = (
        cache is not None
        and state.get("route") in _RAG_ROUTES
        and answer.citations
        and not rules
        and not state.get("guard_findings")
        and not state.get("degraded")
    )
    if cacheable:
        await cache.put(state["question"], state["route"], answer)
    return {"answer": answer, "guard_findings": [*state.get("guard_findings", []), *rules]}


async def choose_route(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    _publish_stage("routing")
    question = state["question"]
    context = runtime.context

    if instant_response(question) is not None:
        decision = await route_question(question, context.models.route)
        prefetched, failed = None, False
    else:
        # Routing is a model round trip; the first search does not depend on its
        # outcome, so it runs alongside and is discarded if no search is needed.
        search = asyncio.create_task(
            context.retriever.retrieve(
                question,
                top_k=PREFETCH_TOP_K,
                candidate_k=PREFETCH_CANDIDATE_K,
                filters=extract_filters(question),
                relax_filters=True,
            )
        )
        try:
            decision = await route_question(question, context.models.route)
        except BaseException:
            await _abandon(search)
            raise
        prefetched, failed = await _settle_prefetch(search, decision)

    get_stream_writer()({"route": decision.route})
    return {
        "route": decision.route,
        "reply": decision.answer,
        "prefetched": prefetched,
        "prefetch_failed": failed,
    }


async def _settle_prefetch(
    search: asyncio.Task[list[SourcePassage]],
    decision: RouteDecision,
) -> tuple[list[SourcePassage] | None, bool]:
    if decision.route not in _RAG_ROUTES:
        await _abandon(search)
        return None, False
    try:
        return await search, False
    except Exception:
        logger.warning("prefetch_search_failed", exc_info=True)
        return None, True


async def _abandon(search: asyncio.Task) -> None:
    # Wait for the cancellation to land so no search outlives its turn, and
    # swallow its outcome: an unused prefetch's failure is not the turn's.
    search.cancel()
    await asyncio.gather(search, return_exceptions=True)


def pick_route(state: TurnState) -> str:
    return {
        "instant": "reply_directly",
        "direct": "reply_directly",
        "quick_rag": "quick_rag",
        "deep_rag": "plan_research",
    }[state["route"]]


async def reply_directly(state: TurnState) -> TurnState:
    return {"answer": GroundedAnswer(answer=state["reply"] or "")}


async def quick_rag(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    _publish_stage("searching")
    if state.get("prefetch_failed") or state.get("prefetched") is None:
        raise RetrievalError("filing search failed")
    answer = await answer_from_passages(
        state["question"],
        state["prefetched"],
        answer_model=runtime.context.models.quick_answer,
        grounding_validator=runtime.context.grounding_validator,
        report_stage=_stage_reporter(),
    )
    return {"answer": answer}


async def deep_rag(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    _publish_stage("searching")
    context = runtime.context
    deps = DocumentAgentDeps(
        retriever=context.retriever,
        grounding_validator=context.grounding_validator,
        retrieval_filters=extract_filters(state["question"]),
        on_stage=_stage_reporter(),
    )
    planned = await _search_plan(state.get("plan") or [], context)
    prefetched = state.get("prefetched")
    try:
        answer = await research(
            state["question"],
            model=context.models.research,
            deps=deps,
            prefetched=prefetched,
            planned=planned,
            limits=context.research_limits,
        )
    except _DEGRADABLE as error:
        # Answer in one pass from everything already searched: the routing
        # prefetch plus each planned sub-query's results.
        evidence = _dedupe([*(prefetched or []), *(p for _, found in planned for p in found)])
        if not evidence:
            raise
        logger.warning("deep_rag_degraded", reason=type(error).__name__)
        answer = await answer_from_passages(
            state["question"],
            evidence,
            answer_model=context.models.quick_answer,
            grounding_validator=context.grounding_validator,
            report_stage=_stage_reporter(),
        )
        return {"answer": answer, "degraded": True}
    return {"answer": answer}


async def plan_research_node(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    """Decompose the question; a sub-query that restates it is dropped because
    the verbatim question was already searched during routing."""
    planner = runtime.context.models.planner
    if planner is None:
        return {"plan": []}
    plan = await plan_research(state["question"], planner)
    verbatim = " ".join(state["question"].split()).casefold()
    return {
        "plan": [q for q in plan.sub_queries if " ".join(q.query.split()).casefold() != verbatim]
    }


async def approve_plan(state: TurnState, runtime: Runtime[TurnContext]) -> TurnState:
    context = runtime.context
    plan = state.get("plan") or []
    if context.approval is None or not context.approval.requires(plan):
        return {}
    # Pauses the graph; on resume this node re-runs and interrupt() returns the
    # human's decision instead.
    decision = ApprovalDecision.model_validate(interrupt(approval_request(state["question"], plan)))
    if not decision.approved:
        logger.info("research_plan_declined", planned=len(plan))
        return {"approval": "declined"}
    if decision.sub_queries is None:
        return {"approval": "approved"}
    edited = []
    for text in decision.sub_queries:
        # Human-edited queries drive search too, so they pass the input guard.
        verdict = context.input_guard.check(text)
        if verdict.blocked or not verdict.text:
            continue
        filters = extract_filters(verdict.text)
        edited.append(
            SubQuery(
                query=verdict.text,
                tickers=list(filters.tickers),
                fiscal_years=list(filters.fiscal_years),
            )
        )
    logger.info("research_plan_edited", planned=len(plan), approved=len(edited))
    return {"approval": "edited", "plan": edited}


def after_approval(state: TurnState) -> str:
    return "quick_rag" if state.get("approval") == "declined" else "deep_rag"


def _dedupe(passages: list[SourcePassage]) -> list[SourcePassage]:
    seen: set[UUID] = set()
    unique = []
    for passage in passages:
        if passage.center.chunk.chunk_id not in seen:
            seen.add(passage.center.chunk.chunk_id)
            unique.append(passage)
    return unique


async def _search_plan(
    sub_queries: list[SubQuery], context: TurnContext
) -> list[tuple[SearchFilingsArgs, list[SourcePassage]]]:
    """Run the planned searches in parallel. A failed one is dropped: the agent
    can still search for that part itself."""
    if not sub_queries:
        return []
    results = await asyncio.gather(
        *(_search_sub_query(q, context) for q in sub_queries), return_exceptions=True
    )
    planned = []
    for sub_query, result in zip(sub_queries, results, strict=True):
        if isinstance(result, BaseException):
            logger.warning("planned_search_failed", query=sub_query.query, error=repr(result))
            continue
        args = SearchFilingsArgs(
            query=sub_query.query,
            top_k=PREFETCH_TOP_K,
            tickers=list(sub_query.filters.tickers),
            fiscal_years=list(sub_query.filters.fiscal_years),
        )
        planned.append((args, result))
    logger.info("research_planned", sub_queries=len(sub_queries), searched=len(planned))
    return planned


async def _search_sub_query(sub_query: SubQuery, context: TurnContext) -> list[SourcePassage]:
    return await context.retriever.retrieve(
        sub_query.query,
        top_k=PREFETCH_TOP_K,
        candidate_k=PREFETCH_CANDIDATE_K,
        filters=sub_query.filters,
        relax_filters=True,
    )


def _stage_reporter():
    write = get_stream_writer()

    async def report(stage: Stage) -> None:
        write({"stage": stage})

    return report


def build_turn_graph(checkpointer=None):
    """Compile the turn graph. Human approval needs a checkpointer so a paused
    turn can be resumed by a later request; without one, approval must be off."""
    graph = StateGraph(TurnState, context_schema=TurnContext)
    graph.add_node("guard_input", guard_input)
    graph.add_node("guard_output", guard_output)
    graph.add_node("contextualize", contextualize)
    graph.add_node("lookup_cache", lookup_cache)
    graph.add_node("choose_route", choose_route)
    graph.add_node("reply_directly", reply_directly)
    graph.add_node("quick_rag", quick_rag)
    graph.add_node("plan_research", plan_research_node)
    graph.add_node("approve_plan", approve_plan)
    graph.add_node("deep_rag", deep_rag)
    graph.add_edge(START, "guard_input")
    graph.add_conditional_edges("guard_input", after_input_guard, ["contextualize", "guard_output"])
    graph.add_edge("contextualize", "lookup_cache")
    graph.add_conditional_edges("lookup_cache", after_cache, ["choose_route", END])
    graph.add_conditional_edges(
        "choose_route", pick_route, ["reply_directly", "quick_rag", "plan_research"]
    )
    graph.add_edge("plan_research", "approve_plan")
    graph.add_conditional_edges("approve_plan", after_approval, ["deep_rag", "quick_rag"])
    for node in ("reply_directly", "quick_rag", "deep_rag"):
        graph.add_edge(node, "guard_output")
    graph.add_edge("guard_output", END)
    return graph.compile(name="chat_turn", checkpointer=checkpointer)


turn_graph = build_turn_graph()
