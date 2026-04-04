"""판례 분석 모듈 비즈니스 로직."""

import json
import logging
from typing import Any

from app.core.embedding_client import EmbeddingClient
from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.core.qdrant_service import QdrantService
from app.modules.case_analyzer.schemas import (
    CaseCard,
    CaseDetail,
    CaseSearchResponse,
    CaseTrendResponse,
    SimilarCase,
    TrendData,
)

logger = logging.getLogger(__name__)

# Qdrant 컬렉션 이름
PRECEDENT_COLLECTION = "precedents"

# 판례 요약 시스템 프롬프트
SUMMARIZE_SYSTEM = (
    "당신은 한국 법률 전문가입니다. 판례 전문을 읽고 핵심 쟁점, 판결 요지, "
    "적용 법률을 간결하게 요약하세요. 반드시 한국어로 답변하세요."
)

# 키워드 추출 시스템 프롬프트
KEYWORD_SYSTEM = (
    "당신은 한국 법률 전문가입니다. 판례 전문에서 핵심 법률 키워드를 추출하세요. "
    "JSON 배열 형태로 반환하세요. 예: [\"손해배상\", \"불법행위\", \"과실상계\"]"
)

# 관련 법률 추출 시스템 프롬프트
RELATED_LAWS_SYSTEM = (
    "당신은 한국 법률 전문가입니다. 판례 전문에서 인용된 법률 조항을 추출하세요. "
    "JSON 배열 형태로 반환하세요. 예: [\"민법 제750조\", \"민사소송법 제202조\"]"
)


