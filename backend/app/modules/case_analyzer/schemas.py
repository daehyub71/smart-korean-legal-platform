"""판례 분석 모듈 Pydantic 스키마."""

from pydantic import BaseModel, Field


class CaseSearchRequest(BaseModel):
    """판례 검색 요청."""

    query: str = Field(..., description="검색 키워드")
    case_type: str = Field(default="all", description="판례 유형 (all, civil, criminal 등)")
    page: int = Field(default=1, ge=1, description="페이지 번호")


class CaseCard(BaseModel):
    """판례 카드 (목록용)."""

    case_id: str
    case_name: str
    court: str
    date: str
    case_type: str
    summary: str | None = None


class CaseDetail(BaseModel):
    """판례 상세 정보."""

    full_text: str
    summary: str
    keywords: list[str]
    related_laws: list[str]


class SimilarCase(BaseModel):
    """유사 판례."""

    case_id: str
    case_name: str
    similarity: float
    summary: str


class TrendData(BaseModel):
    """연도별 판례 수."""

    year: int
    count: int


class CaseSearchResponse(BaseModel):
    """판례 검색 응답."""

    results: list[CaseCard]
    total: int


class CaseTrendResponse(BaseModel):
    """판례 트렌드 응답."""

    yearly_counts: list[TrendData]
    keyword_cloud: list[dict]
