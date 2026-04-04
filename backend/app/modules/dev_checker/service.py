"""개발자 법률 체크 핵심 비즈니스 로직."""

import json
import logging
from collections.abc import AsyncIterator
from typing import Any

from app.core.embedding_client import EmbeddingClient
from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.core.qdrant_service import QdrantService
from app.modules.dev_checker.law_map import LawInfo, find_matching_laws
from app.modules.dev_checker.schemas import ChecklistItem

logger = logging.getLogger(__name__)

# 키워드 추출용 시스템 프롬프트
KEYWORD_EXTRACT_SYSTEM = (
    "당신은 한국 IT 서비스의 법률 관련 키워드를 추출하는 전문가입니다. "
    "사용자가 설명하는 서비스에서 법적으로 중요한 키워드를 추출하세요."
)

KEYWORD_EXTRACT_PROMPT = """아래 서비스 설명에서 법률적으로 관련 있는 키워드를 추출하세요.

서비스 설명:
{description}

반드시 아래 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{"keywords": ["키워드1", "키워드2", ...]}}

키워드는 한국어로, 개인정보, 결제, 위치정보, 콘텐츠 등 법적 이슈가 있는 항목 중심으로 추출하세요.
"""

# 법률 적용 분석용 시스템 프롬프트
ANALYSIS_SYSTEM = (
    "당신은 한국 IT/인터넷 서비스 관련 법률 전문가입니다. "
    "서비스에 적용되는 법률 조항을 정확하게 분석하고, "
    "개발자가 이해하기 쉬운 용어로 설명하세요."
)

ANALYSIS_PROMPT = """서비스 설명: {description}

적용 법령: {law_name}
관련 조문: {articles}
MCP 검색 결과: {mcp_context}

위 정보를 바탕으로 이 서비스에 대한 법률 적용 분석을 JSON 형식으로 제공하세요.
반드시 아래 형식으로만 응답하세요 (다른 텍스트 없이):
{{
    "relevance": "high 또는 medium 또는 low",
    "articles": ["적용 가능한 구체적 조문 목록"],
    "summary": "이 서비스에 이 법률이 어떻게 적용되는지 개발자 관점에서 2~3문장으로 설명",
    "penalty": "위반 시 구체적 제재 내용"
}}
"""


