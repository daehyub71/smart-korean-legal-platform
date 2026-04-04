"""법률 상담 API 라우터."""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.config import Settings
from app.core.embedding_client import EmbeddingClient
from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.core.qdrant_service import QdrantService
from app.dependencies import get_settings
from app.modules.counsel.schemas import CounselRequest
from app.modules.counsel.service import CounselService

router = APIRouter(prefix="/api/counsel", tags=["counsel"])


def _build_service(settings: Settings) -> CounselService:
    """의존성으로부터 CounselService를 생성한다."""
    return CounselService(
        mcp=MCPClient(settings),
        llm=LLMClient(settings),
        qdrant=QdrantService(settings),
        embedding=EmbeddingClient(settings),
    )


@router.post("")
async def counsel(
    request: CounselRequest,
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    """법률 상담 SSE 스트리밍 엔드포인트.

    사용자 질문을 받아 관련 법령/판례를 검색하고,
    AI 답변을 SSE 스트림으로 반환한다.
    """
    service = _build_service(settings)

    async def event_generator():  # type: ignore[no-untyped-def]
        """SSE 이벤트를 생성한다."""
        async for event in service.consult(request.question):
            yield event

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
