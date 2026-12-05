from collections.abc import AsyncIterator, Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from app.auth.dependencies import AuthenticatedUser, get_current_user
from app.chat.approval import ApprovalDecision
from app.chat.graph import TurnContext
from app.chat.schemas import (
    ChatMessageResponse,
    ChatThreadResponse,
    CitationSourceResponse,
    CreateThreadRequest,
    StreamChatRequest,
    UIMessage,
    UpdateThreadRequest,
)
from app.chat.streaming import stream_chat_turn
from app.chat.turn import ChatTurn
from app.database.chats import ChatStore, ForbiddenThreadError, ThreadNotFoundError
from app.grounding.validator import GroundingValidator
from app.resources import Resources
from app.retrieval.retriever import DocumentRetriever

router = APIRouter(prefix="/chat", tags=["chat"])


def get_resources(request: Request) -> Resources:
    return request.app.state.resources


ResourcesDependency = Annotated[Resources, Depends(get_resources)]


def get_chat_store(resources: ResourcesDependency) -> ChatStore:
    return ChatStore(resources.supabase)


def get_document_retriever(resources: ResourcesDependency) -> DocumentRetriever:
    # Built once in the lifespan with its reranker; see app/resources.py.
    return resources.retriever


def get_grounding_validator() -> GroundingValidator:
    return GroundingValidator()


ChatStoreDependency = Annotated[ChatStore, Depends(get_chat_store)]
RetrieverDependency = Annotated[DocumentRetriever, Depends(get_document_retriever)]
GroundingDependency = Annotated[GroundingValidator, Depends(get_grounding_validator)]


def get_chat_turn(
    resources: ResourcesDependency,
    store: ChatStoreDependency,
    retriever: RetrieverDependency,
    grounding_validator: GroundingDependency,
) -> ChatTurn:
    return ChatTurn(
        store=store,
        context=TurnContext(
            models=resources.models,
            retriever=retriever,
            grounding_validator=grounding_validator,
            moderator=resources.moderator,
            answer_cache=resources.answer_cache,
            approval=getattr(resources, "approval_policy", None),
        ),
        callbacks=resources.callbacks,
        graph=getattr(resources, "turn_graph", None),
    )


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
ChatTurnDependency = Annotated[ChatTurn, Depends(get_chat_turn)]


def map_thread_error(error: Exception) -> HTTPException:
    if isinstance(error, ThreadNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")
    if isinstance(error, ForbiddenThreadError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Thread access denied")
    raise error


def _citation_chunk_response(chunk: dict[str, object]) -> dict[str, object]:
    return {
        "chunk_id": chunk["id"],
        "chunk_index": chunk["chunk_index"],
        "text": chunk["text"],
        "page_number": chunk.get("page_number"),
        "section": chunk.get("section"),
        "kind": chunk.get("kind", "narrative"),
    }


@router.get("/threads", response_model=list[ChatThreadResponse])
async def list_threads(
    user: CurrentUser,
    store: ChatStoreDependency,
) -> list[dict[str, object]]:
    return await store.list_threads(user.id)


@router.post("/threads", response_model=ChatThreadResponse)
async def create_thread(
    request: CreateThreadRequest,
    user: CurrentUser,
    store: ChatStoreDependency,
) -> dict[str, object]:
    if user.email is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authenticated user email is required",
        )
    await store.ensure_user(user.id, user.email)
    return await store.create_thread(user.id, request.title)


@router.patch("/threads/{thread_id}", response_model=ChatThreadResponse)
async def update_thread(
    thread_id: UUID,
    request: UpdateThreadRequest,
    user: CurrentUser,
    store: ChatStoreDependency,
) -> dict[str, object]:
    try:
        return await store.update_thread_title(user.id, thread_id, request.title)
    except (ThreadNotFoundError, ForbiddenThreadError) as error:
        raise map_thread_error(error) from error


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread(
    thread_id: UUID,
    user: CurrentUser,
    store: ChatStoreDependency,
) -> None:
    try:
        await store.delete_thread(user.id, thread_id)
    except (ThreadNotFoundError, ForbiddenThreadError) as error:
        raise map_thread_error(error) from error


@router.get("/threads/{thread_id}/messages", response_model=list[ChatMessageResponse])
async def list_messages(
    thread_id: UUID,
    user: CurrentUser,
    store: ChatStoreDependency,
) -> list[dict[str, object]]:
    try:
        return await store.list_messages(user.id, thread_id)
    except (ThreadNotFoundError, ForbiddenThreadError) as error:
        raise map_thread_error(error) from error


@router.get(
    "/messages/{message_id}/citations/{citation_index}/source",
    response_model=CitationSourceResponse,
)
async def get_citation_source(
    message_id: UUID,
    citation_index: int,
    user: CurrentUser,
    store: ChatStoreDependency,
) -> dict[str, object]:
    row = await store.get_citation_source(user.id, message_id, citation_index)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Citation not found")
    chunk = row["document_chunks"]
    document = chunk["source_documents"]
    page_number = chunk.get("page_number")
    section = chunk.get("section")
    table = chunk.get("document_tables") or {}
    location_parts = []
    if page_number is not None:
        location_parts.append(f"page {page_number}")
    if section:
        location_parts.append(section)
    return {
        "chunk_id": row["chunk_id"],
        "chunk_index": chunk["chunk_index"],
        "citation_index": row["citation_index"],
        "quoted_text": row["quoted_text"],
        "chunk_text": chunk["text"],
        "company_name": document["company_name"],
        "filing_type": document["filing_type"],
        "filing_date": document["filing_date"],
        "page_number": page_number,
        "section": section,
        "source_url": document["source_url"],
        "citation_label": f"{document['ticker']} {document['filing_type']}",
        "location_label": ", ".join(location_parts) or "unknown location",
        "kind": chunk.get("kind", "narrative"),
        "table_title": table.get("title"),
        "table_units": table.get("units"),
        "row_start": chunk.get("row_start"),
        "row_end": chunk.get("row_end"),
        "source_locator": chunk.get("source_locator") or {},
        "previous_chunks": [_citation_chunk_response(item) for item in row["previous_chunks"]],
        "next_chunks": [_citation_chunk_response(item) for item in row["next_chunks"]],
    }


def _message_text(message: UIMessage) -> str:
    if message.content and message.content.strip():
        return message.content
    return "".join(part.text or "" for part in message.parts if part.type == "text")


def conversation_history(messages: list[UIMessage]) -> list[tuple[str, str]]:
    """Earlier turns, oldest first, without the latest user message."""
    last_user = max(
        (index for index, message in enumerate(messages) if message.role == "user"), default=0
    )
    return [
        (message.role, text)
        for message in messages[:last_user]
        if message.role in {"user", "assistant"} and (text := _message_text(message)).strip()
    ]


def latest_user_text(messages: list[UIMessage]) -> str:
    # Only the newest user message is the question. Falling back to an earlier
    # one would silently re-ask a previous question when the new one is blank.
    latest = next((message for message in reversed(messages) if message.role == "user"), None)
    if latest is not None:
        if latest.content and latest.content.strip():
            return latest.content
        part_text = "".join(part.text or "" for part in latest.parts if part.type == "text")
        if part_text.strip():
            return part_text
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail="A non-blank user message is required",
    )


