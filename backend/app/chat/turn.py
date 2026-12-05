"""One chat turn end to end: persist the question, run the turn graph, persist the answer.

`ChatTurn.run` is the whole interface. It yields progress as typed events and
raises when the turn fails, after recording the failure against the thread.
"""

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from time import monotonic
from typing import Protocol
from uuid import UUID, uuid4

import structlog
from langchain_core.callbacks import BaseCallbackHandler
from langgraph.types import Command

from app.assistant.outputs import GroundedAnswer
from app.chat.graph import TurnContext, turn_graph
from app.chat.routing import ChatRoute
from app.chat.stages import Stage, error_code_for
from app.llmops.usage import UsageTracker

logger = structlog.get_logger(__name__)


class ChatStore(Protocol):
    async def append_message(
        self,
        thread_id: UUID,
        role: str,
        content: str,
        message_data: dict[str, object],
    ) -> dict[str, object]: ...

    async def append_grounded_answer(
        self,
        thread_id: UUID,
        content: str,
        message_data: dict[str, object],
        citations: list[dict[str, object]],
    ) -> dict[str, object]: ...


@dataclass(frozen=True)
class StageEvent:
    stage: Stage


@dataclass(frozen=True)
class RouteEvent:
    route: ChatRoute


@dataclass(frozen=True)
class AnswerEvent:
    answer: GroundedAnswer
    message_id: str | None = None


@dataclass(frozen=True)
class ApprovalEvent:
    """The turn paused for a human; resume it with ChatTurn.resume(approval_id)."""

    approval_id: str
    request: dict[str, object]


TurnEvent = StageEvent | RouteEvent | AnswerEvent | ApprovalEvent


class ApprovalNotFoundError(LookupError):
    """No paused turn exists for that thread and approval id."""


