"""Conversation memory: rewrite follow-ups into standalone questions.

Retrieval, the answer cache and the grounding check all work on one question
at a time, so "What about Microsoft?" after a question on Apple's cloud revenue
must become "What was Microsoft's cloud revenue in fiscal 2025?" before
anything searches. Only questions that look like follow-ups pay for the
rewrite; a self-contained question goes straight through.
"""

import json
import re
from collections.abc import Sequence
from typing import Literal

import structlog
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field

logger = structlog.get_logger(__name__)

Role = Literal["user", "assistant"]
Turn = tuple[Role, str]

MAX_HISTORY_TURNS = 6
MAX_TURN_CHARS = 600

_FOLLOW_UP = re.compile(
    r"^(?:and|also|what about|how about|same (?:for|question)|compare (?:that|it|them)|"
    r"why|how come|what else|then)\b"
    r"|\b(?:it|its|they|their|them|that|those|this|these|the same|previous|prior one)\b",
    re.IGNORECASE,
)


class StandaloneQuestion(BaseModel):
    question: str = Field(min_length=1)


CONDENSE_INSTRUCTIONS = """Rewrite the user's latest message as one standalone question about SEC
filings, resolving pronouns and implied companies, metrics and periods from the conversation.
Do not answer it. Do not add facts that are not in the conversation. If it is already
standalone, return it unchanged."""


def needs_context(question: str, history: Sequence[Turn]) -> bool:
    if not history:
        return False
    return bool(_FOLLOW_UP.search(question)) or len(question.split()) <= 4


def recent(history: Sequence[Turn]) -> list[dict[str, str]]:
    return [
        {"role": role, "content": text[:MAX_TURN_CHARS]}
        for role, text in list(history)[-MAX_HISTORY_TURNS:]
        if text.strip()
    ]


async def condense(
    question: str,
    history: Sequence[Turn],
    model: Runnable[list[BaseMessage], StandaloneQuestion],
) -> str:
    payload = {"conversation": recent(history), "latest": question}
    try:
        result = await model.ainvoke(
            [SystemMessage(CONDENSE_INSTRUCTIONS), HumanMessage(json.dumps(payload))]
        )
    except Exception:
        # Memory is an enhancement; the literal question is still answerable.
        logger.warning("condense_failed", exc_info=True)
        return question
    return result.question.strip() or question
