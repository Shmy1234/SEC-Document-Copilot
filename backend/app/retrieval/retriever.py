import asyncio
from collections.abc import Callable
from contextlib import AbstractContextManager
from uuid import UUID

from sqlalchemy.orm import Session

from app.retrieval.embeddings import QueryEmbedder
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import (
    full_text_search,
    read_chunk,
    read_neighbors_for_many,
    read_surrounding_chunks,
    semantic_search,
)
from app.retrieval.query_analysis import relax
from app.retrieval.rerank import Reranker
from app.retrieval.schemas import (
    ChunkReference,
    FusedChunk,
    RankedChunk,
    RetrievalFilters,
    SourcePassage,
)

# The reranker sees this many fused candidates per passage it returns.
RERANK_POOL_FACTOR = 4


class DocumentRetriever:
    def __init__(
        self,
        *,
        session_factory: Callable[[], AbstractContextManager[Session]],
        embedder: QueryEmbedder,
        reranker: Reranker | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._embedder = embedder
        self._reranker = reranker

    @property
    def embedder(self) -> QueryEmbedder:
        return self._embedder

    @property
    def session_factory(self) -> Callable[[], AbstractContextManager[Session]]:
        return self._session_factory

    async def retrieve(
        self,
        query: str,
        *,
        top_k: int = 10,
        candidate_k: int = 50,
        filters: RetrievalFilters | None = None,
        neighbor_window: int = 1,
        relax_filters: bool = False,
    ) -> list[SourcePassage]:
        if top_k < 1:
            raise ValueError("top_k must be greater than zero")
        if candidate_k < top_k:
            raise ValueError("candidate_k must be greater than or equal to top_k")
        if neighbor_window < 0:
            raise ValueError("neighbor_window must not be negative")

        active: RetrievalFilters | None = filters or RetrievalFilters()
        while active is not None:
            fused = await self._fuse(query, candidate_k, active)
            if fused or not relax_filters:
                break
            # Self-queried filters can be wrong (fiscal vs calendar year); loosen
            # them one step at a time rather than answer from nothing.
            active = relax(active)
        if self._reranker is not None and len(fused) > top_k:
            pool = [SourcePassage(center=item) for item in fused[: top_k * RERANK_POOL_FACTOR]]
            reranked = await self._reranker.rerank(query, pool, top_k=top_k)
            fused = [passage.center for passage in reranked]
        else:
            fused = fused[:top_k]
        neighbors = await asyncio.to_thread(
            self._neighbors_sync, [item.chunk for item in fused], neighbor_window
        )
        return [
            SourcePassage(
                center=item,
                previous_chunks=neighbors[item.chunk.chunk_id][0],
                next_chunks=neighbors[item.chunk.chunk_id][1],
            )
            for item in fused
        ]

    async def _fuse(
        self, query: str, candidate_k: int, filters: RetrievalFilters
    ) -> list[FusedChunk]:
        # Full-text search needs no embedding, so it runs while the query is
        # embedded; each search uses its own pooled session.
        semantic, full_text = await asyncio.gather(
            self._semantic(query, candidate_k, filters),
            asyncio.to_thread(self._full_text_sync, query, candidate_k, filters),
        )
        return reciprocal_rank_fusion([semantic, full_text])

    async def _semantic(
        self, query: str, limit: int, filters: RetrievalFilters
    ) -> list[RankedChunk]:
        query_embedding = await self._embedder.embed_query(query)
        return await asyncio.to_thread(self._semantic_sync, query_embedding, limit, filters)

    def _semantic_sync(
        self, query_embedding: list[float], limit: int, filters: RetrievalFilters
    ) -> list[RankedChunk]:
        with self._session_factory() as session:
            return semantic_search(session, query_embedding, limit=limit, filters=filters)

    def _full_text_sync(
        self, query: str, limit: int, filters: RetrievalFilters
    ) -> list[RankedChunk]:
        with self._session_factory() as session:
            return full_text_search(session, query, limit=limit, filters=filters)

    def _neighbors_sync(
        self, chunks: list[ChunkReference], window: int
    ) -> dict[UUID, tuple[list[ChunkReference], list[ChunkReference]]]:
        with self._session_factory() as session:
            return read_neighbors_for_many(session, chunks, window=window)

    async def read_chunk(self, chunk_id: UUID) -> ChunkReference | None:
        return await asyncio.to_thread(self._read_chunk_sync, chunk_id)

    def _read_chunk_sync(self, chunk_id: UUID) -> ChunkReference | None:
        with self._session_factory() as session:
            return read_chunk(session, chunk_id)

    async def read_surrounding_chunks(
        self,
        chunk_id: UUID,
        *,
        window: int = 1,
    ) -> dict[str, list[ChunkReference]] | None:
        return await asyncio.to_thread(self._read_surrounding_chunks_sync, chunk_id, window)

    def _read_surrounding_chunks_sync(
        self,
        chunk_id: UUID,
        window: int,
    ) -> dict[str, list[ChunkReference]] | None:
        with self._session_factory() as session:
            chunk = read_chunk(session, chunk_id)
            if chunk is None:
                return None
            previous, next_chunks = read_surrounding_chunks(session, chunk, window=window)
            return {"previous_chunks": previous, "next_chunks": next_chunks}
