"""문서 작성 핵심 비즈니스 로직."""

import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone

import httpx

from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient
from app.modules.doc_generator.schemas import DocType
from app.modules.doc_generator.templates import (
    DOC_TYPES,
    get_doc_prompt,
    get_doc_template,
)

# 한국 표준시
KST = timezone(timedelta(hours=9))

# 문서 생성 시스템 프롬프트
DOC_SYSTEM_PROMPT = """\
당신은 대한민국 법률 문서 작성 전문 AI입니다.

## 역할
- 사용자의 상황에 맞는 법률 문서를 정확하고 전문적으로 작성합니다.
- 제공된 법령을 근거로 법적 효력이 있는 문서를 생성합니다.

## 작성 규칙
1. 마크다운 형식으로 작성합니다.
2. 관련 법령의 조문 번호를 구체적으로 인용합니다.
3. 법률 용어를 정확하게 사용하되, 필요한 경우 괄호 안에 쉬운 설명을 추가합니다.
4. 빈칸([___]) 형태로 사용자가 채워야 할 부분을 표시합니다.
5. 날짜, 이름, 주소 등 개인정보는 빈칸으로 남깁니다.

## 중요 면책 사항
본 문서는 참고용이며, 실제 법적 절차에서는 반드시 변호사 등 법률 전문가의 검토를 받으시기 바랍니다.\
"""


class DocGeneratorService:
    """문서 작성 서비스.

    법령 검색, 프롬프트 조합, LLM 스트리밍을 통해 법률 문서를 생성한다.
    """

    def __init__(
        self,
        mcp: MCPClient,
        llm: LLMClient,
        kordoc_url: str = "http://localhost:4000",
    ) -> None:
        self._mcp = mcp
        self._llm = llm
        self._kordoc_url = kordoc_url
        # 인메모리 문서 저장소 (doc_id -> {markdown, created_at, expires_at})
        self._store: dict[str, dict] = {}

    @staticmethod
    def get_types() -> list[DocType]:
        """지원 문서 유형 목록을 반환한다.

        Returns:
            문서 유형 리스트
        """
        return [
            DocType(id=t.id, name=t.name, description=t.description)
            for t in DOC_TYPES
        ]

    async def generate(self, doc_type: str, situation: str) -> AsyncIterator[dict]:
        """문서를 스트리밍 생성한다.

        1. MCP chain_action_basis로 관련 법령 검색
        2. 템플릿과 법령 컨텍스트로 프롬프트 구성
        3. Claude 스트리밍 응답
        4. SSE 이벤트: researching -> draft_chunk -> done

        Args:
            doc_type: 문서 유형 ID
            situation: 사용자 상황 설명

        Yields:
            SSE 이벤트 딕셔너리

        Raises:
            ValueError: 지원하지 않는 문서 유형인 경우
        """
        # 유형 검증
        template = get_doc_template(doc_type)
        if not template:
            raise ValueError(f"지원하지 않는 문서 유형입니다: {doc_type}")

        doc_id = str(uuid.uuid4())

        # 1단계: 관련 법령 검색
        yield {"event": "researching", "data": {"message": "관련 법령을 검색하고 있습니다..."}}

        law_context = ""
        try:
            result = await self._mcp.chain_action_basis(situation)
            # MCP 응답에서 텍스트 컨텍스트 추출
            content_list = result.get("content", [])
            context_parts: list[str] = []
            for item in content_list:
                if isinstance(item, dict) and item.get("text"):
                    context_parts.append(str(item["text"]))
            law_context = "\n\n".join(context_parts)
        except Exception:
            # 법령 검색 실패 시 컨텍스트 없이 진행
            law_context = ""

        # 2단계: 프롬프트 구성
        prompt = get_doc_prompt(doc_type, situation, law_context)

        # 구조 가이드를 컨텍스트로 전달
        context = [{"role": "user", "content": f"문서 구조 가이드:\n{template.structure_guide}"}]
        context.append({"role": "assistant", "content": "네, 해당 구조 가이드를 참고하여 문서를 작성하겠습니다."})

        # 3단계: LLM 스트리밍
        full_text = ""
        async for chunk in self._llm.stream(
            prompt=prompt,
            context=context,
            system=DOC_SYSTEM_PROMPT,
            max_tokens=4096,
        ):
            full_text += chunk
            yield {"event": "draft_chunk", "data": {"chunk": chunk}}

        # 4단계: 저장 및 완료
        now = datetime.now(KST)
        self._store[doc_id] = {
            "markdown": full_text,
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=24)).isoformat(),
        }

        # 만료된 문서 정리
        self._cleanup_expired()

        yield {
            "event": "done",
            "data": {
                "doc_id": doc_id,
                "preview_markdown": full_text,
                "created_at": now.isoformat(),
            },
        }

    async def get_download_url(self, doc_id: str, fmt: str) -> str:
        """문서 다운로드 URL을 반환한다.

        Args:
            doc_id: 문서 ID
            fmt: 파일 형식 (hwp/pdf/md)

        Returns:
            다운로드 URL 문자열

        Raises:
            KeyError: 문서를 찾을 수 없는 경우
            ValueError: 지원하지 않는 형식인 경우
        """
        doc = self._store.get(doc_id)
        if not doc:
            raise KeyError(f"문서를 찾을 수 없습니다: {doc_id}")

        # 만료 확인
        expires_at = datetime.fromisoformat(doc["expires_at"])
        if datetime.now(KST) > expires_at:
            del self._store[doc_id]
            raise KeyError(f"문서가 만료되었습니다: {doc_id}")

        if fmt == "md":
            # 마크다운은 직접 반환 (실제로는 파일 서빙 URL)
            return f"/api/docs/raw/{doc_id}.md"

        if fmt in ("hwp", "pdf"):
            # kordoc 서비스로 변환 요청
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self._kordoc_url}/convert",
                    json={"markdown": doc["markdown"]},
                )
                response.raise_for_status()
                # kordoc가 변환된 파일 URL을 반환한다고 가정
                result = response.json()
                return str(result.get("file_url", f"/api/docs/raw/{doc_id}.{fmt}"))

        raise ValueError(f"지원하지 않는 형식입니다: {fmt}")

    def get_markdown(self, doc_id: str) -> str | None:
        """저장된 마크다운을 반환한다.

        Args:
            doc_id: 문서 ID

        Returns:
            마크다운 문자열, 없으면 None
        """
        doc = self._store.get(doc_id)
        if not doc:
            return None
        return str(doc["markdown"])

    def _cleanup_expired(self) -> None:
        """만료된 문서를 정리한다."""
        now = datetime.now(KST)
        expired_ids = [
            doc_id
            for doc_id, doc in self._store.items()
            if datetime.fromisoformat(doc["expires_at"]) < now
        ]
        for doc_id in expired_ids:
            del self._store[doc_id]
