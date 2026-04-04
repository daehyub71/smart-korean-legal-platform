"""Qdrant Service 테스트."""

from app.core.config import Settings
from app.core.qdrant_service import VECTOR_SIZE, QdrantService


def test_qdrant_service_init() -> None:
    """Qdrant 서비스가 올바르게 초기화되는지 확인."""
    settings = Settings()
    service = QdrantService(settings)
    assert service is not None


def test_vector_size_constant() -> None:
    """Solar Embedding 차원 상수 확인."""
    assert VECTOR_SIZE == 4096
