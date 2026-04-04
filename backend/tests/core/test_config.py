"""Config 테스트."""

from app.core.config import Settings


def test_settings_defaults() -> None:
    """기본값이 올바르게 설정되는지 확인."""
    settings = Settings()
    assert settings.mcp_endpoint == "https://korean-law-mcp.fly.dev/mcp"
    assert settings.qdrant_url == "http://localhost:6333"
    assert settings.kordoc_service_url == "http://localhost:4000"
    assert settings.database_url == "sqlite:///./sklp.db"


def test_settings_from_env(monkeypatch: object) -> None:
    """환경변수에서 설정을 읽는지 확인."""
    import os

    os.environ["ANTHROPIC_API_KEY"] = "test-key-123"
    os.environ["QDRANT_URL"] = "http://qdrant:6333"

    settings = Settings()
    assert settings.anthropic_api_key == "test-key-123"
    assert settings.qdrant_url == "http://qdrant:6333"

    # 정리
    del os.environ["ANTHROPIC_API_KEY"]
    del os.environ["QDRANT_URL"]
