"""법령 변경 주기 확인 스케줄러.

프로덕션 환경에서는 Cloud Scheduler로 트리거한다.
로컬 개발 시에는 APScheduler를 사용할 수 있다.
"""

import logging

from app.core.config import Settings

from .notifier import Notifier
from .service import RegTrackerService

logger = logging.getLogger(__name__)


async def check_all_watched_laws(
    service: RegTrackerService,
    notifier: Notifier,
    settings: Settings,
) -> None:
    """모든 감시 법령의 변경 사항을 확인하고 알림을 전송한다.

    Args:
        service: 법령 추적 서비스
        notifier: 알림 서비스
        settings: 앱 설정
    """
    watched_list = await service.list_watched()

    for watched in watched_list:
        try:
            change = await service.check_changes(watched.id)
            if change is None:
                logger.info("변경 없음: %s (%s)", watched.law_name, watched.id)
                continue

            logger.info("변경 감지: %s (%s)", watched.law_name, watched.id)

            # 알림 메시지 구성
            message = (
                f"[법령 변경 알림] {watched.law_name}\n"
                f"변경일: {change.date}\n\n"
                f"영향 분석:\n{change.impact_analysis}"
            )

            # 이메일 알림 전송
            if watched.notification_email:
                try:
                    await notifier.send_email(
                        to=watched.notification_email,
                        subject=f"[SKLP] 법령 변경 알림 - {watched.law_name}",
                        body=message,
                        settings=settings,
                    )
                    logger.info("이메일 알림 전송 완료: %s", watched.notification_email)
                except Exception:
                    logger.exception("이메일 알림 전송 실패: %s", watched.notification_email)

            # Slack 알림 전송
            if watched.notification_slack_webhook:
                try:
                    await notifier.send_slack(
                        webhook_url=watched.notification_slack_webhook,
                        message=message,
                    )
                    logger.info("Slack 알림 전송 완료")
                except Exception:
                    logger.exception("Slack 알림 전송 실패")

        except Exception:
            logger.exception("법령 변경 확인 실패: %s (%s)", watched.law_name, watched.id)
