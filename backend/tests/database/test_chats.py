import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from app.database.chats import ChatStore, ForbiddenThreadError, ThreadNotFoundError


class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    def __init__(self, rows: list[dict[str, object]], insert_rows: list[dict[str, object]]):
        self.rows = rows
        self.insert_rows = insert_rows
        self.filters: dict[str, object] = {}
        self.reverse = False
        self.order_key: str | None = None
        self.limit_count: int | None = None
        self.insert_payload: dict[str, object] | None = None
        self.deleting = False

    def select(self, _columns: str):
        return self

    def delete(self):
        self.deleting = True
        return self

    def eq(self, key: str, value: object):
        self.filters[key] = value
        return self

    def order(self, key: str, desc: bool = False):
        self.order_key = key
        self.reverse = desc
        return self

    def limit(self, count: int):
        self.limit_count = count
        return self

    def insert(self, payload: dict[str, object]):
        self.insert_payload = payload
        return self

    def upsert(self, payload: dict[str, object], on_conflict: str):
        self.insert_payload = payload
        return self

    def execute(self):
        if self.insert_payload is not None:
            now = datetime.now(UTC).isoformat()
            row = {"id": str(uuid4()), "created_at": now, **self.insert_payload}
            self.insert_rows.append(row)
            return FakeResponse([row])

        rows = [
            row
            for row in self.rows
            if all(str(row.get(key)) == str(value) for key, value in self.filters.items())
        ]
        if self.deleting:
            for row in rows:
                self.rows.remove(row)
            return FakeResponse(rows)
        if self.order_key is not None:
            rows.sort(key=lambda row: row[self.order_key], reverse=self.reverse)
        if self.limit_count is not None:
            rows = rows[: self.limit_count]
        return FakeResponse(rows)


class FakeClient:
    def __init__(self, tables: dict[str, list[dict[str, object]]]):
        self.tables = tables
        self.rpc_calls: list[tuple[str, dict[str, object]]] = []

    def table(self, name: str):
        rows = self.tables.setdefault(name, [])
        return FakeQuery(rows, rows)

    def rpc(self, name: str, params: dict[str, object]):
        self.rpc_calls.append((name, params))
        thread_id = str(params["p_thread_id"])
        messages = self.tables.setdefault("chat_messages", [])
        position = (
            max(
                (int(row["position"]) for row in messages if row["thread_id"] == thread_id),
                default=-1,
            )
            + 1
        )
        message = {
            "id": str(uuid4()),
            "thread_id": thread_id,
            "position": position,
            "role": params.get("p_role", "assistant"),
            "content": params["p_content"],
            "message_data": params["p_message_data"],
        }
        return FakeQuery([], [message]).insert(message)


@pytest.fixture
def ids() -> tuple[UUID, UUID, UUID]:
    return uuid4(), uuid4(), uuid4()


@pytest.mark.anyio
async def test_chat_store_lists_only_threads_owned_by_user(ids) -> None:
    user_id, other_user_id, thread_id = ids
    client = FakeClient(
        {
            "chat_threads": [
                {
                    "id": str(thread_id),
                    "user_id": str(user_id),
                    "title": "Owned",
                    "updated_at": "2026-01-02T00:00:00+00:00",
                },
                {
                    "id": str(uuid4()),
                    "user_id": str(other_user_id),
                    "title": "Other",
                    "updated_at": "2026-01-03T00:00:00+00:00",
                },
            ]
        }
    )

    rows = await ChatStore(client).list_threads(user_id)

    assert [row["title"] for row in rows] == ["Owned"]


@pytest.mark.anyio
async def test_chat_store_ensures_authenticated_user_profile(ids) -> None:
    user_id, _other_user_id, _thread_id = ids
    client = FakeClient({"users": []})

    await ChatStore(client).ensure_user(user_id, "analyst@equity-research-assistant.example")

    assert client.tables["users"][0]["id"] == str(user_id)
    assert client.tables["users"][0]["email"] == "analyst@equity-research-assistant.example"


