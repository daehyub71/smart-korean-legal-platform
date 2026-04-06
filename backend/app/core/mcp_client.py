"""korean-law-mcp 원격 엔드포인트 HTTP 클라이언트.

MCP Streamable HTTP 프로토콜을 사용한다:
1. initialize 호출 → 세션 ID 획득
2. 이후 요청에 mcp-session-id 헤더 포함
"""

import asyncio
import time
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

    MCP Streamable HTTP 프로토콜로 원격 엔드포인트에 요청을 보낸다.
    """

    def __init__(self, settings: Settings) -> None:
        self.endpoint = settings.mcp_endpoint
        self._api_key = settings.law_api_key
        self._client = httpx.AsyncClient(timeout=120.0)
        self._session_id: str | None = None
        self._request_id = 0
        self._last_call_time = 0.0
        self._min_interval = 2.0  # 최소 2초 간격

    async def _ensure_session(self) -> None:
        """세션이 없으면 초기화한다. 429 시 자동 재시도."""
        if self._session_id:
            return

        self._request_id += 1
        for attempt in range(5):
            response = await self._client.post(
                self.endpoint,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                },
                json={
                    "jsonrpc": "2.0",
                    "id": self._request_id,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "sklp", "version": "0.1.0"},
                    },
                },
            )
            if response.status_code == 429:
                wait = (attempt + 1) * 10
                await asyncio.sleep(wait)
                continue
            break

        response.raise_for_status()
        self._session_id = response.headers.get("mcp-session-id")

    async def call_tool(self, tool_name: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """MCP 도구를 호출한다.

        Args:
            tool_name: MCP 도구 이름
            params: 도구 파라미터

        Returns:
            MCP 응답 데이터
        """
        await self._ensure_session()

        # 최소 간격 보장 (rate limit 방지)
        elapsed = time.monotonic() - self._last_call_time
        if elapsed < self._min_interval:
            await asyncio.sleep(self._min_interval - elapsed)

        # 법제처 API 키가 있으면 자동 주입
        arguments = dict(params or {})
        if self._api_key and "apiKey" not in arguments:
            arguments["apiKey"] = self._api_key

        self._request_id += 1

        # 429 자동 재시도 (최대 3회, 지수 백오프)
        for attempt in range(3):
            response = await self._client.post(
                self.endpoint,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                    "mcp-session-id": self._session_id or "",
                },
                json={
                    "jsonrpc": "2.0",
                    "id": self._request_id,
                    "method": "tools/call",
                    "params": {
                        "name": tool_name,
                        "arguments": arguments,
                    },
                },
            )
            self._last_call_time = time.monotonic()

            if response.status_code == 429:
                wait = (attempt + 1) * 10  # 10초, 20초, 30초
                await asyncio.sleep(wait)
                continue
            break

        # 세션 만료 시 재초기화 (400 또는 404)
        if response.status_code in (400, 404):
            self._session_id = None
            await self._ensure_session()
            return await self.call_tool(tool_name, params)

        response.raise_for_status()
        result = response.json()

        if "error" in result:
            raise RuntimeError(f"MCP error: {result['error']}")

        return dict(result.get("result", {}))

    async def search_law(self, query: str, display: int = 20) -> list[dict[str, Any]]:
        """법령 검색."""
        result = await self.call_tool("search_law", {"query": query, "display": display})
        return list(result.get("content", []))

    async def search_precedents(self, query: str, display: int = 20) -> list[dict[str, Any]]:
        """판례 검색."""
        result = await self.call_tool("search_precedents", {"query": query, "display": display})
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

    async def search_ai_law(self, query: str) -> dict[str, Any]:
        """자연어 AI 법령 검색."""
        return await self.call_tool("search_ai_law", {"query": query})

    async def search_all(self, query: str, display: int = 20) -> dict[str, Any]:
        """전체 통합 검색."""
        return await self.call_tool("search_all", {"query": query, "display": display})

    async def close(self) -> None:
        """HTTP 클라이언트 종료."""
        await self._client.aclose()
