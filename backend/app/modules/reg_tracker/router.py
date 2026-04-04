"""법령 추적 모듈 API 라우터."""

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings
from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.dependencies import get_settings

from .schemas import (
    LawChange,
    SuggestResponse,
    WatchedLaw,
    WatchRequest,
    WatchResponse,
)
from .service import RegTrackerService

router = APIRouter(prefix="/api/tracker", tags=["reg-tracker"])

# 모듈 수준 서비스 인스턴스 (싱글톤)
_service: RegTrackerService | None = None


def _get_service(settings: Settings = Depends(get_settings)) -> RegTrackerService:
    """RegTrackerService 싱글톤을 반환한다."""
    global _service  # noqa: PLW0603
    if _service is None:
        mcp = MCPClient(settings)
        llm = LLMClient(settings)
        _service = RegTrackerService(mcp=mcp, llm=llm)
    return _service


@router.post("/watch", response_model=WatchResponse)
async def watch_law(
    request: WatchRequest,
    service: RegTrackerService = Depends(_get_service),
) -> WatchResponse:
    """법령 감시 등록.

    Args:
        request: 감시 등록 요청
        service: 법령 추적 서비스

    Returns:
        등록 결과
    """
    try:
        return await service.watch(request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("/list", response_model=list[WatchedLaw])
async def list_watched(
    service: RegTrackerService = Depends(_get_service),
) -> list[WatchedLaw]:
    """감시 중인 법령 목록 조회.

    Args:
        service: 법령 추적 서비스

    Returns:
        감시 중인 법령 목록
    """
    return await service.list_watched()


@router.delete("/{watch_id}")
async def unwatch_law(
    watch_id: str,
    service: RegTrackerService = Depends(_get_service),
) -> dict[str, str]:
    """법령 감시 해제.

    Args:
        watch_id: 감시 항목 ID
        service: 법령 추적 서비스

    Returns:
        삭제 결과
    """
    removed = await service.unwatch(watch_id)
    if not removed:
        raise HTTPException(status_code=404, detail="감시 항목을 찾을 수 없습니다.")
    return {"status": "removed"}


@router.get("/{watch_id}/history", response_model=list[LawChange])
async def get_history(
    watch_id: str,
    service: RegTrackerService = Depends(_get_service),
) -> list[LawChange]:
    """법령 개정 이력 조회.

    Args:
        watch_id: 감시 항목 ID
        service: 법령 추적 서비스

    Returns:
        개정 이력 목록
    """
    try:
        return await service.get_history(watch_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("/suggest", response_model=SuggestResponse)
async def suggest_law_names(
    q: str,
    service: RegTrackerService = Depends(_get_service),
) -> SuggestResponse:
    """법령명 자동완성.

    Args:
        q: 검색 쿼리
        service: 법령 추적 서비스

    Returns:
        추천 법령명 목록
    """
    suggestions = await service.suggest(q)
    return SuggestResponse(suggestions=suggestions)
