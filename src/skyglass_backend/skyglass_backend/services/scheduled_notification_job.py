"""Background job for sending scheduled notifications after debounce period."""

import logging
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, col, or_, select

from skyglass_backend.constants import MAX_NOTIFICATIONS_PER_DIGEST
from skyglass_backend.core.config import settings
from skyglass_backend.core.logging import set_user_id
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import (
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    User,
)
from skyglass_backend.services.notification_service import NotificationService
from skyglass_backend.utils.email import DeliveryStatus

logger = logging.getLogger(__name__)


class ScheduledNotificationJobService:
    """Service for processing scheduled notifications after debounce period.

    This job runs frequently and:
    1. Finds users with notifications where scheduled_send_at has passed
    2. For each user, collects all scheduled notifications
    3. Sends as digest if multiple, or single notification if one
    4. Respects rate limits between sends
    """

    def __init__(
        self,
        notification_service: NotificationService | None = None,
    ) -> None:
        """Initialize the scheduled notification job service.

        Args:
            notification_service: Service for sending notifications.
        """
        self.notification_service = notification_service or NotificationService()

    def run(self, session: Session | None = None) -> None:
        """Process scheduled notifications that are ready to send.

        Args:
            session: Database session. If None, creates a new session.
        """
        if session is None:
            with Session(get_engine()) as context_session:
                self._process_scheduled_email_notifications(context_session)
        else:
            self._process_scheduled_email_notifications(session)

    def _process_scheduled_email_notifications(self, session: Session) -> None:
        """Process all scheduled notifications."""
        users = self._get_users_with_ready_email_notifications(session)
        if not users:
            return

        logger.info(
            f"Scheduled notification processing job found {len(users)} users with ready notifications"
        )

        for user in users:
            try:
                self._process_user_email_notifications(session, user)
                session.commit()
            except Exception:
                logger.exception(
                    f"Error processing scheduled notifications for user {user.id}"
                )
                session.rollback()

        logger.info("Completed scheduled notification processing job")

    def _get_users_with_ready_email_notifications(self, session: Session) -> list[User]:
        """Get users with notifications ready to be sent.

        Returns:
            List of users with scheduled notifications that are due.
        """
        now = datetime.now(UTC)
        statement = (
            select(User)
            .join(Monitoring)
            .join(MonitoringAOI)
            .join(Scene)
            .join(Notification)
            .where(Notification.email_delivery_status == DeliveryStatus.PENDING)
            .where(col(Notification.scheduled_send_at).isnot(None))
            .where(col(Notification.scheduled_send_at) <= now)
            .where(User.email_notifications_enabled == True)
            .where(
                or_(
                    Monitoring.email_notifications_enabled == True,
                    col(Monitoring.email_notifications_enabled).is_(None),
                )
            )
            .distinct()
        )
        return list(session.exec(statement).all())

    def _process_user_email_notifications(self, session: Session, user: User) -> None:
        """Process ready notifications for a single user.

        Args:
            session: Database session.
            user: User to process notifications for.
        """
        set_user_id(str(user.id))
        try:
            if not self._can_send_to_user(session, user):
                logger.debug(f"Rate limit prevents sending to user {user.id}")
                return

            notifications = self.notification_service.get_scheduled_email_notifications(
                session, user
            )

            if not notifications:
                return

            notifications_to_send = notifications[:MAX_NOTIFICATIONS_PER_DIGEST]

            logger.info(
                f"Sending {len(notifications_to_send)} scheduled notifications "
                f"for user {user.id}"
            )

            if len(notifications_to_send) == 1:
                self.notification_service.send_email_notification(
                    session, notifications_to_send[0]
                )
            else:
                self.notification_service.send_email_digest(
                    session, user, notifications_to_send
                )
        finally:
            set_user_id(None)

    def _can_send_to_user(self, session: Session, user: User) -> bool:
        """Check if rate limit allows sending to this user.

        Args:
            session: Database session.
            user: User to check rate limit for.

        Returns:
            True if sending is allowed, False if rate limited.
        """
        last_sent = self.notification_service.get_last_email_notification_time(
            session, user
        )
        if last_sent is None:
            return True

        time_since_last = datetime.now(UTC) - last_sent
        return time_since_last >= timedelta(minutes=settings.EMAIL_RATE_LIMIT_MINUTES)
