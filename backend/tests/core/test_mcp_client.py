"""MCP Client 테스트."""

import json

import pytest

from app.core.config import Settings
from app.core.mcp_client import MCPClient


@pytest.fixture
def mcp_client() -> MCPClient:
    """MCP 클라이언트 인스턴스."""
    settings = Settings()
    return MCPClient(settings)


def test_mcp_client_init(mcp_client: MCPClient) -> None:
    """MCP 클라이언트가 올바르게 초기화되는지 확인."""
    assert mcp_client.endpoint == "https://korean-law-mcp.fly.dev/mcp"
    assert mcp_client._session_id is None


@pytest.mark.asyncio
async def test_mcp_client_session_init(mcp_client: MCPClient, httpx_mock) -> None:  # type: ignore[no-untyped-def]
    """세션 초기화가 올바르게 동작하는지 확인."""
    # initialize 응답
    httpx_mock.add_response(
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "protocolVersion": "2025-03-26",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "korean-law", "version": "2.3.1"},
            },
        },
        headers={"mcp-session-id": "test-session-123"},
    )

    await mcp_client._ensure_session()
    assert mcp_client._session_id == "test-session-123"

    # 초기화 요청 검증
    request = httpx_mock.get_request()
    assert request is not None
    body = json.loads(request.content)
    assert body["method"] == "initialize"


@pytest.mark.asyncio
async def test_mcp_client_call_tool_with_session(mcp_client: MCPClient, httpx_mock) -> None:  # type: ignore[no-untyped-def]
    """세션 기반으로 도구 호출이 올바르게 동작하는지 확인."""
    # 1. initialize 응답
    httpx_mock.add_response(
        json={"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-03-26"}},
        headers={"mcp-session-id": "test-session-456"},
    )
    # 2. tools/call 응답
    httpx_mock.add_response(
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "result": {"content": [{"text": "테스트 법령"}]},
        },
    )

    result = await mcp_client.call_tool("search_ai_law", {"query": "임대차"})
    assert result["content"][0]["text"] == "테스트 법령"

    # 두 번째 요청(tools/call)에 세션 ID가 포함되는지 검증
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    tool_request = requests[1]
    assert tool_request.headers.get("mcp-session-id") == "test-session-456"
    body = json.loads(tool_request.content)
    assert body["method"] == "tools/call"
    assert body["params"]["name"] == "search_ai_law"
