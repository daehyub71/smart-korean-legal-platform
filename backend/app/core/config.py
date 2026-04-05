"""환경변수 기반 설정 관리."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """애플리케이션 설정."""

    # Claude API
    anthropic_api_key: str = ""

    # korean-law-mcp
    mcp_endpoint: str = "https://korean-law-mcp.fly.dev/mcp"
    law_api_key: str = ""

    # Upstage Solar Embedding
    upstage_api_key: str = ""

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""

    # kordoc 마이크로서비스
    kordoc_service_url: str = "http://localhost:4000"

    # Gmail API
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_refresh_token: str = ""

    # Database
    database_url: str = "sqlite:///./sklp.db"

    model_config = {
        "env_file": ("../.env", ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }
