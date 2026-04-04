"""문서 작성 모듈 테스트."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from app.modules.doc_generator.schemas import (
    DocDownloadResponse,
    DocGenerateRequest,
    DocGenerateResponse,
    DocType,
)
from app.modules.doc_generator.service import DocGeneratorService
from app.modules.doc_generator.templates import (
    DOC_TYPES,
    get_doc_prompt,
    get_doc_template,
)

# ──────────────────────────────────────────────
# 스키마 테스트
# ──────────────────────────────────────────────


class TestDocType:
    """DocType 스키마 테스트."""

    def test_valid_doc_type(self) -> None:
        """정상 문서 유형을 생성한다."""
        dt = DocType(id="content_cert", name="내용증명", description="설명")
        assert dt.id == "content_cert"
        assert dt.name == "내용증명"

    def test_missing_field_raises(self) -> None:
        """필수 필드 누락 시 거부한다."""
        with pytest.raises(ValidationError):
            DocType(id="test")  # type: ignore[call-arg]


class TestDocGenerateRequest:
    """DocGenerateRequest 스키마 테스트."""

    def test_valid_request(self) -> None:
        """정상 요청을 검증한다."""
        req = DocGenerateRequest(doc_type="content_cert", situation="임대인이 보증금을 반환하지 않음")
        assert req.doc_type == "content_cert"
        assert "보증금" in req.situation

    def test_empty_situation_raises(self) -> None:
        """빈 상황 설명은 거부한다."""
        with pytest.raises(ValidationError):
            DocGenerateRequest(doc_type="content_cert", situation="")

    def test_missing_fields_raises(self) -> None:
        """필수 필드 누락 시 거부한다."""
        with pytest.raises(ValidationError):
            DocGenerateRequest()  # type: ignore[call-arg]


class TestDocGenerateResponse:
    """DocGenerateResponse 스키마 테스트."""

    def test_valid_response(self) -> None:
        """정상 응답을 생성한다."""
        resp = DocGenerateResponse(
            doc_id="abc-123",
            preview_markdown="# 내용증명\n본문...",
            created_at="2026-04-04T10:00:00+09:00",
        )
        assert resp.doc_id == "abc-123"
        assert resp.preview_markdown.startswith("# 내용증명")


class TestDocDownloadResponse:
    """DocDownloadResponse 스키마 테스트."""

    def test_valid_download(self) -> None:
        """정상 다운로드 응답을 생성한다."""
        resp = DocDownloadResponse(file_url="/api/docs/raw/abc.md", format="md")
        assert resp.format == "md"


# ──────────────────────────────────────────────
# 템플릿 테스트
# ──────────────────────────────────────────────


class TestDocTypes:
    """문서 유형 목록 테스트."""

    def test_all_types_defined(self) -> None:
        """6개 문서 유형이 정의되어 있다."""
        assert len(DOC_TYPES) == 6

    def test_all_type_ids(self) -> None:
        """모든 유형 ID가 올바르다."""
        ids = {t.id for t in DOC_TYPES}
        expected = {"content_cert", "complaint", "objection", "petition", "appeal", "contract_review"}
        assert ids == expected

    def test_each_type_has_prompt_template(self) -> None:
        """모든 유형에 프롬프트 템플릿이 있다."""
        for t in DOC_TYPES:
            assert "{situation}" in t.prompt_template
            assert "{law_context}" in t.prompt_template

    def test_each_type_has_structure_guide(self) -> None:
        """모든 유형에 구조 가이드가 있다."""
        for t in DOC_TYPES:
            assert len(t.structure_guide) > 0


class TestGetDocTemplate:
    """get_doc_template 함수 테스트."""

    def test_existing_type(self) -> None:
        """존재하는 유형을 조회한다."""
        template = get_doc_template("content_cert")
        assert template is not None
        assert template.name == "내용증명"

    def test_nonexistent_type(self) -> None:
        """존재하지 않는 유형은 None을 반환한다."""
        assert get_doc_template("unknown_type") is None


class TestGetDocPrompt:
    """get_doc_prompt 함수 테스트."""

    def test_prompt_contains_situation(self) -> None:
        """프롬프트에 상황이 포함된다."""
        prompt = get_doc_prompt("content_cert", "보증금 미반환 상황", "민법 제621조")
        assert "보증금 미반환 상황" in prompt

    def test_prompt_contains_law_context(self) -> None:
        """프롬프트에 법령 컨텍스트가 포함된다."""
        prompt = get_doc_prompt("complaint", "사기 피해", "형법 제347조")
        assert "형법 제347조" in prompt

    def test_prompt_without_law_context(self) -> None:
        """법령 컨텍스트 없이도 프롬프트가 생성된다."""
        prompt = get_doc_prompt("objection", "과태료 이의", "")
        assert "관련 법령 정보 없음" in prompt

    def test_invalid_type_raises(self) -> None:
        """지원하지 않는 유형은 ValueError를 발생시킨다."""
        with pytest.raises(ValueError, match="지원하지 않는 문서 유형"):
            get_doc_prompt("invalid", "상황", "법령")


# ──────────────────────────────────────────────
# 서비스 테스트
# ──────────────────────────────────────────────


async def _collect_sse_events(iterator: AsyncIterator[dict]) -> list[dict[str, Any]]:
    """SSE 이벤트 스트림을 수집한다."""
    events: list[dict[str, Any]] = []
    async for event in iterator:
        events.append(event)
    return events


class TestDocGeneratorServiceGetTypes:
    """get_types 메서드 테스트."""

    def test_returns_all_types(self) -> None:
        """모든 문서 유형을 반환한다."""
        types = DocGeneratorService.get_types()
        assert len(types) == 6
        assert all(isinstance(t, DocType) for t in types)

    def test_type_fields(self) -> None:
        """반환된 유형에 id, name, description이 있다."""
        types = DocGeneratorService.get_types()
        for t in types:
            assert t.id
            assert t.name
            assert t.description


class TestDocGeneratorServiceGenerate:
    """generate 메서드 통합 테스트 (모든 의존성 목킹)."""

    def _create_service(self) -> tuple[DocGeneratorService, dict[str, AsyncMock]]:
        """목킹된 의존성으로 서비스를 생성한다."""
        mcp = AsyncMock()
        llm = AsyncMock()

        # MCP: 관련 법령 반환
        mcp.chain_action_basis.return_value = {
            "content": [
                {"text": "민법 제621조: 임대차 관련 규정"},
                {"text": "주택임대차보호법 제3조: 대항력"},
            ],
        }

        # LLM 스트리밍: 비동기 이터레이터 시뮬레이션
        async def mock_stream(
            prompt: str = "",
            context: list[dict[str, str]] | None = None,
            system: str = "",
            max_tokens: int = 4096,
        ) -> AsyncIterator[str]:
            for chunk in ["# 내용증명\n", "\n## 발신인\n", "[___]"]:
                yield chunk

        llm.stream = mock_stream

        service = DocGeneratorService(mcp=mcp, llm=llm, kordoc_url="http://localhost:4000")
        mocks = {"mcp": mcp, "llm": llm}
        return service, mocks

    @pytest.mark.asyncio
    async def test_generate_full_flow(self) -> None:
        """전체 문서 생성 플로우가 올바른 이벤트를 생성한다."""
        service, _ = self._create_service()
        events = await _collect_sse_events(service.generate("content_cert", "보증금 미반환"))

        event_types = [e["event"] for e in events]
        assert event_types[0] == "researching"
        assert "draft_chunk" in event_types
        assert event_types[-1] == "done"

    @pytest.mark.asyncio
    async def test_generate_done_event_has_doc_id(self) -> None:
        """완료 이벤트에 문서 ID가 포함된다."""
        service, _ = self._create_service()
        events = await _collect_sse_events(service.generate("content_cert", "상황 설명"))

        done_event = next(e for e in events if e["event"] == "done")
        assert "doc_id" in done_event["data"]
        assert "preview_markdown" in done_event["data"]
        assert "created_at" in done_event["data"]

    @pytest.mark.asyncio
    async def test_generate_stores_document(self) -> None:
        """생성된 문서가 인메모리 저장소에 저장된다."""
        service, _ = self._create_service()
        events = await _collect_sse_events(service.generate("complaint", "사기 피해"))

        done_event = next(e for e in events if e["event"] == "done")
        doc_id = done_event["data"]["doc_id"]

        markdown = service.get_markdown(doc_id)
        assert markdown is not None
        assert "내용증명" in markdown or len(markdown) > 0

    @pytest.mark.asyncio
    async def test_generate_invalid_type_raises(self) -> None:
        """지원하지 않는 유형은 ValueError를 발생시킨다."""
        service, _ = self._create_service()
        with pytest.raises(ValueError, match="지원하지 않는 문서 유형"):
            await _collect_sse_events(service.generate("invalid_type", "상황"))

    @pytest.mark.asyncio
    async def test_generate_mcp_failure_graceful(self) -> None:
        """MCP 검색 실패 시에도 정상 동작한다."""
        service, mocks = self._create_service()
        mocks["mcp"].chain_action_basis.side_effect = Exception("MCP connection error")

        # LLM 스트리밍 재설정
        async def mock_stream(
            prompt: str = "",
            context: list[dict[str, str]] | None = None,
            system: str = "",
            max_tokens: int = 4096,
        ) -> AsyncIterator[str]:
            yield "문서 내용"

        mocks["llm"].stream = mock_stream

        events = await _collect_sse_events(service.generate("content_cert", "상황"))
        event_types = [e["event"] for e in events]

        assert "researching" in event_types
        assert "done" in event_types

    @pytest.mark.asyncio
    async def test_generate_calls_mcp(self) -> None:
        """MCP chain_action_basis가 호출된다."""
        service, mocks = self._create_service()
        await _collect_sse_events(service.generate("content_cert", "보증금 문제"))
        mocks["mcp"].chain_action_basis.assert_called_once_with("보증금 문제")

    @pytest.mark.asyncio
    async def test_generate_draft_chunks_contain_text(self) -> None:
        """draft_chunk 이벤트에 텍스트 청크가 포함된다."""
        service, _ = self._create_service()
        events = await _collect_sse_events(service.generate("content_cert", "상황"))

        chunks = [e["data"]["chunk"] for e in events if e["event"] == "draft_chunk"]
        assert len(chunks) > 0
        full_text = "".join(chunks)
        assert len(full_text) > 0


class TestDocGeneratorServiceDownload:
    """get_download_url 메서드 테스트."""

    def _create_service_with_doc(self) -> tuple[DocGeneratorService, str]:
        """문서가 저장된 서비스를 생성한다."""
        mcp = AsyncMock()
        llm = AsyncMock()
        service = DocGeneratorService(mcp=mcp, llm=llm)

        # 수동으로 문서 저장
        from datetime import datetime, timedelta, timezone

        KST = timezone(timedelta(hours=9))
        now = datetime.now(KST)
        doc_id = "test-doc-123"
        service._store[doc_id] = {
            "markdown": "# 테스트 문서\n내용",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=24)).isoformat(),
        }
        return service, doc_id

    @pytest.mark.asyncio
    async def test_download_md(self) -> None:
        """마크다운 형식 다운로드 URL을 반환한다."""
        service, doc_id = self._create_service_with_doc()
        url = await service.get_download_url(doc_id, "md")
        assert url.endswith(".md")

    @pytest.mark.asyncio
    async def test_download_not_found(self) -> None:
        """존재하지 않는 문서는 KeyError를 발생시킨다."""
        service, _ = self._create_service_with_doc()
        with pytest.raises(KeyError, match="문서를 찾을 수 없습니다"):
            await service.get_download_url("nonexistent-id", "md")

    @pytest.mark.asyncio
    async def test_download_invalid_format(self) -> None:
        """지원하지 않는 형식은 ValueError를 발생시킨다."""
        service, doc_id = self._create_service_with_doc()
        with pytest.raises(ValueError, match="지원하지 않는 형식"):
            await service.get_download_url(doc_id, "docx")

    @pytest.mark.asyncio
    async def test_download_expired_doc(self) -> None:
        """만료된 문서는 KeyError를 발생시킨다."""
        service, doc_id = self._create_service_with_doc()

        # 만료 시간을 과거로 변경
        from datetime import datetime, timedelta, timezone

        KST = timezone(timedelta(hours=9))
        service._store[doc_id]["expires_at"] = (
            datetime.now(KST) - timedelta(hours=1)
        ).isoformat()

        with pytest.raises(KeyError, match="만료되었습니다"):
            await service.get_download_url(doc_id, "md")

    def test_get_markdown(self) -> None:
        """저장된 마크다운을 반환한다."""
        service, doc_id = self._create_service_with_doc()
        md = service.get_markdown(doc_id)
        assert md is not None
        assert "테스트 문서" in md

    def test_get_markdown_not_found(self) -> None:
        """존재하지 않는 문서는 None을 반환한다."""
        service, _ = self._create_service_with_doc()
        assert service.get_markdown("nonexistent") is None


# ──────────────────────────────────────────────
# 라우터 테스트
# ──────────────────────────────────────────────


class TestDocRouter:
    """문서 작성 라우터 테스트."""

    def test_get_types_endpoint(self, client: Any) -> None:
        """GET /api/docs/types 엔드포인트를 테스트한다."""
        # 라우터가 등록되어 있어야 동작
        # main.py에 라우터 등록이 안 되어 있을 수 있으므로 직접 테스트
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        test_app = FastAPI()

        from app.modules.doc_generator.router import router
        test_app.include_router(router)

        test_client = TestClient(test_app)
        response = test_client.get("/api/docs/types")
        assert response.status_code == 200

        data = response.json()
        assert len(data) == 6
        assert all("id" in item and "name" in item for item in data)

    def test_download_not_found(self, client: Any) -> None:
        """존재하지 않는 문서 다운로드 시 404를 반환한다."""
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        test_app = FastAPI()

        from app.modules.doc_generator.router import router
        test_app.include_router(router)

        test_client = TestClient(test_app)
        response = test_client.get("/api/docs/download/nonexistent?format=md")
        assert response.status_code == 404
