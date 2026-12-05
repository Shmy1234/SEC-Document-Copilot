"""Second-stage reranking between hybrid retrieval and the answer model.

Hybrid search (pgvector + full-text, fused with RRF) is tuned for recall: it
gets the right passage into the top 20. A reranker reads query and passage
together and is tuned for precision: it moves that passage into the top 5 the
model actually sees. Rerankers fail open; a broken reranker returns the fused
order rather than failing the turn.
"""

import asyncio
import json
from collections.abc import Sequence
from typing import Protocol

import structlog
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field

from app.retrieval.schemas import SourcePassage

logger = structlog.get_logger(__name__)

PASSAGE_PREVIEW_CHARS = 700


class Reranker(Protocol):
    async def rerank(
        self, query: str, passages: Sequence[SourcePassage], *, top_k: int
    ) -> list[SourcePassage]: ...


def _apply_order(
    passages: Sequence[SourcePassage], order: Sequence[int], top_k: int
) -> list[SourcePassage]:
    """Reorder by model-chosen indexes. Unknown and repeated indexes are dropped and
    anything the model left out keeps its fused order after the chosen ones."""
    seen: set[int] = set()
    ranked: list[int] = []
    for index in order:
        if 0 <= index < len(passages) and index not in seen:
            seen.add(index)
            ranked.append(index)
    ranked += [index for index in range(len(passages)) if index not in seen]
    result = []
    for rank, index in enumerate(ranked[:top_k], start=1):
        passage = passages[index]
        center = passage.center.model_copy(update={"rerank_rank": rank})
        result.append(passage.model_copy(update={"center": center}))
    return result


class RankedPassages(BaseModel):
    order: list[int] = Field(
        description="Passage indexes, most relevant first. Omit irrelevant passages."
    )


LISTWISE_INSTRUCTIONS = """You rank SEC filing passages for a research question.
Return passage indexes ordered by how directly each passage answers the question.
Prefer passages with the exact figures, periods and company asked about. Omit passages
that are irrelevant. Return only indexes."""


class LLMReranker:
    """Listwise reranking with a fast chat model: one call ranks every candidate."""

    def __init__(self, model: Runnable[list[BaseMessage], RankedPassages]) -> None:
        self._model = model

    async def rerank(
        self, query: str, passages: Sequence[SourcePassage], *, top_k: int
    ) -> list[SourcePassage]:
        if len(passages) <= 1:
            return _apply_order(passages, [], top_k)
        payload = {
            "question": query,
            "passages": [
                {
                    "index": index,
                    "source": passage.center.chunk.citation_label,
                    "section": passage.center.chunk.section,
                    "text": passage.center.chunk.text[:PASSAGE_PREVIEW_CHARS],
                }
                for index, passage in enumerate(passages)
            ],
        }
        try:
            ranked = await self._model.ainvoke(
                [SystemMessage(LISTWISE_INSTRUCTIONS), HumanMessage(json.dumps(payload))]
            )
        except Exception:
            logger.warning("rerank_failed", reranker="llm", exc_info=True)
            return list(passages[:top_k])
        return _apply_order(passages, ranked.order, top_k)


class CrossEncoderReranker:
    """Local cross-encoder (default bge-reranker-base). Needs the `rerank` extra.

    No per-query API cost; the model loads once on first use and scores run in a
    worker thread so the event loop stays free.
    """

    def __init__(self, model_name: str = "BAAI/bge-reranker-base") -> None:
        self._model_name = model_name
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(self._model_name)
        return self._model

    async def rerank(
        self, query: str, passages: Sequence[SourcePassage], *, top_k: int
    ) -> list[SourcePassage]:
        if len(passages) <= 1:
            return _apply_order(passages, [], top_k)
        pairs = [(query, passage.center.chunk.text) for passage in passages]
        try:
            scores = await asyncio.to_thread(lambda: list(self._load().predict(pairs)))
        except Exception:
            logger.warning("rerank_failed", reranker="cross_encoder", exc_info=True)
            return list(passages[:top_k])
        order = sorted(range(len(passages)), key=lambda index: -float(scores[index]))
        return _apply_order(passages, order, top_k)
