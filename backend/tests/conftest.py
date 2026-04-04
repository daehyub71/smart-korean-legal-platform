"""공통 테스트 설정."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    """FastAPI 테스트 클라이언트."""
    return TestClient(app)
