"""개발자 법률 체크 API 라우터."""

import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.modules.dev_checker.schemas import DevCheckRequest
from app.modules.dev_checker.service import DevCheckerService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/dev-check", tags=["dev-checker"])


def _get_service() -> DevCheckerService:
    """DevCheckerService 의존성 주입.

    core 계층 싱글턴이 완성되면 실제 인스턴스를 반환하도록 교체한다.
    """
    # TODO: core 계층 DI 컨테이너 연동 후 교체
    raise NotImplementedError("DI container not configured yet")


@router.post("/analyze")
async def analyze_service(
    request: DevCheckRequest,
    service: DevCheckerService = Depends(_get_service),
) -> StreamingResponse:
    """서비스 설명을 분석하여 관련 법령 체크리스트를 SSE 스트리밍한다.

    Args:
        request: 서비스 설명을 담은 요청
        service: DevCheckerService 인스턴스

    Returns:
        SSE 스트리밍 응답
    """

    async def _event_stream() -> AsyncIterator[str]:
        """SSE 이벤트 스트림 생성기."""
        try:
            async for event in service.analyze(request.service_description):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception:
            logger.exception("분석 중 오류 발생")
            error_event = {
                "type": "error",
                "message": "분석 중 오류가 발생했습니다.",
            }
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
