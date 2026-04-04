"""판례 분석 모듈 API 라우터."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import Settings
from app.core.embedding_client import EmbeddingClient
from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.core.qdrant_service import QdrantService
from app.modules.case_analyzer.schemas import (
    CaseDetail,
    CaseSearchResponse,
    CaseTrendResponse,
    SimilarCase,
)
from app.modules.case_analyzer.service import CaseAnalyzerService

router = APIRouter(prefix="/api/cases", tags=["판례 분석"])

# 싱글턴 서비스 인스턴스
_service: CaseAnalyzerService | None = None


def get_service() -> CaseAnalyzerService:
    """CaseAnalyzerService 의존성을 반환한다.

    Returns:
        CaseAnalyzerService 인스턴스
    """
    global _service  # noqa: PLW0603
    if _service is None:
        settings = Settings()
        _service = CaseAnalyzerService(
            mcp=MCPClient(settings),
            llm=LLMClient(settings),
            qdrant=QdrantService(settings),
            embedding=EmbeddingClient(settings),
        )
    return _service


@router.get("/search", response_model=CaseSearchResponse)
async def search_cases(
    q: str = Query(..., description="검색 키워드"),
    type: str = Query(default="all", description="판례 유형"),
    page: int = Query(default=1, ge=1, description="페이지 번호"),
    service: CaseAnalyzerService = Depends(get_service),
) -> CaseSearchResponse:
    """판례를 검색한다.

    Args:
        q: 검색 키워드
        type: 판례 유형 필터
        page: 페이지 번호
        service: 판례 분석 서비스

    Returns:
        검색 결과
    """
    try:
        return await service.search_cases(query=q, case_type=type, page=page)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"판례 검색 실패: {e}") from e


@router.get("/trends", response_model=CaseTrendResponse)
async def get_trends(
    keyword: str = Query(..., description="트렌드 분석 키워드"),
    service: CaseAnalyzerService = Depends(get_service),
) -> CaseTrendResponse:
    """판례 트렌드를 분석한다.

    Args:
        keyword: 분석할 키워드
        service: 판례 분석 서비스

    Returns:
        트렌드 분석 결과
    """
    try:
        return await service.get_trends(keyword=keyword)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"트렌드 분석 실패: {e}") from e


@router.get("/{case_id}", response_model=CaseDetail)
async def get_case_detail(
    case_id: str,
    service: CaseAnalyzerService = Depends(get_service),
) -> CaseDetail:
    """판례 상세 정보를 조회한다.

    Args:
        case_id: 판례 ID
        service: 판례 분석 서비스

    Returns:
        판례 상세 정보
    """
    try:
        return await service.get_case_detail(case_id=case_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"판례 조회 실패: {e}") from e


@router.get("/{case_id}/similar", response_model=list[SimilarCase])
async def get_similar_cases(
    case_id: str,
    service: CaseAnalyzerService = Depends(get_service),
) -> list[SimilarCase]:
    """유사 판례를 검색한다.

    Args:
        case_id: 기준 판례 ID
        service: 판례 분석 서비스

    Returns:
        유사 판례 목록
    """
    try:
        return await service.get_similar_cases(case_id=case_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"유사 판례 검색 실패: {e}") from e
