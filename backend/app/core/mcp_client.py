"""korean-law-mcp 원격 엔드포인트 HTTP 클라이언트."""

from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Settings


@dataclass
class LawResult:
    """법령 검색 결과."""

    law_id: str
    law_name: str
    law_type: str = ""
    content: str = ""


@dataclass
class PrecedentResult:
    """판례 검색 결과."""

    case_id: str
    case_name: str
    court: str = ""
    date: str = ""
    summary: str = ""


class MCPClient:
    """korean-law-mcp HTTP 클라이언트.

    MCP 원격 엔드포인트에 JSON-RPC 요청을 보낸다.
    """

    def __init__(self, settings: Settings) -> None:
        self.endpoint = settings.mcp_endpoint
        self._client = httpx.AsyncClient(timeout=60.0)

    async def call_tool(self, tool_name: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """MCP 도구를 호출한다.

        Args:
            tool_name: MCP 도구 이름
            params: 도구 파라미터

        Returns:
            MCP 응답 데이터
        """
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": params or {},
            },
        }

        response = await self._client.post(self.endpoint, json=payload)
        response.raise_for_status()
        result = response.json()

        if "error" in result:
            raise RuntimeError(f"MCP error: {result['error']}")

        return dict(result.get("result", {}))

    async def search_law(self, query: str) -> list[dict[str, Any]]:
        """법령 검색."""
        result = await self.call_tool("search_ai_law", {"query": query})
        return list(result.get("content", []))

    async def search_precedents(self, query: str) -> list[dict[str, Any]]:
        """판례 검색."""
        result = await self.call_tool("search_precedents", {"query": query})
        return list(result.get("content", []))

    async def get_law_text(self, law_id: str) -> dict[str, Any]:
        """법령 전문 조회."""
        return await self.call_tool("get_law_text", {"lawId": law_id})

    async def get_precedent_text(self, case_id: str) -> dict[str, Any]:
        """판례 전문 조회."""
        return await self.call_tool("get_precedent_text", {"caseId": case_id})

    async def compare_old_new(self, law_id: str) -> dict[str, Any]:
        """신구법 대비."""
        return await self.call_tool("compare_old_new", {"lawId": law_id})

    async def get_law_history(self, law_id: str) -> dict[str, Any]:
        """법령 개정 이력 조회."""
        return await self.call_tool("get_law_history", {"lawId": law_id})

    async def chain_action_basis(self, query: str) -> dict[str, Any]:
        """법체계 → 해석례 → 판례 → 심판례 일괄 조회."""
        return await self.call_tool("chain_action_basis", {"query": query})

    async def chain_amendment_track(self, law_id: str) -> dict[str, Any]:
        """신구대비 + 조문 개정이력 추적."""
        return await self.call_tool("chain_amendment_track", {"lawId": law_id})

    async def get_daily_to_legal(self, term: str) -> dict[str, Any]:
        """일상어 → 법률용어 변환."""
        return await self.call_tool("get_daily_to_legal", {"term": term})

    async def suggest_law_names(self, query: str) -> dict[str, Any]:
        """법령명 자동완성."""
        return await self.call_tool("suggest_law_names", {"query": query})

    async def get_law_tree(self, law_id: str) -> dict[str, Any]:
        """위임구조 트리."""
        return await self.call_tool("get_law_tree", {"lawId": law_id})

    async def get_three_tier(self, law_id: str) -> dict[str, Any]:
        """법률-시행령-시행규칙 3단 비교."""
        return await self.call_tool("get_three_tier", {"lawId": law_id})

    async def summarize_precedent(self, case_id: str) -> dict[str, Any]:
        """판례 요약."""
        return await self.call_tool("summarize_precedent", {"caseId": case_id})

    async def extract_precedent_keywords(self, case_id: str) -> dict[str, Any]:
        """판례 키워드 추출."""
        return await self.call_tool("extract_precedent_keywords", {"caseId": case_id})

    async def find_similar_precedents(self, case_id: str) -> dict[str, Any]:
        """유사 판례 검색."""
        return await self.call_tool("find_similar_precedents", {"caseId": case_id})

    async def get_annexes(self, law_id: str) -> dict[str, Any]:
        """별표/서식 조회."""
        return await self.call_tool("get_annexes", {"lawId": law_id})

    async def get_article_with_precedents(self, law_id: str, article_no: str) -> dict[str, Any]:
        """조문 + 관련 판례 동시 조회."""
        return await self.call_tool("get_article_with_precedents", {"lawId": law_id, "articleNo": article_no})

    async def close(self) -> None:
        """HTTP 클라이언트 종료."""
        await self._client.aclose()
