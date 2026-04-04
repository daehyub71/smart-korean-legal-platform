"""법령 추적 모듈 테스트."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.modules.reg_tracker.notifier import Notifier
from app.modules.reg_tracker.schemas import (
    LawChange,
    SuggestResponse,
    WatchedLaw,
    WatchRequest,
    WatchResponse,
)
from app.modules.reg_tracker.service import RegTrackerService

# --- 픽스처 ---


@pytest.fixture
def mock_mcp() -> AsyncMock:
    """MCP 클라이언트 모킹."""
    mcp = AsyncMock()
    # suggest_law_names 기본 응답
    mcp.suggest_law_names.return_value = {
        "content": [
            {
                "text": json.dumps(
                    [{"법령ID": "12345", "법령명": "민법"}],
                    ensure_ascii=False,
                )
            }
        ]
    }
    # get_law_history 기본 응답
    mcp.get_law_history.return_value = {
        "content": [{"text": "2024-01-01 일부개정"}]
    }
    # compare_old_new 기본 응답
    mcp.compare_old_new.return_value = {
        "content": [{"text": "제1조 (목적) 변경사항 ..."}]
    }
    return mcp


@pytest.fixture
def mock_llm() -> AsyncMock:
    """LLM 클라이언트 모킹."""
    llm = AsyncMock()
    llm.generate.return_value = "이 법령 개정은 실무에 중요한 영향을 미칩니다."
    return llm


@pytest.fixture
def service(mock_mcp: AsyncMock, mock_llm: AsyncMock) -> RegTrackerService:
    """RegTrackerService 인스턴스 생성."""
    return RegTrackerService(mcp=mock_mcp, llm=mock_llm)


# --- schemas 테스트 ---


class TestSchemas:
    """Pydantic 스키마 검증 테스트."""

    def test_watch_request_minimal(self) -> None:
        """법령명만으로 WatchRequest 생성."""
        req = WatchRequest(law_name="민법")
        assert req.law_name == "민법"
        assert req.notification_email is None
        assert req.notification_slack_webhook is None

    def test_watch_request_full(self) -> None:
        """모든 필드를 포함한 WatchRequest 생성."""
        req = WatchRequest(
            law_name="민법",
            notification_email="test@example.com",
            notification_slack_webhook="https://hooks.slack.com/xxx",
        )
        assert req.notification_email == "test@example.com"
        assert req.notification_slack_webhook == "https://hooks.slack.com/xxx"

    def test_watched_law(self) -> None:
        """WatchedLaw 모델 생성."""
        law = WatchedLaw(
            id="abc",
            law_name="민법",
            law_id="12345",
            last_checked_at="2024-01-01T00:00:00Z",
        )
        assert law.id == "abc"
        assert law.last_revision is None

    def test_law_change(self) -> None:
        """LawChange 모델 생성."""
        change = LawChange(
            date="2024-01-01",
            old_new_compare="변경 전후 비교",
            impact_analysis="영향 분석",
        )
        assert change.date == "2024-01-01"

    def test_watch_response(self) -> None:
        """WatchResponse 모델 생성."""
        resp = WatchResponse(id="abc", law_id="12345", status="watching")
        assert resp.status == "watching"

    def test_suggest_response(self) -> None:
        """SuggestResponse 모델 생성."""
        resp = SuggestResponse(suggestions=["민법", "민사소송법"])
        assert len(resp.suggestions) == 2


# --- service 테스트 ---


class TestRegTrackerServiceWatch:
    """watch() 메서드 테스트."""

    @pytest.mark.asyncio
    async def test_watch_success(self, service: RegTrackerService) -> None:
        """법령 감시 등록 성공."""
        req = WatchRequest(law_name="민법")
        result = await service.watch(req)

        assert isinstance(result, WatchResponse)
        assert result.law_id == "12345"
        assert result.status == "watching"
        assert len(service._watched) == 1

    @pytest.mark.asyncio
    async def test_watch_with_notifications(self, service: RegTrackerService) -> None:
        """알림 설정 포함 감시 등록."""
        req = WatchRequest(
            law_name="민법",
            notification_email="test@example.com",
            notification_slack_webhook="https://hooks.slack.com/xxx",
        )
        result = await service.watch(req)
        watched = service._watched[result.id]

        assert watched.notification_email == "test@example.com"
        assert watched.notification_slack_webhook == "https://hooks.slack.com/xxx"

    @pytest.mark.asyncio
    async def test_watch_law_not_found(
        self, mock_mcp: AsyncMock, mock_llm: AsyncMock
    ) -> None:
        """법령을 찾을 수 없는 경우 ValueError 발생."""
        mock_mcp.suggest_law_names.return_value = {"content": []}
        svc = RegTrackerService(mcp=mock_mcp, llm=mock_llm)

        with pytest.raises(ValueError, match="법령을 찾을 수 없습니다"):
            await svc.watch(WatchRequest(law_name="존재하지않는법"))


class TestRegTrackerServiceList:
    """list_watched() 메서드 테스트."""

    @pytest.mark.asyncio
    async def test_list_empty(self, service: RegTrackerService) -> None:
        """빈 목록 반환."""
        result = await service.list_watched()
        assert result == []

    @pytest.mark.asyncio
    async def test_list_after_watch(self, service: RegTrackerService) -> None:
        """감시 등록 후 목록 반환."""
        await service.watch(WatchRequest(law_name="민법"))
        result = await service.list_watched()

        assert len(result) == 1
        assert result[0].law_name == "민법"


class TestRegTrackerServiceUnwatch:
    """unwatch() 메서드 테스트."""

    @pytest.mark.asyncio
    async def test_unwatch_success(self, service: RegTrackerService) -> None:
        """감시 해제 성공."""
        resp = await service.watch(WatchRequest(law_name="민법"))
        removed = await service.unwatch(resp.id)

        assert removed is True
        assert len(service._watched) == 0

    @pytest.mark.asyncio
    async def test_unwatch_not_found(self, service: RegTrackerService) -> None:
        """존재하지 않는 항목 해제 시도."""
        removed = await service.unwatch("nonexistent")
        assert removed is False


class TestRegTrackerServiceHistory:
    """get_history() 메서드 테스트."""

    @pytest.mark.asyncio
    async def test_get_history_success(self, service: RegTrackerService) -> None:
        """개정 이력 조회 성공."""
        resp = await service.watch(WatchRequest(law_name="민법"))
        history = await service.get_history(resp.id)

        assert len(history) == 1
        assert isinstance(history[0], LawChange)
        assert "영향" in history[0].impact_analysis

    @pytest.mark.asyncio
    async def test_get_history_not_found(self, service: RegTrackerService) -> None:
        """존재하지 않는 항목의 이력 조회."""
        with pytest.raises(KeyError):
            await service.get_history("nonexistent")


class TestRegTrackerServiceSuggest:
    """suggest() 메서드 테스트."""

    @pytest.mark.asyncio
    async def test_suggest_success(self, service: RegTrackerService) -> None:
        """법령명 자동완성 성공."""
        suggestions = await service.suggest("민")
        assert "민법" in suggestions

    @pytest.mark.asyncio
    async def test_suggest_empty(
        self, mock_mcp: AsyncMock, mock_llm: AsyncMock
    ) -> None:
        """결과 없는 자동완성."""
        mock_mcp.suggest_law_names.return_value = {"content": []}
        svc = RegTrackerService(mcp=mock_mcp, llm=mock_llm)

        suggestions = await svc.suggest("xxxxx")
        assert suggestions == []


class TestRegTrackerServiceCheckChanges:
    """check_changes() 메서드 테스트."""

    @pytest.mark.asyncio
    async def test_check_changes_detected(self, service: RegTrackerService) -> None:
        """변경 감지 시 LawChange 반환."""
        resp = await service.watch(WatchRequest(law_name="민법"))
        change = await service.check_changes(resp.id)

        assert change is not None
        assert isinstance(change, LawChange)
        assert change.old_new_compare != ""

    @pytest.mark.asyncio
    async def test_check_changes_no_change(
        self, mock_mcp: AsyncMock, mock_llm: AsyncMock
    ) -> None:
        """변경 없을 때 None 반환."""
        svc = RegTrackerService(mcp=mock_mcp, llm=mock_llm)
        resp = await svc.watch(WatchRequest(law_name="민법"))

        # 첫 번째 확인 — 변경 감지 (last_revision이 None이므로)
        change1 = await svc.check_changes(resp.id)
        assert change1 is not None

        # 두 번째 확인 — 같은 내용이므로 변경 없음
        change2 = await svc.check_changes(resp.id)
        assert change2 is None

    @pytest.mark.asyncio
    async def test_check_changes_not_found(self, service: RegTrackerService) -> None:
        """존재하지 않는 항목의 변경 확인."""
        with pytest.raises(KeyError):
            await service.check_changes("nonexistent")


# --- notifier 테스트 ---


class TestNotifier:
    """알림 서비스 테스트."""

    @pytest.mark.asyncio
    async def test_send_email_missing_credentials(self) -> None:
        """Gmail 인증 정보 없이 이메일 전송 시도."""
        notifier = Notifier()
        settings = MagicMock()
        settings.gmail_client_id = ""
        settings.gmail_refresh_token = ""

        with pytest.raises(ValueError, match="Gmail API 인증 정보"):
            await notifier.send_email(
                to="test@example.com",
                subject="테스트",
                body="본문",
                settings=settings,
            )
        await notifier.close()

    @pytest.mark.asyncio
    async def test_send_slack_success(self) -> None:
        """Slack 메시지 전송 성공 (모킹)."""
        notifier = Notifier()

        mock_response = AsyncMock()
        mock_response.raise_for_status = MagicMock()

        with patch.object(notifier._http, "post", return_value=mock_response) as mock_post:
            await notifier.send_slack(
                webhook_url="https://hooks.slack.com/test",
                message="테스트 메시지",
            )
            mock_post.assert_called_once_with(
                "https://hooks.slack.com/test",
                json={"text": "테스트 메시지"},
            )

        await notifier.close()

    @pytest.mark.asyncio
    async def test_send_email_success(self) -> None:
        """Gmail API 이메일 전송 성공 (모킹)."""
        notifier = Notifier()

        settings = MagicMock()
        settings.gmail_client_id = "client_id"
        settings.gmail_client_secret = "client_secret"
        settings.gmail_refresh_token = "refresh_token"

        # 토큰 갱신 응답 모킹
        token_response = MagicMock()
        token_response.raise_for_status = MagicMock()
        token_response.json = MagicMock(return_value={"access_token": "test_access_token"})

        # 메일 전송 응답 모킹
        send_response = MagicMock()
        send_response.raise_for_status = MagicMock()

        with patch.object(
            notifier._http, "post", side_effect=[token_response, send_response]
        ):
            await notifier.send_email(
                to="test@example.com",
                subject="테스트",
                body="본문",
                settings=settings,
            )

        await notifier.close()


# --- router 테스트 ---


class TestRouter:
    """API 라우터 테스트."""

    def test_suggest_endpoint(self, client) -> None:  # type: ignore[no-untyped-def]
        """법령명 자동완성 엔드포인트 (라우터 등록 확인)."""
        # 라우터가 등록되어 있는지만 확인 (MCP 호출은 모킹 필요)
        from app.modules.reg_tracker.router import router

        routes = [r.path for r in router.routes]  # type: ignore[union-attr]
        assert "/suggest" in routes or "/api/tracker/suggest" in routes

    def test_router_has_all_endpoints(self) -> None:
        """모든 필요 엔드포인트가 라우터에 등록되어 있는지 확인."""
        from app.modules.reg_tracker.router import router

        paths = [r.path for r in router.routes]  # type: ignore[union-attr]
        # 라우터에 prefix가 포함될 수 있으므로 부분 매칭
        paths_str = " ".join(paths)
        assert "watch" in paths_str
        assert "list" in paths_str
        assert "history" in paths_str
        assert "suggest" in paths_str
