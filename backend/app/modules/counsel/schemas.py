"""법률 상담 모듈 Pydantic 스키마."""

from pydantic import BaseModel, Field


class CounselRequest(BaseModel):
    """법률 상담 요청."""

    question: str = Field(..., min_length=1, description="사용자 질문")


class SourceItem(BaseModel):
    """출처 항목."""

    type: str = Field(..., description="출처 유형 (law/precedent)")
    title: str = Field(..., description="법령 또는 판례 제목")
    content: str = Field(default="", description="관련 내용 요약")
    url: str | None = Field(default=None, description="원문 링크")


class CounselResponse(BaseModel):
    """법률 상담 응답."""

    answer: str = Field(..., description="AI 생성 답변")
    sources: list[SourceItem] = Field(default_factory=list, description="참고 출처 목록")
    disclaimer: str = Field(
        default="본 답변은 법률 자문이 아닌 참고용 정보입니다.",
        description="면책 조항",
    )


class HistoryItem(BaseModel):
    """상담 이력 항목."""

    id: str = Field(..., description="상담 ID")
    question: str = Field(..., description="사용자 질문")
    answer: str = Field(..., description="AI 답변")
    created_at: str = Field(..., description="생성 일시 (ISO 8601)")
