"""Upstage Solar Embedding 클라이언트."""

import httpx

from app.core.config import Settings

UPSTAGE_EMBEDDING_URL = "https://api.upstage.ai/v1/solar/embeddings"
EMBEDDING_MODEL = "solar-embedding-1-large"


class EmbeddingClient:
    """Upstage Solar Embedding API 래퍼.

    텍스트를 4096차원 벡터로 변환한다.
    """

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.upstage_api_key
        self._client = httpx.AsyncClient(timeout=30.0)

    async def embed(self, text: str) -> list[float]:
        """단일 텍스트를 임베딩한다.

        Args:
            text: 임베딩할 텍스트

        Returns:
            4096차원 벡터
        """
        response = await self._client.post(
            UPSTAGE_EMBEDDING_URL,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": EMBEDDING_MODEL,
                "input": text,
            },
        )
        response.raise_for_status()
        data = response.json()
        embedding: list[float] = data["data"][0]["embedding"]
        return embedding

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """여러 텍스트를 배치 임베딩한다.

        Args:
            texts: 임베딩할 텍스트 리스트

        Returns:
            벡터 리스트
        """
        response = await self._client.post(
            UPSTAGE_EMBEDDING_URL,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": EMBEDDING_MODEL,
                "input": texts,
            },
        )
        response.raise_for_status()
        data = response.json()
        embeddings: list[list[float]] = [item["embedding"] for item in data["data"]]
        return embeddings

    async def close(self) -> None:
        """HTTP 클라이언트 종료."""
        await self._client.aclose()