class DevCheckerService:
    """개발자 법률 체크 서비스.

    서비스 설명을 분석하여 관련 법령과 준수사항을 스트리밍으로 제공한다.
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

    async def analyze(self, description: str) -> AsyncIterator[dict[str, Any]]:
        """서비스 설명을 분석하여 관련 법령 체크리스트를 스트리밍한다.

        Args:
            description: 개발 중인 서비스 설명

        Yields:
            SSE 이벤트 딕셔너리:
            - {"type": "analyzing", "message": "..."}: 진행 상태
            - {"type": "law_found", "law": {...}}: 발견된 법률 항목
            - {"type": "done", "checklist": [...], "summary": "..."}: 완료
        """
        # 1단계: 키워드 추출
        yield {"type": "analyzing", "message": "키워드 추출 중..."}

        keywords = await self._extract_keywords(description)
        yield {"type": "analyzing", "message": f"키워드 {len(keywords)}개 추출 완료"}

        # 2단계: 법령 매칭
        yield {"type": "analyzing", "message": "관련 법령 매칭 중..."}
        matched_laws = find_matching_laws(keywords)

        if not matched_laws:
            yield {
                "type": "done",
                "checklist": [],
                "summary": "분석 결과 특별히 주의해야 할 법령이 발견되지 않았습니다.",
            }
            return

        yield {
            "type": "analyzing",
            "message": f"관련 법령 {len(matched_laws)}개 발견, 상세 분석 중...",
        }

        # 3단계: 각 법령별 MCP 검색 + Claude 분석
        checklist: list[ChecklistItem] = []

        for law_info in matched_laws:
            item = await self._analyze_law(description, law_info)
            checklist.append(item)

            yield {
                "type": "law_found",
                "law": item.model_dump(),
            }

        # 4단계: 전체 요약 생성
        yield {"type": "analyzing", "message": "전체 요약 생성 중..."}
        summary = await self._generate_summary(description, checklist)

        yield {
            "type": "done",
            "checklist": [item.model_dump() for item in checklist],
            "summary": summary,
        }

    async def _extract_keywords(self, description: str) -> list[str]:
        """서비스 설명에서 법률 관련 키워드를 추출한다.

        Args:
            description: 서비스 설명

        Returns:
            추출된 키워드 리스트
        """
        prompt = KEYWORD_EXTRACT_PROMPT.format(description=description)
        response = await self._llm.generate(
            prompt=prompt,
            system=KEYWORD_EXTRACT_SYSTEM,
            max_tokens=1024,
        )

        try:
            data = json.loads(response.strip())
            return list(data.get("keywords", []))
        except (json.JSONDecodeError, AttributeError):
            logger.warning("키워드 추출 JSON 파싱 실패, 기본 추출 사용: %s", response)
            # 폴백: 설명 텍스트를 공백 기준으로 분할
            return description.split()

    async def _analyze_law(
        self, description: str, law_info: LawInfo
    ) -> ChecklistItem:
        """개별 법령의 서비스 적용 여부를 분석한다.

        Args:
            description: 서비스 설명
            law_info: 법령 정보

        Returns:
            체크리스트 항목
        """
        # MCP로 관련 조문 검색
        mcp_context = ""
        try:
            results = await self._mcp.search_law(
                query=law_info.law_name, display=5
            )
            if results:
                mcp_context = json.dumps(results[:3], ensure_ascii=False)
        except Exception:
            logger.warning("MCP 검색 실패: %s", law_info.law_name, exc_info=True)

        # Claude로 적용 분석
        prompt = ANALYSIS_PROMPT.format(
            description=description,
            law_name=law_info.law_name,
            articles=", ".join(law_info.key_articles),
            mcp_context=mcp_context or "검색 결과 없음",
        )

        try:
            response = await self._llm.generate(
                prompt=prompt,
                system=ANALYSIS_SYSTEM,
                max_tokens=2048,
            )
        except Exception:
            logger.warning("LLM 분석 실패: %s", law_info.law_name)
            return ChecklistItem(
                law_name=law_info.law_name,
                relevance="medium",
                articles=law_info.key_articles[:3],
                summary=f"{law_info.law_name} 관련 검토가 필요합니다.",
                penalty=law_info.penalty_summary,
            )

        try:
            data = json.loads(response.strip())
            return ChecklistItem(
                law_name=law_info.law_name,
                relevance=data.get("relevance", "medium"),
                articles=data.get("articles", law_info.key_articles[:3]),
                summary=data.get("summary", ""),
                penalty=data.get("penalty", law_info.penalty_summary),
            )
        except (json.JSONDecodeError, AttributeError):
            logger.warning("법률 분석 JSON 파싱 실패: %s", law_info.law_name)
            # 폴백: law_map 데이터 사용
            return ChecklistItem(
                law_name=law_info.law_name,
                relevance="medium",
                articles=law_info.key_articles[:3],
                summary=f"{law_info.law_name} 관련 조항을 검토해야 합니다.",
                penalty=law_info.penalty_summary,
            )

    async def _generate_summary(
        self, description: str, checklist: list[ChecklistItem]
    ) -> str:
        """전체 분석 요약을 생성한다.

        Args:
            description: 서비스 설명
            checklist: 체크리스트 항목 리스트

        Returns:
            전체 요약 텍스트
        """
        laws_text = "\n".join(
            f"- {item.law_name} ({item.relevance}): {item.summary}"
            for item in checklist
        )

        prompt = (
            f"서비스: {description}\n\n"
            f"적용 법령 분석:\n{laws_text}\n\n"
            "위 분석을 바탕으로 개발자가 반드시 알아야 할 핵심 사항을 "
            "3~5문장으로 요약하세요. 가장 중요한 법적 리스크와 대응 방안을 포함하세요."
        )

        return await self._llm.generate(
            prompt=prompt,
            system=ANALYSIS_SYSTEM,
            max_tokens=1024,
        )
