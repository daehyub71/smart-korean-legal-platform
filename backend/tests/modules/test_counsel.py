"""법률 상담 모듈 테스트."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from app.modules.counsel.prompts import COUNSEL_SYSTEM_PROMPT, build_counsel_prompt
from app.modules.counsel.schemas import (
    CounselRequest,
    CounselResponse,
    HistoryItem,
    SourceItem,
)
from app.modules.counsel.service import CounselService, _sse_event

# ──────────────────────────────────────────────
# 스키마 테스트
# ──────────────────────────────────────────────


class TestCounselRequest:
    """CounselRequest 스키마 테스트."""

    def test_valid_request(self) -> None:
        """정상 요청을 검증한다."""
        req = CounselRequest(question="임대차 보증금 반환 기한은?")
        assert req.question == "임대차 보증금 반환 기한은?"

    def test_empty_question_raises(self) -> None:
        """빈 질문은 거부한다."""
        with pytest.raises(ValidationError):
            CounselRequest(question="")

    def test_missing_question_raises(self) -> None:
        """질문 필드 누락 시 거부한다."""
        with pytest.raises(ValidationError):
            CounselRequest()  # type: ignore[call-arg]


class TestSourceItem:
    """SourceItem 스키마 테스트."""

    def test_law_source(self) -> None:
        """법령 출처를 생성한다."""
        item = SourceItem(type="law", title="민법 제621조", content="임대차 관련 조문")
        assert item.type == "law"
        assert item.url is None

    def test_precedent_source_with_url(self) -> None:
        """URL 포함 판례 출처를 생성한다."""
        item = SourceItem(
            type="precedent",
            title="대법원 2020다12345",
            content="판결 요지",
            url="https://example.com/case/12345",
        )
        assert item.url == "https://example.com/case/12345"


class TestCounselResponse:
    """CounselResponse 스키마 테스트."""

    def test_default_disclaimer(self) -> None:
        """기본 면책 조항을 확인한다."""
        resp = CounselResponse(answer="답변 내용입니다.", sources=[])
        assert "법률 자문이 아닌" in resp.disclaimer

    def test_with_sources(self) -> None:
        """출처 포함 응답을 생성한다."""
        source = SourceItem(type="law", title="민법", content="내용")
        resp = CounselResponse(answer="답변", sources=[source])
        assert len(resp.sources) == 1


class TestHistoryItem:
    """HistoryItem 스키마 테스트."""

    def test_valid_history(self) -> None:
        """정상 이력 항목을 생성한다."""
        item = HistoryItem(
            id="abc-123",
            question="질문",
            answer="답변",
            created_at="2026-04-04T10:00:00Z",
        )
        assert item.id == "abc-123"


# ──────────────────────────────────────────────
# 프롬프트 테스트
# ──────────────────────────────────────────────


class TestPrompts:
    """프롬프트 템플릿 테스트."""

    def test_system_prompt_contains_disclaimer(self) -> None:
        """시스템 프롬프트에 면책 조항이 포함되어 있다."""
        assert "법률 자문이 아닌" in COUNSEL_SYSTEM_PROMPT

    def test_build_prompt_with_both_contexts(self) -> None:
        """법령 + 판례 컨텍스트가 모두 포함된 프롬프트를 생성한다."""
        prompt = build_counsel_prompt(
            question="보증금 반환 기한은?",
            law_context="민법 제621조: 임대차...",
            precedent_context="대법원 2020다12345: 판결 요지...",
        )
        assert "관련 법령" in prompt
        assert "관련 판례" in prompt
        assert "보증금 반환 기한은?" in prompt

    def test_build_prompt_without_law_context(self) -> None:
        """법령 컨텍스트 없이 프롬프트를 생성한다."""
        prompt = build_counsel_prompt(
            question="질문",
            law_context="",
            precedent_context="판례 내용",
        )
        assert "관련 법령" not in prompt
        assert "관련 판례" in prompt

    def test_build_prompt_without_any_context(self) -> None:
        """컨텍스트 없이도 프롬프트가 생성된다."""
        prompt = build_counsel_prompt(
            question="질문만 있는 경우",
            law_context="",
            precedent_context="",
        )
        assert "질문만 있는 경우" in prompt


# ──────────────────────────────────────────────
# 서비스 테스트
# ──────────────────────────────────────────────


def _mock_search_result(
    result_id: str,
    score: float,
    payload: dict[str, Any],
) -> MagicMock:
    """Qdrant SearchResult 목을 생성한다."""
    mock = MagicMock()
    mock.id = result_id
    mock.score = score
    mock.payload = payload
    return mock


async def _collect_events(iterator: AsyncIterator[str]) -> list[dict[str, Any]]:
    """SSE 이벤트 스트림을 수집하여 파싱한다."""
    events: list[dict[str, Any]] = []
    async for raw in iterator:
        # "data: {...}\n\n" 형태에서 JSON 파싱
        line = raw.strip()
        if line.startswith("data: "):
            data = json.loads(line[6:])
            events.append(data)
    return events


class TestSSEEvent:
    """SSE 이벤트 형식 테스트."""

    def test_sse_format(self) -> None:
        """SSE 이벤트가 올바른 형식인지 확인한다."""
        result = _sse_event({"type": "searching", "message": "검색 중..."})
        assert result.startswith("data: ")
        assert result.endswith("\n\n")
        parsed = json.loads(result[6:].strip())
        assert parsed["type"] == "searching"

    def test_sse_korean_encoding(self) -> None:
        """한국어가 유니코드 이스케이프 없이 인코딩된다."""
        result = _sse_event({"message": "한국어 테스트"})
        assert "한국어 테스트" in result


class TestCounselService:
    """CounselService 통합 테스트 (모든 의존성 목킹)."""

    def _create_service(self) -> tuple[CounselService, dict[str, AsyncMock]]:
        """목킹된 의존성으로 서비스를 생성한다."""
        mcp = AsyncMock()
        llm = AsyncMock()
        qdrant = AsyncMock()
        embedding = AsyncMock()

        # 임베딩: 더미 벡터 반환
        embedding.embed.return_value = [0.1] * 4096

        # Qdrant: 법령 1건, 판례 1건
        qdrant.search.side_effect = [
            # 법령 컬렉션 검색 결과
            [_mock_search_result("law-1", 0.95, {"title": "민법 제621조", "content": "임대차 조문"})],
            # 판례 컬렉션 검색 결과
            [_mock_search_result("prec-1", 0.90, {"title": "대법원 2020다12345", "content": "판결 요지"})],
        ]

        # MCP: 법령/판례 검색 결과
        mcp.search_law.return_value = [
            {"text": "주택임대차보호법", "content": "보증금 보호 관련"},
        ]
        mcp.search_precedents.return_value = [
            {"text": "대법원 2019다56789", "content": "보증금 반환 판결"},
        ]

        # LLM 스트리밍: 비동기 이터레이터 시뮬레이션
        async def mock_stream(**kwargs: Any) -> AsyncIterator[str]:
            for chunk in ["보증금은 ", "임대차 계약 종료 시 ", "반환해야 합니다."]:
                yield chunk

        llm.stream = mock_stream

        service = CounselService(mcp=mcp, llm=llm, qdrant=qdrant, embedding=embedding)
        mocks = {"mcp": mcp, "llm": llm, "qdrant": qdrant, "embedding": embedding}
        return service, mocks

    @pytest.mark.asyncio
    async def test_consult_full_flow(self) -> None:
        """전체 상담 플로우가 올바른 SSE 이벤트를 생성한다."""
        service, mocks = self._create_service()
        events = await _collect_events(service.consult("임대차 보증금 반환은?"))

        # 이벤트 타입 검증
        event_types = [e["type"] for e in events]
        assert event_types[0] == "searching"
        assert "sources" in event_types
        assert "answer_chunk" in event_types
        assert event_types[-1] == "done"

        # 완료 이벤트에 면책 조항 포함
        done_event = events[-1]
        assert "법률 자문이 아닌" in done_event["disclaimer"]

    @pytest.mark.asyncio
    async def test_consult_calls_embedding(self) -> None:
        """임베딩 클라이언트가 호출된다."""
        service, mocks = self._create_service()
        _ = await _collect_events(service.consult("질문"))
        mocks["embedding"].embed.assert_called_once_with("질문", query=True)

    @pytest.mark.asyncio
    async def test_consult_qdrant_failure_graceful(self) -> None:
        """Qdrant 검색 실패 시에도 정상 동작한다."""
        service, mocks = self._create_service()

        # Qdrant 검색 시 예외 발생하도록 설정
        mocks["qdrant"].search.side_effect = Exception("connection refused")

        # LLM 스트리밍 재설정 (이전 호출에서 소비됨)
        async def mock_stream(**kwargs: Any) -> AsyncIterator[str]:
            yield "답변 내용"

        mocks["llm"].stream = mock_stream

        events = await _collect_events(service.consult("질문"))
        event_types = [e["type"] for e in events]

        # Qdrant 실패해도 플로우가 진행됨
        assert "searching" in event_types
        assert "done" in event_types

    @pytest.mark.asyncio
    async def test_consult_mcp_failure_graceful(self) -> None:
        """MCP 검색 실패 시에도 정상 동작한다."""
        service, mocks = self._create_service()

        # MCP 검색 시 예외 발생
        mocks["mcp"].search_law.side_effect = Exception("API key error")
        mocks["mcp"].search_precedents.side_effect = Exception("API key error")

        # LLM 스트리밍 재설정
        async def mock_stream(**kwargs: Any) -> AsyncIterator[str]:
            yield "답변"

        mocks["llm"].stream = mock_stream

        events = await _collect_events(service.consult("질문"))
        event_types = [e["type"] for e in events]

        assert "done" in event_types

    @pytest.mark.asyncio
    async def test_sources_event_contains_law_and_precedent(self) -> None:
        """sources 이벤트에 법령과 판례 출처가 포함된다."""
        service, _ = self._create_service()
        events = await _collect_events(service.consult("보증금 반환"))

        sources_event = next(e for e in events if e["type"] == "sources")
        assert len(sources_event["laws"]) > 0
        assert len(sources_event["precedents"]) > 0

        # 법령 출처 타입 검증
        for law in sources_event["laws"]:
            assert law["type"] == "law"
        for prec in sources_event["precedents"]:
            assert prec["type"] == "precedent"
