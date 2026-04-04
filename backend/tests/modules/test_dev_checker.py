"""개발자 법률 체크 모듈 테스트."""

import json
from unittest.mock import AsyncMock

import pytest

from app.modules.dev_checker.law_map import DEV_LAWS, LawInfo, find_matching_laws
from app.modules.dev_checker.schemas import (
    ChecklistItem,
    DevCheckRequest,
    DevCheckResponse,
)
from app.modules.dev_checker.service import DevCheckerService

# ─── schemas 테스트 ───


class TestDevCheckRequest:
    """DevCheckRequest 스키마 테스트."""

    def test_valid_request(self) -> None:
        """유효한 요청 생성."""
        req = DevCheckRequest(service_description="회원가입 기능이 있는 쇼핑몰 앱")
        assert req.service_description == "회원가입 기능이 있는 쇼핑몰 앱"

    def test_empty_description_rejected(self) -> None:
        """빈 설명은 거부된다."""
        with pytest.raises(Exception):
            DevCheckRequest(service_description="")


class TestChecklistItem:
    """ChecklistItem 스키마 테스트."""

    def test_valid_item(self) -> None:
        """유효한 체크리스트 항목."""
        item = ChecklistItem(
            law_name="개인정보 보호법",
            relevance="high",
            articles=["제15조", "제29조"],
            summary="회원가입 시 개인정보 수집·이용 동의 필요",
            penalty="5천만원 이하 벌금",
        )
        assert item.law_name == "개인정보 보호법"
        assert item.relevance == "high"
        assert len(item.articles) == 2

    def test_invalid_relevance_rejected(self) -> None:
        """유효하지 않은 관련도 값은 거부된다."""
        with pytest.raises(Exception):
            ChecklistItem(
                law_name="테스트법",
                relevance="very_high",
                articles=[],
                summary="테스트",
                penalty="테스트",
            )


class TestDevCheckResponse:
    """DevCheckResponse 스키마 테스트."""

    def test_valid_response(self) -> None:
        """유효한 응답 생성."""
        response = DevCheckResponse(
            checklist=[
                ChecklistItem(
                    law_name="개인정보 보호법",
                    relevance="high",
                    articles=["제15조"],
                    summary="요약",
                    penalty="벌금",
                )
            ],
            summary="전체 요약",
        )
        assert len(response.checklist) == 1
        assert response.summary == "전체 요약"


# ─── law_map 테스트 ───


class TestDevLaws:
    """DEV_LAWS 법령 매핑 테스트."""

    def test_all_eight_laws_exist(self) -> None:
        """8개 법령이 모두 등록되어 있다."""
        expected = [
            "개인정보보호법",
            "정보통신망법",
            "전자상거래법",
            "저작권법",
            "위치정보법",
            "전자금융거래법",
            "통신비밀보호법",
            "청소년보호법",
        ]
        for law_key in expected:
            assert law_key in DEV_LAWS, f"{law_key}가 DEV_LAWS에 없음"

    def test_law_info_structure(self) -> None:
        """각 법령 정보 구조가 올바르다."""
        for key, info in DEV_LAWS.items():
            assert isinstance(info, LawInfo)
            assert info.law_name, f"{key}: law_name이 비어 있음"
            assert len(info.keywords) > 0, f"{key}: keywords가 비어 있음"
            assert len(info.key_articles) > 0, f"{key}: key_articles가 비어 있음"
            assert info.penalty_summary, f"{key}: penalty_summary가 비어 있음"


class TestFindMatchingLaws:
    """find_matching_laws 함수 테스트."""

    def test_personal_info_keywords(self) -> None:
        """개인정보 관련 키워드로 개인정보보호법이 매칭된다."""
        result = find_matching_laws(["개인정보", "회원가입"])
        law_names = [r.law_name for r in result]
        assert "개인정보 보호법" in law_names

    def test_payment_keywords(self) -> None:
        """결제 관련 키워드로 전자금융거래법이 매칭된다."""
        result = find_matching_laws(["결제", "카드"])
        law_names = [r.law_name for r in result]
        assert "전자금융거래법" in law_names

    def test_location_keywords(self) -> None:
        """위치 관련 키워드로 위치정보법이 매칭된다."""
        result = find_matching_laws(["GPS", "위치"])
        law_names = [r.law_name for r in result]
        assert "위치정보의 보호 및 이용 등에 관한 법률" in law_names

    def test_no_match(self) -> None:
        """매칭되지 않는 키워드는 빈 리스트를 반환한다."""
        result = find_matching_laws(["고양이", "날씨"])
        assert result == []

    def test_case_insensitive(self) -> None:
        """대소문자 구분 없이 매칭된다."""
        result = find_matching_laws(["gps"])
        law_names = [r.law_name for r in result]
        assert "위치정보의 보호 및 이용 등에 관한 법률" in law_names

    def test_multiple_laws_matched(self) -> None:
        """여러 법령이 동시에 매칭될 수 있다."""
        result = find_matching_laws(["개인정보", "결제", "위치"])
        assert len(result) >= 3


# ─── service 테스트 ───


def _make_service(
    mcp: AsyncMock | None = None,
    llm: AsyncMock | None = None,
    qdrant: AsyncMock | None = None,
    embedding: AsyncMock | None = None,
) -> DevCheckerService:
    """테스트용 DevCheckerService를 생성한다."""
    return DevCheckerService(
        mcp=mcp or AsyncMock(),
        llm=llm or AsyncMock(),
        qdrant=qdrant or AsyncMock(),
        embedding=embedding or AsyncMock(),
    )


