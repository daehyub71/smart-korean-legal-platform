"""개발자 법률 체크 모듈 Pydantic 스키마."""

from pydantic import BaseModel, Field


class DevCheckRequest(BaseModel):
    """개발자 법률 체크 요청."""

    service_description: str = Field(
        ..., min_length=1, description="개발 중인 서비스 설명"
    )


class ChecklistItem(BaseModel):
    """법률 체크리스트 항목."""

    law_name: str = Field(..., description="법령명")
    relevance: str = Field(
        ..., pattern="^(high|medium|low)$", description="관련도 (high/medium/low)"
    )
    articles: list[str] = Field(default_factory=list, description="관련 조문 목록")
    summary: str = Field(..., description="적용 요약")
    penalty: str = Field(..., description="위반 시 제재")


class DevCheckResponse(BaseModel):
    """개발자 법률 체크 응답."""

    checklist: list[ChecklistItem] = Field(
        default_factory=list, description="법률 체크리스트"
    )
    summary: str = Field(..., description="전체 요약")
