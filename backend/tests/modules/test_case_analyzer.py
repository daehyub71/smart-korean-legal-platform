"""판례 분석 모듈 테스트."""

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.modules.case_analyzer.schemas import (
    CaseCard,
    CaseDetail,
    CaseSearchRequest,
    CaseSearchResponse,
    CaseTrendResponse,
    SimilarCase,
    TrendData,
)
from app.modules.case_analyzer.service import CaseAnalyzerService

# ──────────────────────────────────────────────
# 스키마 테스트
# ──────────────────────────────────────────────


class TestSchemas:
    """Pydantic 스키마 유효성 테스트."""

    def test_case_search_request_defaults(self) -> None:
        """기본값이 올바르게 설정되는지 확인."""
        req = CaseSearchRequest(query="손해배상")
        assert req.query == "손해배상"
        assert req.case_type == "all"
        assert req.page == 1

    def test_case_search_request_custom(self) -> None:
        """사용자 지정 값이 설정되는지 확인."""
        req = CaseSearchRequest(query="임대차", case_type="civil", page=3)
        assert req.case_type == "civil"
        assert req.page == 3

    def test_case_search_request_invalid_page(self) -> None:
        """페이지 번호가 1 미만이면 유효성 검사 실패."""
        with pytest.raises(Exception):
            CaseSearchRequest(query="test", page=0)

    def test_case_card(self) -> None:
        """CaseCard 생성 확인."""
        card = CaseCard(
            case_id="2024다12345",
            case_name="손해배상(기)",
            court="대법원",
            date="2024-01-15",
            case_type="civil",
            summary="원고 승소",
        )
        assert card.case_id == "2024다12345"
        assert card.summary == "원고 승소"

    def test_case_card_optional_summary(self) -> None:
        """CaseCard의 summary가 선택적인지 확인."""
        card = CaseCard(
            case_id="id1",
            case_name="name",
            court="court",
            date="2024-01-01",
            case_type="civil",
        )
        assert card.summary is None

    def test_case_detail(self) -> None:
        """CaseDetail 생성 확인."""
        detail = CaseDetail(
            full_text="판결문 전문...",
            summary="요약 내용",
            keywords=["손해배상", "불법행위"],
            related_laws=["민법 제750조"],
        )
        assert len(detail.keywords) == 2
        assert detail.related_laws[0] == "민법 제750조"

    def test_similar_case(self) -> None:
        """SimilarCase 생성 확인."""
        sc = SimilarCase(
            case_id="id1",
            case_name="유사 판례",
            similarity=0.95,
            summary="유사 요약",
        )
        assert sc.similarity == 0.95

    def test_trend_data(self) -> None:
        """TrendData 생성 확인."""
        td = TrendData(year=2024, count=42)
        assert td.year == 2024

    def test_case_search_response(self) -> None:
        """CaseSearchResponse 생성 확인."""
        resp = CaseSearchResponse(results=[], total=0)
        assert resp.total == 0
        assert resp.results == []

    def test_case_trend_response(self) -> None:
        """CaseTrendResponse 생성 확인."""
        resp = CaseTrendResponse(
            yearly_counts=[TrendData(year=2023, count=10)],
            keyword_cloud=[{"keyword": "손해배상", "count": 5}],
        )
        assert len(resp.yearly_counts) == 1
        assert resp.keyword_cloud[0]["keyword"] == "손해배상"


# ──────────────────────────────────────────────
# 서비스 테스트 (의존성 모킹)
# ──────────────────────────────────────────────


@pytest.fixture
def mock_mcp() -> AsyncMock:
    """MCPClient 목 객체."""
    return AsyncMock()


@pytest.fixture
def mock_llm() -> AsyncMock:
    """LLMClient 목 객체."""
    return AsyncMock()


@pytest.fixture
def mock_qdrant() -> AsyncMock:
    """QdrantService 목 객체."""
    return AsyncMock()


@pytest.fixture
def mock_embedding() -> AsyncMock:
    """EmbeddingClient 목 객체."""
    return AsyncMock()


@pytest.fixture
def service(
    mock_mcp: AsyncMock,
    mock_llm: AsyncMock,
    mock_qdrant: AsyncMock,
    mock_embedding: AsyncMock,
) -> CaseAnalyzerService:
    """CaseAnalyzerService 인스턴스 (모킹된 의존성)."""
    return CaseAnalyzerService(
        mcp=mock_mcp,
        llm=mock_llm,
        qdrant=mock_qdrant,
        embedding=mock_embedding,
    )


