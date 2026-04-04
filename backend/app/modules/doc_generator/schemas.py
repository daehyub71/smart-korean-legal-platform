"""문서 작성 모듈 Pydantic 스키마."""

from pydantic import BaseModel, Field


class DocType(BaseModel):
    """문서 유형 정보."""

    id: str = Field(..., description="문서 유형 ID")
    name: str = Field(..., description="문서 유형명")
    description: str = Field(..., description="문서 유형 설명")


class DocGenerateRequest(BaseModel):
    """문서 생성 요청."""

    doc_type: str = Field(..., description="문서 유형 ID")
    situation: str = Field(..., min_length=1, description="사용자 상황 설명")


class DocGenerateResponse(BaseModel):
    """문서 생성 응답."""

    doc_id: str = Field(..., description="생성된 문서 ID")
    preview_markdown: str = Field(..., description="마크다운 미리보기")
    created_at: str = Field(..., description="생성 일시 (ISO 8601)")


class DocDownloadResponse(BaseModel):
    """문서 다운로드 응답."""

    file_url: str = Field(..., description="다운로드 URL")
    format: str = Field(..., description="파일 형식 (hwp/pdf/md)")
