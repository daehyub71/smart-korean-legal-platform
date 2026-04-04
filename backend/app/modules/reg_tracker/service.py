"""법령 추적 핵심 비즈니스 로직."""

import json
import uuid
from datetime import datetime, timezone

from app.core.llm_client import LLMClient
from app.core.mcp_client import MCPClient

from .schemas import LawChange, WatchedLaw, WatchRequest, WatchResponse


class RegTrackerService:
    """법령 추적 서비스.

    법령 감시 등록, 변경 감지, AI 영향 분석을 수행한다.
    """

    def __init__(self, mcp: MCPClient, llm: LLMClient) -> None:
        """서비스 초기화.

        Args:
            mcp: MCP 클라이언트
            llm: LLM 클라이언트
        """
        self._mcp = mcp
        self._llm = llm
        # 인메모리 저장소 (프로덕션에서는 DB로 대체)
        self._watched: dict[str, WatchedLaw] = {}

    async def watch(self, request: WatchRequest) -> WatchResponse:
        """법령 감시 등록.

        MCP suggest_law_names로 법령명을 검증하고 등록한다.

        Args:
            request: 감시 등록 요청

        Returns:
            등록 결과

        Raises:
            ValueError: 법령명을 찾을 수 없는 경우
        """
        # MCP로 법령명 검증 및 법령 ID 획득
        suggest_result = await self._mcp.suggest_law_names(request.law_name)
        content = suggest_result.get("content", [])

        # 컨텐츠에서 법령 정보 추출
        law_id = ""
        law_name = request.law_name

        if isinstance(content, list) and len(content) > 0:
            first = content[0]
            if isinstance(first, dict):
                text = first.get("text", "")
                # JSON 텍스트에서 법령 ID 파싱 시도
                try:
                    data = json.loads(text)
                    if isinstance(data, list) and len(data) > 0:
                        law_id = str(data[0].get("법령ID", data[0].get("lawId", "")))
                        law_name = data[0].get("법령명", data[0].get("lawName", law_name))
                    elif isinstance(data, dict):
                        law_id = str(data.get("법령ID", data.get("lawId", "")))
                        law_name = str(data.get("법령명", data.get("lawName", law_name)))
                except (json.JSONDecodeError, TypeError):
                    # 텍스트 그대로 사용
                    law_id = text.strip()

        if not law_id:
            raise ValueError(f"법령을 찾을 수 없습니다: {request.law_name}")

        watch_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        watched = WatchedLaw(
            id=watch_id,
            law_name=law_name,
            law_id=law_id,
            notification_email=request.notification_email,
            notification_slack_webhook=request.notification_slack_webhook,
            last_checked_at=now,
            last_revision=None,
        )
        self._watched[watch_id] = watched

        return WatchResponse(id=watch_id, law_id=law_id, status="watching")

    async def list_watched(self) -> list[WatchedLaw]:
        """감시 중인 법령 목록 반환.

        Returns:
            감시 중인 법령 목록
        """
        return list(self._watched.values())

    async def unwatch(self, watch_id: str) -> bool:
        """법령 감시 해제.

        Args:
            watch_id: 감시 항목 ID

        Returns:
            삭제 성공 여부
        """
        if watch_id in self._watched:
            del self._watched[watch_id]
            return True
        return False

    async def get_history(self, watch_id: str) -> list[LawChange]:
        """법령 개정 이력 조회.

        MCP get_law_history + compare_old_new를 호출하여 이력을 구성한다.

        Args:
            watch_id: 감시 항목 ID

        Returns:
            개정 이력 목록

        Raises:
            KeyError: 감시 항목을 찾을 수 없는 경우
        """
        watched = self._watched.get(watch_id)
        if not watched:
            raise KeyError(f"감시 항목을 찾을 수 없습니다: {watch_id}")

        law_id = watched.law_id

        # MCP 호출: 개정 이력 + 신구 대비
        history_result = await self._mcp.get_law_history(law_id)
        compare_result = await self._mcp.compare_old_new(law_id)

        # 이력 데이터 파싱
        history_content = history_result.get("content", [])
        compare_content = compare_result.get("content", [])

        # 텍스트 추출
        history_text = self._extract_text(history_content)
        compare_text = self._extract_text(compare_content)

        # AI 영향 분석
        impact = await self._llm.generate(
            prompt=f"다음 법령 개정 이력과 신구 대비 내용을 분석하여 주요 변경 사항과 영향을 요약해주세요.\n\n"
            f"[개정 이력]\n{history_text}\n\n[신구 대비]\n{compare_text}",
            system="당신은 한국 법률 전문가입니다. 법령 개정의 영향을 명확하게 분석해주세요.",
            max_tokens=2048,
        )

        changes = [
            LawChange(
                date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                old_new_compare=compare_text,
                impact_analysis=impact,
            )
        ]

        return changes

    async def suggest(self, query: str) -> list[str]:
        """법령명 자동완성.

        Args:
            query: 검색 쿼리

        Returns:
            추천 법령명 목록
        """
        result = await self._mcp.suggest_law_names(query)
        content = result.get("content", [])

        suggestions: list[str] = []
        for item in content if isinstance(content, list) else []:
            if isinstance(item, dict):
                text = item.get("text", "")
                try:
                    data = json.loads(text)
                    if isinstance(data, list):
                        for entry in data:
                            if isinstance(entry, dict):
                                name = entry.get("법령명", entry.get("lawName", ""))
                                if name:
                                    suggestions.append(name)
                    elif isinstance(data, dict):
                        name = data.get("법령명", data.get("lawName", ""))
                        if name:
                            suggestions.append(name)
                except (json.JSONDecodeError, TypeError):
                    if text.strip():
                        suggestions.append(text.strip())

        return suggestions

    async def check_changes(self, watch_id: str) -> LawChange | None:
        """법령 변경 확인 및 AI 영향 분석.

        Args:
            watch_id: 감시 항목 ID

        Returns:
            변경이 감지되면 LawChange, 없으면 None

        Raises:
            KeyError: 감시 항목을 찾을 수 없는 경우
        """
        watched = self._watched.get(watch_id)
        if not watched:
            raise KeyError(f"감시 항목을 찾을 수 없습니다: {watch_id}")

        law_id = watched.law_id

        # 신구 대비로 변경 감지
        compare_result = await self._mcp.compare_old_new(law_id)
        compare_content = compare_result.get("content", [])
        compare_text = self._extract_text(compare_content)

        if not compare_text or compare_text == watched.last_revision:
            # 변경 없음
            now = datetime.now(timezone.utc).isoformat()
            self._watched[watch_id] = watched.model_copy(
                update={"last_checked_at": now}
            )
            return None

        # AI 영향 분석
        impact = await self._llm.generate(
            prompt=f"다음 법령 신구 대비 내용을 분석하여 변경 사항이 실무에 미치는 영향을 요약해주세요.\n\n"
            f"법령명: {watched.law_name}\n\n[신구 대비]\n{compare_text}",
            system="당신은 한국 법률 전문가입니다. 법령 개정의 실무적 영향을 명확하게 분석해주세요.",
            max_tokens=2048,
        )

        now = datetime.now(timezone.utc).isoformat()
        self._watched[watch_id] = watched.model_copy(
            update={"last_checked_at": now, "last_revision": compare_text}
        )

        return LawChange(
            date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            old_new_compare=compare_text,
            impact_analysis=impact,
        )

    @staticmethod
    def _extract_text(content: list | str) -> str:
        """MCP 응답 컨텐츠에서 텍스트를 추출한다.

        Args:
            content: MCP 응답의 content 필드

        Returns:
            추출된 텍스트
        """
        if isinstance(content, str):
            return content

        texts: list[str] = []
        for item in content if isinstance(content, list) else []:
            if isinstance(item, dict):
                texts.append(item.get("text", ""))
            elif isinstance(item, str):
                texts.append(item)
        return "\n".join(texts)