class TestCaseAnalyzerService:
    """CaseAnalyzerService 비즈니스 로직 테스트."""

    @pytest.mark.asyncio
    async def test_search_cases(
        self,
        service: CaseAnalyzerService,
        mock_mcp: AsyncMock,
    ) -> None:
        """판례 검색이 MCP 결과를 파싱하여 반환하는지 확인."""
        # MCP 검색 결과 목 설정
        mock_mcp.search_precedents.return_value = [
            {
                "text": json.dumps({
                    "case_id": "2024다12345",
                    "case_name": "손해배상(기)",
                    "court": "대법원",
                    "date": "2024-01-15",
                    "case_type": "civil",
                    "summary": "원고 승소 판결",
                }),
            },
            {
                "text": json.dumps({
                    "case_id": "2023나67890",
                    "case_name": "부당이득반환",
                    "court": "서울고등법원",
                    "date": "2023-06-10",
                    "case_type": "civil",
                    "summary": "항소 기각",
                }),
            },
        ]

        result = await service.search_cases(query="손해배상")

        assert isinstance(result, CaseSearchResponse)
        assert result.total == 2
        assert result.results[0].case_id == "2024다12345"
        assert result.results[1].case_name == "부당이득반환"
        mock_mcp.search_precedents.assert_awaited_once_with("손해배상", display=20)

    @pytest.mark.asyncio
    async def test_search_cases_with_type_filter(
        self,
        service: CaseAnalyzerService,
        mock_mcp: AsyncMock,
    ) -> None:
        """판례 유형 필터가 올바르게 적용되는지 확인."""
        mock_mcp.search_precedents.return_value = [
            {
                "text": json.dumps({
                    "case_id": "id1",
                    "case_name": "민사 사건",
                    "court": "대법원",
                    "date": "2024-01-01",
                    "case_type": "civil",
                }),
            },
            {
                "text": json.dumps({
                    "case_id": "id2",
                    "case_name": "형사 사건",
                    "court": "대법원",
                    "date": "2024-02-01",
                    "case_type": "criminal",
                }),
            },
        ]

        result = await service.search_cases(query="테스트", case_type="civil")

        assert result.total == 1
        assert result.results[0].case_type == "civil"

    @pytest.mark.asyncio
    async def test_get_case_detail(
        self,
        service: CaseAnalyzerService,
        mock_mcp: AsyncMock,
        mock_llm: AsyncMock,
    ) -> None:
        """판례 상세 조회 시 전문, 요약, 키워드, 관련 법률이 반환되는지 확인."""
        # 판례 전문 목
        mock_mcp.get_precedent_text.return_value = {
            "content": [{"text": "판결문 전문 내용입니다. 민법 제750조에 의거하여..."}],
        }

        # LLM 응답 목
        mock_llm.generate.side_effect = [
            "본 사건은 불법행위로 인한 손해배상 청구 사건으로...",  # 요약
            '["손해배상", "불법행위", "과실상계"]',  # 키워드
            '["민법 제750조", "민사소송법 제202조"]',  # 관련 법률
        ]

        result = await service.get_case_detail("2024다12345")

        assert isinstance(result, CaseDetail)
        assert "판결문 전문" in result.full_text
        assert "손해배상" in result.summary
        assert result.keywords == ["손해배상", "불법행위", "과실상계"]
        assert result.related_laws == ["민법 제750조", "민사소송법 제202조"]
        assert mock_llm.generate.await_count == 3

    @pytest.mark.asyncio
    async def test_get_similar_cases(
        self,
        service: CaseAnalyzerService,
        mock_mcp: AsyncMock,
        mock_embedding: AsyncMock,
        mock_qdrant: AsyncMock,
    ) -> None:
        """유사 판례 검색이 Qdrant 결과를 반환하는지 확인."""
        # 판례 전문 목
        mock_mcp.get_precedent_text.return_value = {
            "content": [{"text": "판례 전문 내용"}],
        }

        # 임베딩 목
        mock_embedding.embed.return_value = [0.1] * 4096

        # Qdrant 검색 결과 목
        mock_qdrant.search.return_value = [
            MagicMock(
                id="similar_id_1",
                score=0.92,
                payload={"case_name": "유사 판례 1", "summary": "요약 1"},
            ),
            MagicMock(
                id="similar_id_2",
                score=0.85,
                payload={"case_name": "유사 판례 2", "summary": "요약 2"},
            ),
        ]

        result = await service.get_similar_cases("2024다12345")

        assert len(result) == 2
        assert result[0].case_id == "similar_id_1"
        assert result[0].similarity == 0.92
        mock_embedding.embed.assert_awaited_once()
        mock_qdrant.search.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_similar_cases_excludes_self(
        self,
        service: CaseAnalyzerService,
        mock_mcp: AsyncMock,
        mock_embedding: AsyncMock,
        mock_qdrant: AsyncMock,
    ) -> None:
        """유사 판례 검색에서 자기 자신이 제외되는지 확인."""
        mock_mcp.get_precedent_text.return_value = {
            "content": [{"text": "판례 전문"}],
        }
        mock_embedding.embed.return_value = [0.1] * 4096

        # 자기 자신이 포함된 결과
        mock_qdrant.search.return_value = [
            MagicMock(
                id="target_id",
                score=1.0,
                payload={"case_name": "자기 자신", "summary": ""},
            ),
            MagicMock(
                id="other_id",
                score=0.88,
                payload={"case_name": "다른 판례", "summary": "다른 요약"},
            ),
        ]

        result = await service.get_similar_cases("target_id")

        assert len(result) == 1
        assert result[0].case_id == "other_id"

    @pytest.mark.asyncio
    async def test_get_trends(
        self,
        service: CaseAnalyzerService,
        mock_mcp: AsyncMock,
    ) -> None:
        """트렌드 분석이 연도별 통계와 키워드 클라우드를 반환하는지 확인."""
        mock_mcp.search_precedents.return_value = [
            {
                "text": json.dumps({
                    "case_id": "id1",
                    "case_name": "손해배상 청구",
                    "court": "대법원",
                    "date": "2023-03-10",
                    "case_type": "civil",
                }),
            },
            {
                "text": json.dumps({
                    "case_id": "id2",
                    "case_name": "손해배상 항소",
                    "court": "서울고등법원",
                    "date": "2023-07-20",
                    "case_type": "civil",
                }),
            },
            {
                "text": json.dumps({
                    "case_id": "id3",
                    "case_name": "부당이득반환 청구",
                    "court": "대법원",
                    "date": "2024-01-05",
                    "case_type": "civil",
                }),
            },
        ]

        result = await service.get_trends("손해배상")

        assert isinstance(result, CaseTrendResponse)
        # 2023: 2건, 2024: 1건
        assert len(result.yearly_counts) == 2
        assert result.yearly_counts[0].year == 2023
        assert result.yearly_counts[0].count == 2
        assert result.yearly_counts[1].year == 2024
        assert result.yearly_counts[1].count == 1
        # 키워드 클라우드 존재 확인
        assert len(result.keyword_cloud) > 0


