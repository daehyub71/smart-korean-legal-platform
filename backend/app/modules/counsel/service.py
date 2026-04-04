"""법률 상담 핵심 비즈니스 로직."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from typing import Any

from app.core.embedding_client import EmbeddingClient
from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.core.qdrant_service import QdrantService
from app.modules.counsel.prompts import COUNSEL_SYSTEM_PROMPT, build_counsel_prompt

logger = logging.getLogger(__name__)

# Qdrant 컬렉션 이름
COLLECTION_LAWS = "laws"
COLLECTION_PRECEDENTS = "precedents"

# 면책 조항
DISCLAIMER = "본 답변은 법률 자문이 아닌 참고용 정보입니다."


def _sse_event(data: dict[str, Any]) -> str:
    """SSE 형식 이벤트 문자열을 생성한다."""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


class CounselService:
    """법률 상담 서비스.

    벡터 검색, MCP 법령/판례 검색, LLM 스트리밍을 조합하여
    법률 상담 응답을 생성한다.
    """

    def __init__(
        self,
        mcp: MCPClient,
        llm: LLMClient,
        qdrant: QdrantService,
        embedding: EmbeddingClient,
    ) -> None:
        self.mcp = mcp
        self.llm = llm
        self.qdrant = qdrant
        self.embedding = embedding

    async def consult(self, question: str) -> AsyncIterator[str]:
        """법률 상담 메인 플로우.

        1. Qdrant 벡터 검색으로 유사 법령/판례 조회
        2. MCP를 통해 법령/판례 텍스트 검색
        3. 컨텍스트를 조합하여 LLM 스트리밍 응답 생성

        Args:
            question: 사용자 법률 질문

        Yields:
            SSE 형식 이벤트 문자열
        """
        # 검색 시작 알림
        yield _sse_event({"type": "searching", "message": "관련 법령 검색 중..."})

        # 1. 임베딩 생성
        query_vector = await self.embedding.embed(question, query=True)

        # 2. Qdrant 벡터 검색
        law_results = await self._search_qdrant(COLLECTION_LAWS, query_vector)
        precedent_results = await self._search_qdrant(COLLECTION_PRECEDENTS, query_vector)

        # 3. MCP 검색 (API 키 문제 등 오류 시 빈 결과로 대체)
        mcp_laws = await self._search_mcp_laws(question)
        mcp_precedents = await self._search_mcp_precedents(question)

        # 4. 출처 정보 구성
        law_sources = self._build_law_sources(law_results, mcp_laws)
        precedent_sources = self._build_precedent_sources(precedent_results, mcp_precedents)

        # 출처 이벤트 전송
        yield _sse_event({
            "type": "sources",
            "laws": law_sources,
            "precedents": precedent_sources,
        })

        # 5. 컨텍스트 구성
        law_context = self._format_law_context(law_sources)
        precedent_context = self._format_precedent_context(precedent_sources)

        # 6. 프롬프트 구성
        prompt = build_counsel_prompt(question, law_context, precedent_context)

        # 7. LLM 스트리밍 응답
        async for chunk in self.llm.stream(
            prompt=prompt,
            system=COUNSEL_SYSTEM_PROMPT,
        ):
            yield _sse_event({"type": "answer_chunk", "text": chunk})

        # 8. 완료 이벤트
        yield _sse_event({"type": "done", "disclaimer": DISCLAIMER})

    async def _search_qdrant(
        self,
        collection: str,
        query_vector: list[float],
    ) -> list[dict[str, Any]]:
        """Qdrant 벡터 검색을 수행한다.

        컬렉션이 없거나 오류 발생 시 빈 리스트를 반환한다.
        """
        try:
            results = await self.qdrant.search(collection, query_vector, limit=5)
            return [{"id": r.id, "score": r.score, **r.payload} for r in results]
        except Exception:
            logger.warning("Qdrant 검색 실패: collection=%s", collection, exc_info=True)
            return []

    async def _search_mcp_laws(self, query: str) -> list[dict[str, Any]]:
        """MCP 법령 검색. 오류 시 빈 리스트 반환."""
        try:
            return await self.mcp.search_law(query, display=5)
        except Exception:
            logger.warning("MCP 법령 검색 실패", exc_info=True)
            return []

    async def _search_mcp_precedents(self, query: str) -> list[dict[str, Any]]:
        """MCP 판례 검색. 오류 시 빈 리스트 반환."""
        try:
            return await self.mcp.search_precedents(query, display=5)
        except Exception:
            logger.warning("MCP 판례 검색 실패", exc_info=True)
            return []

    def _build_law_sources(
        self,
        qdrant_results: list[dict[str, Any]],
        mcp_results: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        """법령 출처 목록을 구성한다."""
        sources: list[dict[str, str]] = []
        seen_titles: set[str] = set()

        # Qdrant 결과
        for r in qdrant_results:
            title = r.get("title", r.get("law_name", ""))
            if title and title not in seen_titles:
                seen_titles.add(title)
                sources.append({
                    "type": "law",
                    "title": title,
                    "content": r.get("content", ""),
                })

        # MCP 결과
        for r in mcp_results:
            # MCP 응답은 text 필드에 JSON 문자열이 들어올 수 있음
            title = r.get("text", r.get("law_name", ""))
            if isinstance(title, str) and len(title) > 200:
                # JSON 문자열인 경우 파싱 시도
                try:
                    parsed = json.loads(title)
                    title = parsed.get("법령명", parsed.get("law_name", title[:100]))
                except (json.JSONDecodeError, AttributeError):
                    title = title[:100]
            if title and title not in seen_titles:
                seen_titles.add(title)
                sources.append({
                    "type": "law",
                    "title": title,
                    "content": r.get("content", ""),
                })

        return sources

    def _build_precedent_sources(
        self,
        qdrant_results: list[dict[str, Any]],
        mcp_results: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        """판례 출처 목록을 구성한다."""
        sources: list[dict[str, str]] = []
        seen_titles: set[str] = set()

        # Qdrant 결과
        for r in qdrant_results:
            title = r.get("title", r.get("case_name", ""))
            if title and title not in seen_titles:
                seen_titles.add(title)
                sources.append({
                    "type": "precedent",
                    "title": title,
                    "content": r.get("content", r.get("summary", "")),
                })

        # MCP 결과
        for r in mcp_results:
            title = r.get("text", r.get("case_name", ""))
            if isinstance(title, str) and len(title) > 200:
                try:
                    parsed = json.loads(title)
                    title = parsed.get("사건명", parsed.get("case_name", title[:100]))
                except (json.JSONDecodeError, AttributeError):
                    title = title[:100]
            if title and title not in seen_titles:
                seen_titles.add(title)
                sources.append({
                    "type": "precedent",
                    "title": title,
                    "content": r.get("content", ""),
                })

        return sources

    def _format_law_context(self, sources: list[dict[str, str]]) -> str:
        """법령 출처를 LLM 컨텍스트 문자열로 변환한다."""
        if not sources:
            return ""
        lines = []
        for i, s in enumerate(sources, 1):
            lines.append(f"{i}. {s['title']}")
            if s.get("content"):
                lines.append(f"   {s['content'][:500]}")
        return "\n".join(lines)

    def _format_precedent_context(self, sources: list[dict[str, str]]) -> str:
        """판례 출처를 LLM 컨텍스트 문자열로 변환한다."""
        if not sources:
            return ""
        lines = []
        for i, s in enumerate(sources, 1):
            lines.append(f"{i}. {s['title']}")
            if s.get("content"):
                lines.append(f"   {s['content'][:500]}")
        return "\n".join(lines)