@pytest.mark.anyio
async def test_chat_store_rejects_thread_owned_by_another_user(ids) -> None:
    user_id, other_user_id, thread_id = ids
    client = FakeClient({"chat_threads": [{"id": str(thread_id), "user_id": str(other_user_id)}]})

    with pytest.raises(ForbiddenThreadError):
        await ChatStore(client).get_thread(user_id, thread_id)


@pytest.mark.anyio
async def test_chat_store_deletes_only_the_requested_thread(ids) -> None:
    user_id, _other_user_id, thread_id = ids
    kept_id = uuid4()
    client = FakeClient(
        {
            "chat_threads": [
                {"id": str(thread_id), "user_id": str(user_id)},
                {"id": str(kept_id), "user_id": str(user_id)},
            ]
        }
    )

    await ChatStore(client).delete_thread(user_id, thread_id)

    assert [row["id"] for row in client.tables["chat_threads"]] == [str(kept_id)]


@pytest.mark.anyio
async def test_chat_store_refuses_to_delete_another_users_thread(ids) -> None:
    user_id, other_user_id, thread_id = ids
    client = FakeClient({"chat_threads": [{"id": str(thread_id), "user_id": str(other_user_id)}]})

    with pytest.raises(ForbiddenThreadError):
        await ChatStore(client).delete_thread(user_id, thread_id)

    assert len(client.tables["chat_threads"]) == 1


@pytest.mark.anyio
async def test_chat_store_appends_message_after_existing_position(ids) -> None:
    _user_id, _other_user_id, thread_id = ids
    client = FakeClient(
        {
            "chat_messages": [
                {"thread_id": str(thread_id), "position": 0},
                {"thread_id": str(thread_id), "position": 1},
            ]
        }
    )

    row = await ChatStore(client).append_message(thread_id, "assistant", "Hello", {"phase": 3})

    assert row["position"] == 2
    assert row["content"] == "Hello"
    assert client.rpc_calls[0][0] == "append_chat_message_atomic"


@pytest.mark.anyio
async def test_chat_store_raises_not_found_for_unknown_thread(ids) -> None:
    user_id, _other_user_id, thread_id = ids

    with pytest.raises(ThreadNotFoundError):
        await ChatStore(FakeClient({"chat_threads": []})).get_thread(user_id, thread_id)


@pytest.mark.anyio
async def test_chat_store_persists_grounded_answer_with_one_atomic_rpc(ids) -> None:
    _user_id, _other_user_id, thread_id = ids
    client = FakeClient({"chat_messages": [], "message_citations": []})
    citations = [
        {
            "chunk_id": str(uuid4()),
            "citation_index": 0,
            "quoted_text": "Services revenue increased.",
        }
    ]

    row = await ChatStore(client).append_grounded_answer(
        thread_id,
        "Services revenue increased.",
        {"phase": 6, "citations": citations},
        citations,
    )

    assert row["role"] == "assistant"
    assert client.rpc_calls == [
        (
            "append_grounded_answer_atomic",
            {
                "p_thread_id": str(thread_id),
                "p_content": "Services revenue increased.",
                "p_message_data": {"phase": 6, "citations": citations},
                "p_citations": citations,
            },
        )
    ]


@pytest.mark.anyio
async def test_chat_store_isolates_threads_for_forty_users() -> None:
    users = [uuid4() for _ in range(40)]
    rows = [
        {
            "id": str(uuid4()),
            "user_id": str(user_id),
            "title": f"Analyst {index}",
            "updated_at": f"2026-01-01T00:{index:02d}:00+00:00",
        }
        for index, user_id in enumerate(users)
    ]
    store = ChatStore(FakeClient({"chat_threads": rows}))

    results = await asyncio.gather(*(store.list_threads(user_id) for user_id in users))

    assert len(results) == 40
    assert all(len(threads) == 1 for threads in results)
    assert [threads[0]["title"] for threads in results] == [
        f"Analyst {index}" for index in range(40)
    ]