class ChatTurn:
    def __init__(
        self,
        *,
        store: ChatStore,
        context: TurnContext,
        callbacks: list[BaseCallbackHandler] | None = None,
        clock: Callable[[], float] = monotonic,
        graph=None,
    ) -> None:
        self._store = store
        self._context = context
        self._callbacks = callbacks or []
        self._clock = clock
        # A graph compiled with a checkpointer can pause for human approval.
        self._graph = graph or turn_graph

    @property
    def _checkpointed(self) -> bool:
        return self._graph.checkpointer is not None

    @staticmethod
    def _checkpoint_config(thread_id: UUID, approval_id: str) -> dict[str, object]:
        # Keyed by chat thread *and* turn, so a new question in the same thread
        # never resumes or inherits another turn's paused state.
        return {"configurable": {"thread_id": f"{thread_id}:{approval_id}"}}

    async def has_pending_approval(self, thread_id: UUID, approval_id: str) -> bool:
        if not self._checkpointed:
            return False
        state = await self._graph.aget_state(self._checkpoint_config(thread_id, approval_id))
        return bool(state.interrupts)

    async def resume(
        self,
        *,
        thread_id: UUID,
        approval_id: str,
        decision: dict[str, object],
    ) -> AsyncIterator[TurnEvent]:
        if not await self.has_pending_approval(thread_id, approval_id):
            raise ApprovalNotFoundError(approval_id)
        config = self._checkpoint_config(thread_id, approval_id)
        route = (await self._graph.aget_state(config)).values.get("route")
        async for event in self._execute(
            thread_id, Command(resume=decision), approval_id, route=route
        ):
            yield event

    async def run(
        self,
        *,
        thread_id: UUID,
        question: str,
        history: list[tuple[str, str]] | None = None,
    ) -> AsyncIterator[TurnEvent]:
        await self._store.append_message(thread_id, "user", question, {"phase": 8})
        async for event in self._execute(
            thread_id,
            {"question": question, "history": history or []},
            uuid4().hex,
            route=None,
        ):
            yield event

    async def _execute(
        self,
        thread_id: UUID,
        graph_input: object,
        approval_id: str,
        *,
        route: ChatRoute | None,
    ) -> AsyncIterator[TurnEvent]:
        pending: dict[str, object] | None = None
        try:
            started = self._clock()
            routed_at = started
            answer: GroundedAnswer | None = None
            observed: dict[str, object] = {}
            tracker = UsageTracker()
            config: dict[str, object] = (
                self._checkpoint_config(thread_id, approval_id) if self._checkpointed else {}
            )
            async for part in self._graph.astream(
                graph_input,
                context=self._context,
                config={
                    **config,
                    "callbacks": [*self._callbacks, tracker],
                    "run_name": "chat_turn",
                    "metadata": {"thread_id": str(thread_id)},
                },
                stream_mode=["custom", "updates"],
                version="v2",
            ):
                if part["type"] == "custom":
                    data = part["data"]
                    if "stage" in data:
                        yield StageEvent(data["stage"])
                    if "route" in data:
                        route = data["route"]
                        routed_at = self._clock()
                        yield RouteEvent(route)
                    continue
                if "__interrupt__" in part["data"]:
                    pending = dict(part["data"]["__interrupt__"][0].value)
                    continue
                for update in part["data"].values():
                    if not update:
                        continue
                    if "answer" in update:
                        answer = update["answer"]
                    if update.get("guard_findings"):
                        observed["guardrails"] = update["guard_findings"]
                    if update.get("degraded"):
                        observed["degraded"] = True
                    if update.get("standalone_question"):
                        observed["standalone_question"] = update["standalone_question"]
                    if update.get("cache_hit"):
                        observed["cache_hit"] = True
            finished = self._clock()
            if pending is not None:
                await self._store.append_message(
                    thread_id,
                    "assistant",
                    _approval_text(pending),
                    {
                        "phase": 8,
                        "route": route,
                        "approval": {"id": approval_id, "status": "pending", **pending},
                    },
                )
                logger.info("chat_turn_paused_for_approval", route=route)
                yield ApprovalEvent(approval_id, pending)
                return
            if answer is None or route is None:
                raise RuntimeError("turn graph finished without an answer")

            # Canned replies are final the moment they exist; show them before
            # the write. Grounded answers wait for the write so a reload agrees.
            if route == "instant":
                yield AnswerEvent(answer)

            routing_ms = _elapsed_ms(started, routed_at)
            execution_ms = _elapsed_ms(routed_at, finished)
            usage = tracker.usage.summary()
            if usage["llm_calls"]:
                observed["usage"] = usage
            citations = [citation.model_dump(mode="json") for citation in answer.citations]
            yield StageEvent("saving")
            saved = await self._store.append_grounded_answer(
                thread_id,
                answer.answer,
                {
                    "phase": 8,
                    "route": route,
                    "routing_ms": routing_ms,
                    "execution_ms": execution_ms,
                    "citations": citations,
                    **observed,
                },
                citations,
            )
        except Exception as error:
            # The user message is already committed. Record the failure beside it
            # so a reloaded thread shows what happened and a retry does not read as
            # a duplicate question. Persistence must never mask the original failure.
            await self._persist_failure(thread_id, route, error)
            await self._forget(thread_id, approval_id)
            raise

        await self._forget(thread_id, approval_id)
        logger.info(
            "chat_turn_completed",
            route=route,
            routing_ms=routing_ms,
            execution_ms=execution_ms,
            cost_usd=usage["cost_usd"],
            llm_calls=usage["llm_calls"],
        )
        if route != "instant":
            yield AnswerEvent(answer, str(saved["id"]))

    async def _forget(self, thread_id: UUID, approval_id: str) -> None:
        """Drop a finished turn's checkpoints so paused state never accumulates."""
        if self._checkpointed:
            key = self._checkpoint_config(thread_id, approval_id)["configurable"]["thread_id"]
            await self._graph.checkpointer.adelete_thread(key)

    async def _persist_failure(
        self,
        thread_id: UUID,
        route: ChatRoute | None,
        error: BaseException,
    ) -> None:
        code = error_code_for(error)
        try:
            await self._store.append_message(
                thread_id,
                "assistant",
                "",
                {"phase": 8, "route": route, "error_code": code},
            )
        except Exception:
            logger.exception("chat_turn_failure_not_persisted", error_code=code, route=route)


def _elapsed_ms(started: float, finished: float) -> int:
    return max(0, round((finished - started) * 1000))


def _approval_text(request: dict[str, object]) -> str:
    queries = [item["query"] for item in request.get("sub_queries", [])]
    listed = "\n".join(f"- {query}" for query in queries)
    return f"This question needs {len(queries)} searches. Approve the research plan?\n{listed}"
