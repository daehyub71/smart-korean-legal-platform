"""문서 작성 모듈 FastAPI 라우터."""

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.core.config import Settings
from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.modules.doc_generator.schemas import (
    DocDownloadResponse,
    DocGenerateRequest,
    DocType,
)
from app.modules.doc_generator.service import DocGeneratorService

router = APIRouter(prefix="/api/docs", tags=["doc_generator"])

# 서비스 인스턴스 (모듈 로드 시 생성)
_service: DocGeneratorService | None = None


def _get_service() -> DocGeneratorService:
    """서비스 싱글톤을 반환한다."""
    global _service
    if _service is None:
        settings = Settings()
        mcp = MCPClient(settings)
        llm = LLMClient(settings)
        _service = DocGeneratorService(
            mcp=mcp,
            llm=llm,
            kordoc_url=settings.kordoc_service_url,
        )
    return _service


@router.get("/types", response_model=list[DocType])
async def get_doc_types() -> list[DocType]:
    """지원 문서 유형 목록을 반환한다."""
    return DocGeneratorService.get_types()


@router.post("/generate")
async def generate_doc(request: DocGenerateRequest) -> StreamingResponse:
    """문서를 SSE 스트리밍으로 생성한다.

    Args:
        request: 문서 생성 요청

    Returns:
        SSE 스트리밍 응답
    """
    service = _get_service()

    async def event_stream() -> AsyncIterator[str]:  # type: ignore[return]
        """SSE 이벤트 스트림 생성기."""
        try:
            async for event in service.generate(request.doc_type, request.situation):
                event_type = event.get("event", "message")
                data = json.dumps(event.get("data", {}), ensure_ascii=False)
                yield f"event: {event_type}\ndata: {data}\n\n"
        except ValueError as e:
            # 지원하지 않는 문서 유형
            error_data = json.dumps({"error": str(e)}, ensure_ascii=False)
            yield f"event: error\ndata: {error_data}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/download/{doc_id}", response_model=DocDownloadResponse)
async def download_doc(
    doc_id: str,
    format: str = Query("md", pattern="^(hwp|pdf|md)$", description="파일 형식"),
) -> DocDownloadResponse:
    """문서 다운로드 URL을 반환한다.

    Args:
        doc_id: 문서 ID
        format: 파일 형식 (hwp/pdf/md)

    Returns:
        다운로드 응답
    """
    service = _get_service()
    try:
        file_url = await service.get_download_url(doc_id, format)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return DocDownloadResponse(file_url=file_url, format=format)
