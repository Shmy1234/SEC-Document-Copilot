"""The three LLM roles a chat turn uses, as LangChain runnables.

Each role is a runnable over a message list so the turn graph never depends on a
provider class. Production builds them from ChatOpenAI; tests pass
RunnableLambdas that return scripted outputs.

Every role sits behind a per-model circuit breaker with a fallback model (see
app/llm/resilience.py), so one provider outage degrades quality, not uptime.
"""

import re
from dataclasses import dataclass

from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI
from pydantic import SecretStr, ValidationError

from app.assistant.outputs import AgentAnswer
from app.assistant.planner import ResearchPlan
from app.assistant.tools import RESEARCH_TOOL_SPECS
from app.chat.memory import StandaloneQuestion
from app.chat.routing import ModelRouteDecision
from app.config import Settings
from app.llm.resilience import CircuitBreaker, resilient
from app.retrieval.rerank import RankedPassages

Messages = list[BaseMessage]


@dataclass(frozen=True)
class ChatModels:
    route: Runnable[Messages, ModelRouteDecision]
    quick_answer: Runnable[Messages, AgentAnswer]
    research: Runnable[Messages, AIMessage]
    # Optional roles: a turn without them skips planning / LLM reranking.
    planner: Runnable[Messages, ResearchPlan] | None = None
    rerank: Runnable[Messages, RankedPassages] | None = None
    condense: Runnable[Messages, StandaloneQuestion] | None = None


_REASONING_MODEL = re.compile(r"^(?:ft:)?(?:gpt-5|o\d)")


def is_reasoning_model(model: str) -> bool:
    return bool(_REASONING_MODEL.match(model.removeprefix("openai:")))


def _chat_model(settings: Settings, model: str, effort: str | None = None) -> ChatOpenAI:
    extra = {"reasoning_effort": effort} if effort and is_reasoning_model(model) else {}
    return ChatOpenAI(
        model=model.removeprefix("openai:"),
        api_key=SecretStr(settings.OPENAI_API_KEY),
        timeout=60,
        max_retries=2,
        **extra,
    )


def build_chat_models(settings: Settings) -> ChatModels:
    names = {
        "fast": settings.OPENAI_FAST_MODEL,
        "chat": settings.OPENAI_CHAT_MODEL,
        "fallback": settings.OPENAI_FALLBACK_MODEL,
        "router": settings.OPENAI_ROUTER_MODEL,
    }
    efforts = {
        "fast": settings.OPENAI_FAST_REASONING_EFFORT,
        "router": settings.OPENAI_FAST_REASONING_EFFORT,
        "chat": settings.OPENAI_CHAT_REASONING_EFFORT,
        "fallback": settings.OPENAI_CHAT_REASONING_EFFORT,
    }
    models = {
        role: _chat_model(settings, name, efforts[role]) for role, name in names.items() if name
    }
    breakers: dict[str, CircuitBreaker] = {}

    def breaker(name: str) -> CircuitBreaker:
        # One breaker per model, shared by every role that calls it.
        return breakers.setdefault(name, CircuitBreaker(name))

    def backup_for(role: str) -> str | None:
        backup = "fallback" if "fallback" in models else ("chat" if role == "fast" else "fast")
        return backup if names[backup] != names[role] else None

    def build(role: str, shape) -> object:
        backup = backup_for(role)
        return resilient(
            shape(models[role]),
            shape(models[backup]) if backup else None,
            breaker=breaker(names[role]),
        )

    def route_shape(model: ChatOpenAI):
        # One retry when the model returns a decision that fails validation.
        return model.with_structured_output(ModelRouteDecision).with_retry(
            retry_if_exception_type=(ValidationError, OutputParserException),
            stop_after_attempt=2,
        )

    if "router" in models:
        # A distilled router answers first; the prompted fast model backs it up.
        route = resilient(
            route_shape(models["router"]),
            route_shape(models["fast"]),
            breaker=breaker(names["router"]),
        )
    else:
        route = build("fast", route_shape)

    return ChatModels(
        route=route,
        quick_answer=build("fast", lambda m: m.with_structured_output(AgentAnswer)),
        # tool_choice="any" makes every step a tool call, so the run always ends
        # through submit_answer with a structured answer.
        research=build("chat", lambda m: m.bind_tools(RESEARCH_TOOL_SPECS, tool_choice="any")),
        planner=build("fast", lambda m: m.with_structured_output(ResearchPlan)),
        rerank=build("fast", lambda m: m.with_structured_output(RankedPassages)),
        condense=build("fast", lambda m: m.with_structured_output(StandaloneQuestion)),
    )
