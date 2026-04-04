"""법령 변경 알림 서비스.

Gmail API와 Slack Webhook을 통해 알림을 전송한다.
"""

import base64
from email.mime.text import MIMEText

import httpx

from app.core.config import Settings


class Notifier:
    """알림 전송 서비스.

    Gmail API (OAuth2 refresh token)와 Slack Incoming Webhook을 지원한다.
    """

    def __init__(self) -> None:
        self._http = httpx.AsyncClient(timeout=30.0)

    async def send_email(self, to: str, subject: str, body: str, settings: Settings) -> None:
        """Gmail API로 이메일을 전송한다.

        OAuth2 refresh token으로 access token을 갱신한 뒤 Gmail send API를 호출한다.

        Args:
            to: 수신자 이메일 주소
            subject: 메일 제목
            body: 메일 본문
            settings: 앱 설정 (Gmail 인증 정보 포함)

        Raises:
            httpx.HTTPStatusError: API 호출 실패 시
            ValueError: Gmail 인증 정보가 설정되지 않은 경우
        """
        if not settings.gmail_client_id or not settings.gmail_refresh_token:
            raise ValueError("Gmail API 인증 정보가 설정되지 않았습니다.")

        # refresh token -> access token
        token_response = await self._http.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": settings.gmail_client_id,
                "client_secret": settings.gmail_client_secret,
                "refresh_token": settings.gmail_refresh_token,
                "grant_type": "refresh_token",
            },
        )
        token_response.raise_for_status()
        access_token = token_response.json()["access_token"]

        # MIME 메시지 구성
        message = MIMEText(body, "plain", "utf-8")
        message["To"] = to
        message["Subject"] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")

        # Gmail send API 호출
        send_response = await self._http.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            headers={"Authorization": f"Bearer {access_token}"},
            json={"raw": raw},
        )
        send_response.raise_for_status()

    async def send_slack(self, webhook_url: str, message: str) -> None:
        """Slack Incoming Webhook으로 메시지를 전송한다.

        Args:
            webhook_url: Slack Incoming Webhook URL
            message: 전송할 메시지

        Raises:
            httpx.HTTPStatusError: Webhook 호출 실패 시
        """
        response = await self._http.post(
            webhook_url,
            json={"text": message},
        )
        response.raise_for_status()

    async def close(self) -> None:
        """HTTP 클라이언트를 종료한다."""
        await self._http.aclose()
