import asyncio

import pytest

from app.assistant.outputs import GroundedAnswer
from app.llmops.cache import CachedQueryEmbedder, SemanticAnswerCache


class VectorEmbedder:
    """Maps known questions to fixed vectors and counts calls."""

    def __init__(self, vectors: dict[str, list[float]], delay: float = 0.0) -> None:
        self.vectors = vectors
        self.calls: list[str] = []
        self.delay = delay

    async def embed_query(self, query: str) -> list[float]:
        self.calls.append(query)
        if self.delay:
            await asyncio.sleep(self.delay)
        if query not in self.vectors:
            raise RuntimeError("embedding API down")
        return self.vectors[query]


class Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


ANSWER = GroundedAnswer(answer="Apple's total net sales were $391,035 million.")
Q = "What was Apple's revenue in fiscal 2025?"
PARAPHRASE = "Apple fiscal 2025 revenue?"
OTHER_YEAR = "What was Apple's revenue in fiscal 2024?"
OTHER_CO = "What was Microsoft's revenue in fiscal 2025?"
SAME = [1.0, 0.0, 0.0]
NEAR = [0.99, 0.05, 0.0]


def test_embedder_caches_and_normalizes_whitespace() -> None:
    inner = VectorEmbedder({"a b": SAME})
    cached = CachedQueryEmbedder(inner)

    async def run():
        await cached.embed_query("a b")
        await cached.embed_query("a   b")

    asyncio.run(run())
    assert inner.calls == ["a b"]
    assert (cached.hits, cached.misses) == (1, 1)


def test_embedder_single_flights_concurrent_requests() -> None:
    inner = VectorEmbedder({"q": SAME}, delay=0.05)
    cached = CachedQueryEmbedder(inner)

    async def run():
        return await asyncio.gather(*(cached.embed_query("q") for _ in range(5)))

    assert asyncio.run(run()) == [SAME] * 5
    assert inner.calls == ["q"]


def test_embedder_does_not_cache_failures() -> None:
    inner = VectorEmbedder({})
    cached = CachedQueryEmbedder(inner)
    for _ in range(2):
        with pytest.raises(RuntimeError):
            asyncio.run(cached.embed_query("q"))
    assert len(inner.calls) == 2


def test_embedder_evicts_least_recently_used() -> None:
    inner = VectorEmbedder({"a": SAME, "b": SAME, "c": SAME})
    cached = CachedQueryEmbedder(inner, max_entries=2)

    async def run():
        for query in ["a", "b", "a", "c", "a", "b"]:
            await cached.embed_query(query)

    asyncio.run(run())
    assert inner.calls == ["a", "b", "c", "b"]


def _cache(**kwargs):
    embedder = VectorEmbedder(
        {Q: SAME, PARAPHRASE: NEAR, OTHER_YEAR: SAME, OTHER_CO: SAME, "unrelated": [0, 1, 0]}
    )
    return SemanticAnswerCache(embedder, **kwargs), embedder


def test_paraphrase_hits_the_cache() -> None:
    cache, _ = _cache()

    async def run():
        await cache.put(Q, "quick_rag", ANSWER)
        return await cache.get(PARAPHRASE)

    hit = asyncio.run(run())
    assert hit is not None and hit.answer == ANSWER and hit.route == "quick_rag"
    assert hit.similarity > 0.95


@pytest.mark.parametrize("question", [OTHER_YEAR, OTHER_CO])
def test_identical_embedding_with_different_year_or_company_misses(question) -> None:
    cache, embedder = _cache()

    async def run():
        await cache.put(Q, "quick_rag", ANSWER)
        return await cache.get(question)

    assert asyncio.run(run()) is None
    assert question not in embedder.calls  # rejected before paying for an embedding


def test_entries_expire() -> None:
    clock = Clock()
    cache, _ = _cache(ttl_seconds=60, clock=clock)
    asyncio.run(cache.put(Q, "quick_rag", ANSWER))
    clock.now = 61
    assert asyncio.run(cache.get(Q)) is None
    assert len(cache) == 0


def test_low_similarity_misses_and_lookup_failures_fail_open() -> None:
    cache, _ = _cache()
    asyncio.run(cache.put("unrelated", "quick_rag", ANSWER))
    assert asyncio.run(cache.get("unrelated question that cannot embed")) is None


def test_re_putting_a_question_replaces_it_and_capacity_is_bounded() -> None:
    cache, _ = _cache(max_entries=1)

    async def run():
        await cache.put(Q, "quick_rag", ANSWER)
        await cache.put(Q, "deep_rag", ANSWER)
        await cache.put(OTHER_CO, "quick_rag", ANSWER)

    asyncio.run(run())
    assert len(cache) == 1


def test_fiscal_year_spellings_share_a_cache_entry() -> None:
    cache = SemanticAnswerCache(
        VectorEmbedder({"MSFT cloud FY24": SAME, "MSFT cloud fiscal 2024": SAME})
    )

    async def run():
        await cache.put("MSFT cloud FY24", "quick_rag", ANSWER)
        return await cache.get("MSFT cloud fiscal 2024")

    assert asyncio.run(run()) is not None
