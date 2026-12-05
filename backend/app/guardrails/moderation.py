"""Optional model-based moderation layer (OpenAI omni-moderation)."""

from typing import Protocol

import structlog
from openai import AsyncOpenAI

logger = structlog.get_logger(__name__)


class Moderator(Protocol):
    async def flagged_categories(self, text: str) -> list[str]: ...


class OpenAIModerator:
    """Returns flagged categories; fails open so a moderation outage never takes
    the product down. The deterministic guards and grounding still apply."""

    def __init__(self, client: AsyncOpenAI, model: str = "omni-moderation-latest") -> None:
        self._client = client
        self._model = model

    async def flagged_categories(self, text: str) -> list[str]:
        try:
            response = await self._client.moderations.create(model=self._model, input=text)
        except Exception:
            logger.warning("moderation_unavailable", exc_info=True)
            return []
        result = response.results[0]
        if not result.flagged:
            return []
        categories = result.categories.model_dump(by_alias=True)
        return sorted(name for name, hit in categories.items() if hit)
