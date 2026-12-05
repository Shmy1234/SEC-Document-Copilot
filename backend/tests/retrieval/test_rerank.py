import asyncio
from datetime import date
from uuid import UUID

from langchain_core.runnables import RunnableLambda

from app.retrieval.rerank import CrossEncoderReranker, LLMReranker, RankedPassages
from app.retrieval.schemas import ChunkReference, FusedChunk, SourcePassage


def passage(number: int) -> SourcePassage:
    chunk = ChunkReference(
        chunk_id=UUID(int=number),
        document_id=UUID(int=999),
        chunk_index=number,
        text=f"passage {number}",
        page_number=None,
        section="MD&A",
        ticker="AAPL",
        company_name="Apple Inc.",
        filing_type="10-K",
        filing_date=date(2025, 10, 31),
        fiscal_year=2025,
        accession_number="0000320193-25-000079",
        source_url="https://www.sec.gov/example",
    )
    return SourcePassage(center=FusedChunk(chunk=chunk, rrf_score=1 / (60 + number)))


POOL = [passage(n) for n in range(5)]


def ids(passages) -> list[int]:
    return [p.center.chunk.chunk_index for p in passages]


def llm(order=None, error=None) -> LLMReranker:
    seen = {}

    def run(messages):
        seen["messages"] = messages
        if error:
            raise error
        return RankedPassages(order=order)

    reranker = LLMReranker(RunnableLambda(run))
    reranker.seen = seen
    return reranker


def test_llm_reranker_reorders_and_stamps_rerank_rank() -> None:
    result = asyncio.run(llm([3, 1]).rerank("q", POOL, top_k=3))
    assert ids(result) == [3, 1, 0]  # chosen first, then fused order
    assert [p.center.rerank_rank for p in result] == [1, 2, 3]


def test_llm_reranker_ignores_invalid_and_duplicate_indexes() -> None:
    result = asyncio.run(llm([9, 2, 2, -1]).rerank("q", POOL, top_k=2))
    assert ids(result) == [2, 0]


def test_llm_reranker_fails_open_to_fused_order() -> None:
    result = asyncio.run(llm(error=TimeoutError()).rerank("q", POOL, top_k=2))
    assert ids(result) == [0, 1]


def test_llm_reranker_sends_truncated_passages() -> None:
    reranker = llm([0])
    long = passage(0)
    long.center.chunk.text = "x" * 5000
    asyncio.run(reranker.rerank("q", [long, passage(1)], top_k=1))
    assert len(reranker.seen["messages"][1].content) < 2000


def test_cross_encoder_sorts_by_score() -> None:
    reranker = CrossEncoderReranker()

    class FakeModel:
        def predict(self, pairs):
            return [0.1, 0.9, 0.5, 0.0, 0.3]

    reranker._model = FakeModel()
    assert ids(asyncio.run(reranker.rerank("q", POOL, top_k=3))) == [1, 2, 4]
