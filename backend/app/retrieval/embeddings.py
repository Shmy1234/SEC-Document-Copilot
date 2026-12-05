from typing import Protocol

from openai import AsyncOpenAI


class QueryEmbedder(Protocol):
    async def embed_query(self, query: str) -> list[float]:
        """Return an embedding vector for a user query."""


class OpenAIQueryEmbedder:
    """Settings arrive through the constructor so importing retrieval never
    requires a configured environment (offline evals and tooling import it)."""

    def __init__(
        self,
        client: AsyncOpenAI,
        *,
        model: str = "text-embedding-3-small",
        dimensions: int = 1536,
    ) -> None:
        self._client = client
        self._model = model
        self._dimensions = dimensions

    async def embed_query(self, query: str) -> list[float]:
        normalized = query.strip()
        if not normalized:
            raise ValueError("query must not be blank")

        response = await self._client.embeddings.create(
            model=self._model,
            input=[normalized],
            dimensions=self._dimensions,
            encoding_format="float",
        )
        vector = list(response.data[0].embedding)
        if len(vector) != self._dimensions:
            raise ValueError(
                f"query embedding dimension {len(vector)} did not match {self._dimensions}"
            )
        return vector
