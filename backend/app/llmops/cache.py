"""Caching for a RAG system, from cheapest to most valuable hit.

* CachedQueryEmbedder: every turn embeds its question once for the answer cache
  and again for retrieval, and the research agent often repeats a search.
  An LRU with single-flight makes the second embedding free and collapses
  concurrent identical requests into one API call.
* SemanticAnswerCache: a paraphrase of a question answered in the last hour
  ("Apple FY25 revenue?" vs "What was Apple's revenue in fiscal 2025?") returns
  the stored grounded answer, skipping routing, retrieval and generation.

Embedding similarity alone is unsafe for financial questions: "revenue in
2024" and "revenue in 2025" embed almost identically. A hit therefore also
requires the same self-queried companies and years and the same numbers.
"""

import asyncio
import re
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from time import monotonic

import numpy as np
import structlog

from app.assistant.outputs import GroundedAnswer
from app.retrieval.embeddings import QueryEmbedder
from app.retrieval.query_analysis import extract_filters

logger = structlog.get_logger(__name__)

_NUMBER = re.compile(r"\d+(?:\.\d+)?")
# Years are already in the signature as normalised fiscal years, so "FY24" and
# "fiscal 2024" must not differ again as raw numbers.
_YEAR_TOKEN = re.compile(r"\b(?:fy\s*'?\d{2}|20\d{2})\b", re.IGNORECASE)


def normalize_question(text: str) -> str:
    return " ".join(text.split()).casefold().rstrip("?.! ")


class CachedQueryEmbedder:
    def __init__(self, inner: QueryEmbedder, *, max_entries: int = 2048) -> None:
        self._inner = inner
        self._max_entries = max_entries
        self._cache: OrderedDict[str, list[float]] = OrderedDict()
        self._in_flight: dict[str, asyncio.Future[list[float]]] = {}
        self.hits = 0
        self.misses = 0

    async def embed_query(self, query: str) -> list[float]:
        key = " ".join(query.split())
        if (cached := self._cache.get(key)) is not None:
            self._cache.move_to_end(key)
            self.hits += 1
            return cached
        if (pending := self._in_flight.get(key)) is not None:
            self.hits += 1
            return await asyncio.shield(pending)

        self.misses += 1
        future: asyncio.Future[list[float]] = asyncio.get_running_loop().create_future()
        self._in_flight[key] = future
        try:
            vector = await self._inner.embed_query(query)
        except BaseException as error:
            future.set_exception(error)
            future.exception()  # mark retrieved; waiters still re-raise it
            raise
        else:
            future.set_result(vector)
            self._cache[key] = vector
            if len(self._cache) > self._max_entries:
                self._cache.popitem(last=False)
            return vector
        finally:
            self._in_flight.pop(key, None)


@dataclass(frozen=True)
class CachedAnswer:
    route: str
    answer: GroundedAnswer
    similarity: float


@dataclass
class _Entry:
    question: str
    signature: tuple
    vector: np.ndarray
    route: str
    answer: GroundedAnswer
    expires_at: float


def _signature(question: str) -> tuple:
    filters = extract_filters(question)
    numbers = tuple(sorted(set(_NUMBER.findall(_YEAR_TOKEN.sub(" ", question)))))
    return filters.tickers, filters.fiscal_years, numbers


class SemanticAnswerCache:
    def __init__(
        self,
        embedder: QueryEmbedder,
        *,
        threshold: float = 0.95,
        ttl_seconds: float = 3600,
        max_entries: int = 512,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._embedder = embedder
        self.threshold = threshold
        self._ttl = ttl_seconds
        self._max_entries = max_entries
        self._clock = clock
        self._entries: list[_Entry] = []

    async def _vector(self, question: str) -> np.ndarray:
        vector = np.asarray(await self._embedder.embed_query(question), dtype=np.float32)
        norm = np.linalg.norm(vector)
        return vector / norm if norm else vector

    def _evict_expired(self) -> None:
        now = self._clock()
        self._entries = [entry for entry in self._entries if entry.expires_at > now]

    async def get(self, question: str) -> CachedAnswer | None:
        self._evict_expired()
        signature = _signature(question)
        # Cheap metadata check first: no embedding call unless a candidate exists.
        candidates = [entry for entry in self._entries if entry.signature == signature]
        if not candidates:
            return None
        try:
            vector = await self._vector(question)
        except Exception:
            logger.warning("answer_cache_lookup_failed", exc_info=True)
            return None
        # One matrix-vector product scores every candidate (vectors are unit length).
        scores = np.stack([entry.vector for entry in candidates]) @ vector
        best = int(np.argmax(scores))
        if float(scores[best]) < self.threshold:
            return None
        entry = candidates[best]
        return CachedAnswer(entry.route, entry.answer, round(float(scores[best]), 4))

    async def put(self, question: str, route: str, answer: GroundedAnswer) -> None:
        try:
            vector = await self._vector(question)
        except Exception:
            logger.warning("answer_cache_store_failed", exc_info=True)
            return
        key = normalize_question(question)
        self._entries = [entry for entry in self._entries if entry.question != key]
        self._entries.append(
            _Entry(key, _signature(question), vector, route, answer, self._clock() + self._ttl)
        )
        if len(self._entries) > self._max_entries:
            self._entries.pop(0)

    def __len__(self) -> int:
        return len(self._entries)
