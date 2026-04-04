"""법령 추적 모듈 Pydantic 스키마."""

from pydantic import BaseModel


class WatchRequest(BaseModel):
    """법령 감시 등록 요청.

    Attributes:
        law_name: 감시할 법령명
        notification_email: 이메일 알림 수신 주소
        notification_slack_webhook: Slack 웹훅 URL
    """

    law_name: str
    notification_email: str | None = None
    notification_slack_webhook: str | None = None


class WatchedLaw(BaseModel):
    """감시 중인 법령 정보.

    Attributes:
        id: 감시 항목 고유 ID
        law_name: 법령명
        law_id: 법령 API ID
        notification_email: 이메일 알림 수신 주소
        notification_slack_webhook: Slack 웹훅 URL
        last_checked_at: 마지막 확인 시각 (ISO 8601)
        last_revision: 마지막 개정 정보
    """

    id: str
    law_name: str
    law_id: str
    notification_email: str | None = None
    notification_slack_webhook: str | None = None
    last_checked_at: str
    last_revision: str | None = None


class LawChange(BaseModel):
    """법령 변경 내역.

    Attributes:
        date: 변경 일자
        old_new_compare: 신구 대비 내용
        impact_analysis: AI 영향 분석 결과
    """

    date: str
    old_new_compare: str
    impact_analysis: str


class WatchResponse(BaseModel):
    """법령 감시 등록 응답.

    Attributes:
        id: 감시 항목 고유 ID
        law_id: 법령 API ID
        status: 등록 상태
    """

    id: str
    law_id: str
    status: str


class SuggestResponse(BaseModel):
    """법령명 자동완성 응답.

    Attributes:
        suggestions: 추천 법령명 목록
    """

    suggestions: list[str]
