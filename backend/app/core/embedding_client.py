"""Upstage Solar Embedding 클라이언트."""

import httpx

from app.core.config import Settings

UPSTAGE_EMBEDDING_URL = "https://api.upstage.ai/v1/embeddings"
# 문서 저장용 / 검색 쿼리용 모델 분리
MODEL_PASSAGE = "embedding-passage"
MODEL_QUERY = "embedding-query"


class EmbeddingClient:
    """Upstage Solar Embedding API 래퍼.

    텍스트를 4096차원 벡터로 변환한다.
    문서 저장 시 embedding-passage, 검색 시 embedding-query를 사용한다.
    """

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.upstage_api_key
        self._client = httpx.AsyncClient(timeout=30.0)

    async def embed(self, text: str, query: bool = True) -> list[float]:
        """단일 텍스트를 임베딩한다.

        Args:
            text: 임베딩할 텍스트
            query: True면 검색용(query), False면 저장용(passage)

        Returns:
            4096차원 벡터
        """
        model = MODEL_QUERY if query else MODEL_PASSAGE
        response = await self._client.post(
            UPSTAGE_EMBEDDING_URL,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "input": text,
            },
        )
        response.raise_for_status()
        data = response.json()
        embedding: list[float] = data["data"][0]["embedding"]
        return embedding

    async def embed_batch(self, texts: list[str], query: bool = False) -> list[list[float]]:
        """여러 텍스트를 배치 임베딩한다.

        Args:
            texts: 임베딩할 텍스트 리스트
            query: True면 검색용(query), False면 저장용(passage)

        Returns:
            벡터 리스트
        """
        model = MODEL_QUERY if query else MODEL_PASSAGE
        response = await self._client.post(
            UPSTAGE_EMBEDDING_URL,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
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
