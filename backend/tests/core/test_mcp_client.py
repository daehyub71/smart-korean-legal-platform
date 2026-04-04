"""MCP Client 테스트."""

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


@pytest.mark.asyncio
async def test_mcp_client_call_tool_mock(mcp_client: MCPClient, httpx_mock) -> None:  # type: ignore[no-untyped-def]
    """call_tool이 올바른 JSON-RPC 요청을 보내는지 확인."""
    httpx_mock.add_response(
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"content": [{"text": "테스트 법령"}]},
        }
    )

    result = await mcp_client.call_tool("search_ai_law", {"query": "임대차"})
    assert result["content"][0]["text"] == "테스트 법령"

    # 요청 검증
    request = httpx_mock.get_request()
    assert request is not None
    import json

    body = json.loads(request.content)
    assert body["method"] == "tools/call"
    assert body["params"]["name"] == "search_ai_law"
