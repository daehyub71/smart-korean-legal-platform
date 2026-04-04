"""Qdrant 벡터 검색 서비스."""

from dataclasses import dataclass
from typing import Any

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.core.config import Settings

# Solar Embedding 차원
VECTOR_SIZE = 4096


@dataclass
class SearchResult:
    """벡터 검색 결과."""

    id: str
    score: float
    payload: dict[str, Any]


class QdrantService:
    """Qdrant 벡터 DB 서비스.

    컬렉션 관리, upsert, 유사도 검색을 제공한다.
    """

    def __init__(self, settings: Settings) -> None:
        self._client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
        )

    async def create_collection(self, name: str, vector_size: int = VECTOR_SIZE) -> None:
        """컬렉션을 생성한다.

        Args:
            name: 컬렉션 이름
            vector_size: 벡터 차원 수
        """
        collections = await self._client.get_collections()
        existing = [c.name for c in collections.collections]

        if name not in existing:
            await self._client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )

    async def upsert(
        self,
        collection: str,
        points: list[dict[str, Any]],
    ) -> None:
        """벡터를 삽입/업데이트한다.

        Args:
            collection: 컬렉션 이름
            points: [{"id": str, "vector": list[float], "payload": dict}, ...]
        """
        qdrant_points = [
            PointStruct(
                id=p["id"],
                vector=p["vector"],
                payload=p.get("payload", {}),
            )
            for p in points
        ]

        await self._client.upsert(
            collection_name=collection,
            points=qdrant_points,
        )

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        limit: int = 10,
    ) -> list[SearchResult]:
        """유사도 검색을 수행한다.

        Args:
            collection: 컬렉션 이름
            query_vector: 쿼리 벡터
            limit: 최대 결과 수

        Returns:
            검색 결과 리스트
        """
        results = await self._client.query_points(
            collection_name=collection,
            query=query_vector,
            limit=limit,
        )

        return [
            SearchResult(
                id=str(r.id),
                score=r.score,
                payload=r.payload or {},
            )
            for r in results.points
        ]

    async def delete_collection(self, name: str) -> None:
        """컬렉션을 삭제한다."""
        await self._client.delete_collection(collection_name=name)

    async def close(self) -> None:
        """클라이언트를 종료한다."""
        await self._client.close()
