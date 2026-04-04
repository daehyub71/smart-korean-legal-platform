"""FastAPI 의존성 주입 모듈."""

from app.core.config import Settings


def get_settings() -> Settings:
    """설정 싱글톤 반환."""
    return Settings()