class CaseAnalyzerService:
    """판례 분석 서비스.

    MCP를 통한 판례 검색, Claude를 이용한 요약/키워드 추출,
    Qdrant를 활용한 유사 판례 검색을 제공한다.
    """

    def __init__(
        self,
        mcp: MCPClient,
        llm: LLMClient,
        qdrant: QdrantService,
        embedding: EmbeddingClient,
    ) -> None:
        self._mcp = mcp
        self._llm = llm
        self._qdrant = qdrant
        self._embedding = embedding

    async def search_cases(
        self,
        query: str,
        case_type: str = "all",
        page: int = 1,
    ) -> CaseSearchResponse:
        """판례를 검색한다.

        Args:
            query: 검색 키워드
            case_type: 판례 유형 필터
            page: 페이지 번호

        Returns:
            판례 검색 결과
        """
        # MCP를 통해 판례 검색
        page_size = 20
        raw_results = await self._mcp.search_precedents(query, display=page_size)

        # 결과 파싱
        cards: list[CaseCard] = []
        for item in raw_results:
            # MCP 결과에서 텍스트 추출
            text = item.get("text", "")
            data = self._parse_precedent_item(text)

            card = CaseCard(
                case_id=data.get("case_id", ""),
                case_name=data.get("case_name", ""),
                court=data.get("court", ""),
                date=data.get("date", ""),
                case_type=data.get("case_type", ""),
                summary=data.get("summary"),
            )

            # 판례 유형 필터 적용
            if case_type != "all" and card.case_type and card.case_type != case_type:
                continue

            cards.append(card)

        return CaseSearchResponse(
            results=cards,
            total=len(cards),
        )

    async def get_case_detail(self, case_id: str) -> CaseDetail:
        """판례 상세 정보를 조회한다.

        판례 전문을 가져온 후 Claude로 요약, 키워드, 관련 법률을 추출한다.

        Args:
            case_id: 판례 ID

        Returns:
            판례 상세 정보
        """
        # 판례 전문 조회
        raw = await self._mcp.get_precedent_text(case_id)
        full_text = self._extract_text(raw)

        # Claude로 요약 생성
        summary = await self._llm.generate(
            prompt=f"다음 판례를 요약하세요:\n\n{full_text[:8000]}",
            system=SUMMARIZE_SYSTEM,
            max_tokens=2048,
        )

        # Claude로 키워드 추출
        keywords_raw = await self._llm.generate(
            prompt=f"다음 판례의 핵심 키워드를 추출하세요:\n\n{full_text[:8000]}",
            system=KEYWORD_SYSTEM,
            max_tokens=512,
        )
        keywords = self._parse_json_list(keywords_raw)

        # Claude로 관련 법률 추출
        laws_raw = await self._llm.generate(
            prompt=f"다음 판례에서 인용된 법률 조항을 추출하세요:\n\n{full_text[:8000]}",
            system=RELATED_LAWS_SYSTEM,
            max_tokens=512,
        )
        related_laws = self._parse_json_list(laws_raw)

        return CaseDetail(
            full_text=full_text,
            summary=summary,
            keywords=keywords,
            related_laws=related_laws,
        )

    async def get_similar_cases(self, case_id: str) -> list[SimilarCase]:
        """유사 판례를 검색한다.

        판례 전문을 임베딩하여 Qdrant에서 유사도 검색을 수행한다.

        Args:
            case_id: 기준 판례 ID

        Returns:
            유사 판례 목록
        """
        # 판례 전문 조회
        raw = await self._mcp.get_precedent_text(case_id)
        full_text = self._extract_text(raw)

        # 임베딩 생성 (검색용 쿼리 모드)
        query_vector = await self._embedding.embed(full_text[:2000], query=True)

        # Qdrant 유사도 검색
        search_results = await self._qdrant.search(
            collection=PRECEDENT_COLLECTION,
            query_vector=query_vector,
            limit=10,
        )

        # 자기 자신 제외 및 결과 변환
        similar_cases: list[SimilarCase] = []
        for result in search_results:
            if result.id == case_id:
                continue

            similar_cases.append(
                SimilarCase(
                    case_id=result.id,
                    case_name=result.payload.get("case_name", ""),
                    similarity=result.score,
                    summary=result.payload.get("summary", ""),
                )
            )

        return similar_cases

    async def get_trends(self, keyword: str) -> CaseTrendResponse:
        """판례 트렌드를 분석한다.

        키워드로 판례를 검색하여 연도별 통계와 키워드 클라우드를 생성한다.

        Args:
            keyword: 분석할 키워드

        Returns:
            트렌드 분석 결과
        """
        # 넓은 범위 검색
        raw_results = await self._mcp.search_precedents(keyword, display=100)

        # 연도별 집계
        year_counts: dict[int, int] = {}
        keyword_freq: dict[str, int] = {}

        for item in raw_results:
            text = item.get("text", "")
            data = self._parse_precedent_item(text)

            # 연도 추출
            date_str = data.get("date", "")
            year = self._extract_year(date_str)
            if year:
                year_counts[year] = year_counts.get(year, 0) + 1

            # 키워드 빈도 집계 (판례명에서 추출)
            case_name = data.get("case_name", "")
            if case_name:
                # 간단한 키워드 추출: 판례명에서 주요 단어 분리
                for word in case_name.split():
                    if len(word) >= 2:
                        keyword_freq[word] = keyword_freq.get(word, 0) + 1

        # 연도별 정렬
        yearly_counts = [
            TrendData(year=y, count=c)
            for y, c in sorted(year_counts.items())
        ]

        # 상위 20개 키워드 클라우드
        sorted_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)
        keyword_cloud = [
            {"keyword": kw, "count": cnt}
            for kw, cnt in sorted_keywords[:20]
        ]

        return CaseTrendResponse(
            yearly_counts=yearly_counts,
            keyword_cloud=keyword_cloud,
        )

    @staticmethod
    def _parse_precedent_item(text: str) -> dict[str, Any]:
        """MCP 판례 검색 결과 텍스트를 파싱한다.

        Args:
            text: MCP 응답 텍스트

        Returns:
            파싱된 필드 딕셔너리
        """
        # MCP 결과가 JSON 문자열인 경우
        try:
            return dict(json.loads(text))
        except (json.JSONDecodeError, TypeError):
            pass

        # 일반 텍스트인 경우 기본값 반환
        return {
            "case_id": "",
            "case_name": text[:100] if text else "",
            "court": "",
            "date": "",
            "case_type": "",
            "summary": text[:200] if text else None,
        }

    @staticmethod
    def _extract_text(raw: dict[str, Any]) -> str:
        """MCP 응답에서 텍스트를 추출한다.

        Args:
            raw: MCP 응답 딕셔너리

        Returns:
            추출된 텍스트
        """
        # content 배열에서 텍스트 추출
        content = raw.get("content", [])
        if isinstance(content, list):
            texts = [item.get("text", "") for item in content if isinstance(item, dict)]
            return "\n".join(texts)
        return str(content)

    @staticmethod
    def _parse_json_list(text: str) -> list[str]:
        """Claude 응답에서 JSON 리스트를 파싱한다.

        Args:
            text: Claude 응답 텍스트

        Returns:
            문자열 리스트
        """
        try:
            # JSON 배열 부분 추출
            start = text.find("[")
            end = text.rfind("]")
            if start != -1 and end != -1:
                result = json.loads(text[start:end + 1])
                if isinstance(result, list):
                    return [str(item) for item in result]
        except json.JSONDecodeError:
            pass

        return []

    @staticmethod
    def _extract_year(date_str: str) -> int | None:
        """날짜 문자열에서 연도를 추출한다.

        Args:
            date_str: 날짜 문자열 (예: "2024-01-15", "20240115")

        Returns:
            연도 (추출 실패 시 None)
        """
        if not date_str:
            return None

        # 숫자만 추출
        digits = "".join(c for c in date_str if c.isdigit())
        if len(digits) >= 4:
            year = int(digits[:4])
            if 1900 <= year <= 2100:
                return year

        return None