class TestServiceHelpers:
    """서비스 헬퍼 메서드 테스트."""

    def test_parse_precedent_item_json(self) -> None:
        """JSON 형식 텍스트 파싱 확인."""
        text = json.dumps({"case_id": "id1", "case_name": "테스트"})
        result = CaseAnalyzerService._parse_precedent_item(text)
        assert result["case_id"] == "id1"

    def test_parse_precedent_item_plain_text(self) -> None:
        """일반 텍스트 파싱 시 기본값 반환 확인."""
        result = CaseAnalyzerService._parse_precedent_item("일반 텍스트입니다")
        assert result["case_id"] == ""
        assert "일반 텍스트" in result["case_name"]

    def test_extract_text_from_content_list(self) -> None:
        """MCP 응답 content 배열에서 텍스트 추출 확인."""
        raw = {"content": [{"text": "첫째"}, {"text": "둘째"}]}
        result = CaseAnalyzerService._extract_text(raw)
        assert "첫째" in result
        assert "둘째" in result

    def test_extract_text_empty(self) -> None:
        """빈 content 처리 확인."""
        raw = {"content": []}
        result = CaseAnalyzerService._extract_text(raw)
        assert result == ""

    def test_parse_json_list_valid(self) -> None:
        """유효한 JSON 배열 파싱 확인."""
        text = '키워드: ["손해배상", "불법행위"]'
        result = CaseAnalyzerService._parse_json_list(text)
        assert result == ["손해배상", "불법행위"]

    def test_parse_json_list_invalid(self) -> None:
        """유효하지 않은 텍스트에서 빈 리스트 반환 확인."""
        result = CaseAnalyzerService._parse_json_list("키워드가 없습니다")
        assert result == []

    def test_extract_year_iso_format(self) -> None:
        """ISO 날짜 형식에서 연도 추출 확인."""
        assert CaseAnalyzerService._extract_year("2024-01-15") == 2024

    def test_extract_year_compact_format(self) -> None:
        """YYYYMMDD 형식에서 연도 추출 확인."""
        assert CaseAnalyzerService._extract_year("20240115") == 2024

    def test_extract_year_empty(self) -> None:
        """빈 문자열에서 None 반환 확인."""
        assert CaseAnalyzerService._extract_year("") is None

    def test_extract_year_invalid(self) -> None:
        """유효하지 않은 문자열에서 None 반환 확인."""
        assert CaseAnalyzerService._extract_year("abc") is None