class TestDevCheckerService:
    """DevCheckerService 테스트."""

    @pytest.mark.asyncio
    async def test_analyze_emits_analyzing_event(self) -> None:
        """분석 시작 시 analyzing 이벤트를 발생시킨다."""
        llm = AsyncMock()
        llm.generate.return_value = '{"keywords": ["개인정보"]}'
        service = _make_service(llm=llm)

        events = []
        async for event in service.analyze("회원가입이 있는 서비스"):
            events.append(event)

        # 첫 이벤트는 analyzing 타입이어야 함
        assert events[0]["type"] == "analyzing"
        assert "키워드" in events[0]["message"]

    @pytest.mark.asyncio
    async def test_analyze_emits_law_found_events(self) -> None:
        """매칭된 법령마다 law_found 이벤트를 발생시킨다."""
        llm = AsyncMock()
        # 키워드 추출 응답
        llm.generate.side_effect = [
            '{"keywords": ["개인정보", "회원가입"]}',
            # 법률 분석 응답
            json.dumps({
                "relevance": "high",
                "articles": ["제15조"],
                "summary": "개인정보 수집 동의 필요",
                "penalty": "5천만원 이하 벌금",
            }),
            # 정보통신망법도 매칭될 수 있으므로 추가 응답
            json.dumps({
                "relevance": "medium",
                "articles": ["제22조"],
                "summary": "온라인서비스 개인정보 보호",
                "penalty": "3천만원 이하 과태료",
            }),
            # 전체 요약
            "개인정보보호법과 정보통신망법을 준수해야 합니다.",
        ]

        mcp = AsyncMock()
        mcp.search_law.return_value = [{"law_name": "개인정보 보호법"}]

        service = _make_service(mcp=mcp, llm=llm)

        events = []
        async for event in service.analyze("회원가입과 로그인 기능이 있는 서비스"):
            events.append(event)

        law_found_events = [e for e in events if e["type"] == "law_found"]
        assert len(law_found_events) >= 1

    @pytest.mark.asyncio
    async def test_analyze_emits_done_event(self) -> None:
        """분석 완료 시 done 이벤트를 발생시킨다."""
        llm = AsyncMock()
        # 첫 호출: 키워드 추출, 이후: 법률 분석 (여러 번 호출될 수 있음)
        analysis_json = json.dumps({
            "relevance": "high",
            "articles": ["제15조"],
            "summary": "동의 필요",
            "penalty": "벌금",
        })
        llm.generate.side_effect = ['{"keywords": ["개인정보"]}'] + [analysis_json] * 10

        mcp = AsyncMock()
        mcp.search_law.return_value = []

        service = _make_service(mcp=mcp, llm=llm)

        events = []
        async for event in service.analyze("개인정보를 수집하는 앱"):
            events.append(event)

        done_events = [e for e in events if e["type"] == "done"]
        assert len(done_events) == 1
        assert "checklist" in done_events[0]
        assert "summary" in done_events[0]

    @pytest.mark.asyncio
    async def test_analyze_no_matching_laws(self) -> None:
        """매칭되는 법령이 없을 때 빈 체크리스트로 완료된다."""
        llm = AsyncMock()
        llm.generate.return_value = '{"keywords": ["고양이", "날씨"]}'
        service = _make_service(llm=llm)

        events = []
        async for event in service.analyze("고양이 날씨 앱"):
            events.append(event)

        done_events = [e for e in events if e["type"] == "done"]
        assert len(done_events) == 1
        assert done_events[0]["checklist"] == []

    @pytest.mark.asyncio
    async def test_analyze_keyword_extraction_fallback(self) -> None:
        """키워드 추출 JSON 파싱 실패 시 폴백으로 동작한다."""
        llm = AsyncMock()
        analysis_json = json.dumps({
            "relevance": "medium",
            "articles": ["제15조"],
            "summary": "분석 결과",
            "penalty": "벌금",
        })
        # 첫 호출: 잘못된 JSON → 폴백, 이후: 분석 응답 (여러 번 호출될 수 있음)
        llm.generate.side_effect = ["이것은 JSON이 아닙니다"] + [analysis_json] * 10

        mcp = AsyncMock()
        mcp.search_law.return_value = []

        service = _make_service(mcp=mcp, llm=llm)

        events = []
        async for event in service.analyze("개인정보 수집 서비스"):
            events.append(event)

        # 폴백으로도 키워드 추출이 되어 분석이 진행되어야 함
        assert any(e["type"] == "done" for e in events)

    @pytest.mark.asyncio
    async def test_analyze_mcp_failure_graceful(self) -> None:
        """MCP 검색 실패 시에도 분석이 계속된다."""
        llm = AsyncMock()
        analysis_json = json.dumps({
            "relevance": "high",
            "articles": ["제21조"],
            "summary": "전자금융 안전성 확보 의무",
            "penalty": "3천만원 이하 벌금",
        })
        llm.generate.side_effect = ['{"keywords": ["결제"]}'] + [analysis_json] * 10

        mcp = AsyncMock()
        mcp.search_law.side_effect = Exception("MCP connection failed")

        service = _make_service(mcp=mcp, llm=llm)

        events = []
        async for event in service.analyze("결제 기능이 있는 서비스"):
            events.append(event)

        # MCP 실패에도 done 이벤트가 발생해야 함
        assert any(e["type"] == "done" for e in events)