def admit_turn(resources: Resources, user_id: UUID) -> Callable[[], None]:
    """Apply the per-user rate limit and take an in-flight slot.

    Returns an idempotent release for the slot. Raises 429 (with Retry-After)
    for a user over their limit and 503 when the server is at capacity.
    """
    limiter = getattr(resources, "rate_limiter", None)
    if limiter is not None and (wait := limiter.acquire(str(user_id))):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many questions; try again shortly",
            headers={"Retry-After": str(int(wait))},
        )
    slots = getattr(resources, "turn_slots", None)
    if slots is None:
        return lambda: None
    if not slots.try_acquire():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is at capacity; try again shortly",
            headers={"Retry-After": "2"},
        )
    released = False

    def release() -> None:
        nonlocal released
        if not released:
            released = True
            slots.release()

    return release


async def _release_when_done(
    stream: AsyncIterator[str], release: Callable[[], None]
) -> AsyncIterator[str]:
    try:
        async for chunk in stream:
            yield chunk
    finally:
        release()


@router.post("/stream")
async def stream_chat(
    request: StreamChatRequest,
    user: CurrentUser,
    store: ChatStoreDependency,
    turn: ChatTurnDependency,
    resources: ResourcesDependency,
) -> StreamingResponse:
    try:
        await store.get_thread(user.id, request.thread_id)
    except (ThreadNotFoundError, ForbiddenThreadError) as error:
        raise map_thread_error(error) from error

    user_text = latest_user_text(request.messages)
    release = admit_turn(resources, user.id)

    # Auth and ownership already failed as HTTP above. Everything from here runs
    # inside the stream so the client sees real stage progress, and failures
    # arrive as typed data-error parts rather than a dead connection.
    return StreamingResponse(
        _release_when_done(
            stream_chat_turn(
                turn.run(
                    thread_id=request.thread_id,
                    question=user_text,
                    history=conversation_history(request.messages),
                )
            ),
            release,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        # Backstop: a client that disconnects before the body starts never runs
        # the generator's finally, so the slot is also released after the response.
        background=BackgroundTask(release),
    )


@router.post("/threads/{thread_id}/approvals/{approval_id}")
async def resolve_approval(
    thread_id: UUID,
    approval_id: str,
    decision: ApprovalDecision,
    user: CurrentUser,
    store: ChatStoreDependency,
    turn: ChatTurnDependency,
    resources: ResourcesDependency,
) -> StreamingResponse:
    """Approve, edit or decline a paused research plan and stream the answer."""
    try:
        await store.get_thread(user.id, thread_id)
    except (ThreadNotFoundError, ForbiddenThreadError) as error:
        raise map_thread_error(error) from error
    if not await turn.has_pending_approval(thread_id, approval_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No pending approval with that id"
        )

    release = admit_turn(resources, user.id)
    return StreamingResponse(
        _release_when_done(
            stream_chat_turn(
                turn.resume(
                    thread_id=thread_id,
                    approval_id=approval_id,
                    decision=decision.model_dump(),
                )
            ),
            release,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        background=BackgroundTask(release),
    )
