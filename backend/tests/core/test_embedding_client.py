"""Embedding Client 테스트."""

from app.core.config import Settings
from app.core.embedding_client import EMBEDDING_MODEL, EmbeddingClient


def test_embedding_client_init() -> None:
    """임베딩 클라이언트가 올바르게 초기화되는지 확인."""
    settings = Settings()
    client = EmbeddingClient(settings)
    assert client is not None


def test_embedding_model_constant() -> None:
    """임베딩 모델 상수 확인."""
    assert EMBEDDING_MODEL == "solar-embedding-1-large"
