import asyncio
from types import SimpleNamespace

from pydantic import BaseModel, Field

from app.guardrails.moderation import OpenAIModerator


class _Categories(BaseModel):
    violence: bool = False
    self_harm: bool = Field(default=False, alias="self-harm")


def _client(result=None, error: Exception | None = None):
    async def create(**kwargs):
        if error:
            raise error
        return SimpleNamespace(results=[result])

    return SimpleNamespace(moderations=SimpleNamespace(create=create))


def test_returns_flagged_categories_by_api_name() -> None:
    result = SimpleNamespace(flagged=True, categories=_Categories(**{"self-harm": True}))
    moderator = OpenAIModerator(_client(result))
    assert asyncio.run(moderator.flagged_categories("x")) == ["self-harm"]


def test_unflagged_text_returns_nothing() -> None:
    result = SimpleNamespace(flagged=False, categories=_Categories())
    assert asyncio.run(OpenAIModerator(_client(result)).flagged_categories("x")) == []


def test_fails_open_when_the_api_is_down() -> None:
    moderator = OpenAIModerator(_client(error=TimeoutError("down")))
    assert asyncio.run(moderator.flagged_categories("x")) == []
