"""메인 앱 라우터 등록 테스트."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    """헬스체크 엔드포인트가 동작한다."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_all_module_routes_registered() -> None:
    """5개 모듈의 라우트가 모두 등록되어 있다."""
    routes = [r.path for r in app.routes if hasattr(r, "path")]

    # Module A — 법률 상담
    assert "/api/counsel" in routes

    # Module B — 판례 분석
    assert "/api/cases/search" in routes
    assert "/api/cases/{case_id}" in routes

    # Module C — 문서 작성
    assert "/api/docs/types" in routes
    assert "/api/docs/generate" in routes

    # Module D — 법령 추적
    assert "/api/tracker/watch" in routes
    assert "/api/tracker/list" in routes

    # Module E — 개발 체크
    assert "/api/dev-check/analyze" in routes


def test_openapi_schema_available() -> None:
    """OpenAPI 스키마(Swagger)가 제공된다."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "Smart Korean Legal Platform"
    assert "/api/counsel" in schema["paths"]
    assert "/api/cases/search" in schema["paths"]
    assert "/api/docs/types" in schema["paths"]
    assert "/api/tracker/watch" in schema["paths"]
    assert "/api/dev-check/analyze" in schema["paths"]


def test_cors_headers() -> None:
    """CORS 헤더가 올바르게 설정된다."""
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
