"""Process-lifetime adapters to external systems.

Everything here holds a connection pool or a TLS session, so it is built once in
the FastAPI lifespan and shared by every request. Building these per request
was the backend's largest source of latency and leaked database connections.
"""

from dataclasses import dataclass, replace

import httpx
from langchain_core.tracers.langchain import LangChainTracer
from langsmith import Client as LangSmithClient
from openai import AsyncOpenAI
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker
from supabase import Client

from app.assistant.models import ChatModels, build_chat_models
from app.auth.verifier import SupabaseTokenVerifier
from app.chat.approval import ApprovalPolicy, build_checkpointer
from app.chat.graph import build_turn_graph
from app.config import Settings
from app.database.engine import (
    create_database_engine,
    create_read_engine,
    create_session_factory,
)
from app.database.supabase import create_service_role_client
from app.guardrails import Moderator, OpenAIModerator
from app.llmops.cache import CachedQueryEmbedder, SemanticAnswerCache
from app.llmops.rate_limit import ConcurrencyLimiter, TokenBucketLimiter
from app.retrieval.embeddings import OpenAIQueryEmbedder
from app.retrieval.rerank import CrossEncoderReranker, LLMReranker, Reranker
from app.retrieval.retriever import DocumentRetriever


@dataclass
class Resources:
    session_factory: sessionmaker[Session]
    openai: AsyncOpenAI
    supabase: Client
    token_verifier: SupabaseTokenVerifier
    models: ChatModels
    tracer: LangChainTracer | None = None
    engine: Engine | None = None
    read_engine: Engine | None = None
    http: httpx.AsyncClient | None = None
    moderator: Moderator | None = None
    retriever: DocumentRetriever | None = None
    answer_cache: SemanticAnswerCache | None = None
    rate_limiter: TokenBucketLimiter | None = None
    turn_slots: ConcurrencyLimiter | None = None
    approval_policy: ApprovalPolicy | None = None
    # Compiled with a checkpointer when approval is on; None uses the default graph.
    turn_graph: object | None = None

    @property
    def callbacks(self) -> list[LangChainTracer]:
        return [self.tracer] if self.tracer is not None else []

    async def aclose(self) -> None:
        if self.tracer is not None:
            # Traces are posted in the background; flush them before exit.
            self.tracer.wait_for_futures()
        await self.openai.close()
        if self.http is not None:
            await self.http.aclose()
        for engine in (self.engine, self.read_engine):
            if engine is not None:
                engine.dispose()


def build_resources(settings: Settings) -> Resources:
    engine = create_database_engine(settings.sqlalchemy_database_url)
    http = httpx.AsyncClient(timeout=5.0)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    session_factory = create_session_factory(engine)
    read_engine = create_read_engine(settings.sqlalchemy_database_url)
    # One embedding cache shared by retrieval and the answer cache: the cache
    # lookup's embedding is reused by the search that follows a miss.
    embedder = CachedQueryEmbedder(
        OpenAIQueryEmbedder(
            openai,
            model=settings.OPENAI_EMBEDDING_MODEL,
            dimensions=settings.OPENAI_EMBEDDING_DIMENSIONS,
        )
    )
    models = build_chat_models(settings)
    if not settings.AGENTIC_PLANNING:
        models = replace(models, planner=None)
    return Resources(
        engine=engine,
        read_engine=read_engine,
        session_factory=session_factory,
        openai=openai,
        moderator=OpenAIModerator(openai) if settings.GUARDRAILS_MODERATION else None,
        supabase=create_service_role_client(),
        http=http,
        token_verifier=SupabaseTokenVerifier(
            http=http,
            supabase_url=settings.SUPABASE_URL,
            anon_key=settings.SUPABASE_ANON_KEY,
        ),
        models=models,
        tracer=build_tracer(settings),
        rate_limiter=TokenBucketLimiter(
            per_minute=settings.RATE_LIMIT_PER_MINUTE, burst=settings.RATE_LIMIT_BURST
        ),
        turn_slots=ConcurrencyLimiter(settings.MAX_CONCURRENT_TURNS),
        approval_policy=(
            ApprovalPolicy(min_sub_queries=settings.APPROVAL_MIN_SUB_QUERIES)
            if settings.REQUIRE_RESEARCH_APPROVAL
            else None
        ),
        turn_graph=(
            build_turn_graph(build_checkpointer()) if settings.REQUIRE_RESEARCH_APPROVAL else None
        ),
        answer_cache=(
            SemanticAnswerCache(
                embedder,
                threshold=settings.SEMANTIC_CACHE_THRESHOLD,
                ttl_seconds=settings.SEMANTIC_CACHE_TTL_SECONDS,
            )
            if settings.SEMANTIC_CACHE
            else None
        ),
        retriever=DocumentRetriever(
            session_factory=create_session_factory(read_engine),
            embedder=embedder,
            reranker=build_reranker(settings, models),
        ),
    )


def build_reranker(settings: Settings, models: ChatModels) -> Reranker | None:
    if settings.RERANKER == "llm" and models.rerank is not None:
        return LLMReranker(models.rerank)
    if settings.RERANKER == "cross_encoder":
        return CrossEncoderReranker(settings.CROSS_ENCODER_MODEL)
    return None


def build_tracer(settings: Settings) -> LangChainTracer | None:
    if not settings.LANGSMITH_TRACING:
        return None
    client = LangSmithClient(
        api_key=settings.LANGSMITH_API_KEY,
        api_url=settings.LANGSMITH_ENDPOINT,
    )
    return LangChainTracer(project_name=settings.LANGSMITH_PROJECT, client=client)
