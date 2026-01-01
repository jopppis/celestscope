"""Background job for sending pending notification digests."""

import logging
from datetime import UTC, datetime

from sqlmodel import Session, col, or_, select

from skyglass_backend.constants import (
    DAILY_DIGEST_HOURS,
    MAX_NOTIFICATIONS_PER_DIGEST,
    WEEKLY_DIGEST_HOURS,
)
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
from skyglass_backend.models.user import NotificationFrequency
from skyglass_backend.services.notification_service import NotificationService
from skyglass_backend.utils.email import DeliveryStatus

logger = logging.getLogger(__name__)


class DigestJobService:
    """Service for processing and sending pending notification digests.

    This job:
    1. Groups pending notifications by user
    2. For each user with pending notifications:
       - If DAILY_DIGEST and 24+ hours since last digest, send digest
       - If WEEKLY_DIGEST and 7+ days since last digest, send digest
       - If IMMEDIATE and rate limit cleared (15+ minutes), send digest
    3. Respects rate limits and user preferences
    4. Limits digest size to MAX_NOTIFICATIONS_PER_DIGEST
    """

    def __init__(
        self,
        notification_service: NotificationService | None = None,
    ) -> None:
        """Initialize the digest job service.

        Args:
            notification_service: Service for sending notifications.
        """
        self.notification_service = notification_service or NotificationService()

    def run(self, session: Session | None = None) -> None:
        """Send pending notification digests based on user preferences.

        Args:
            session: Database session. If None, creates a new session.
        """
        if session is None:
            with Session(get_engine()) as context_session:
                self._send_pending_notification_digests(context_session)
        else:
            self._send_pending_notification_digests(session)

    def _send_pending_notification_digests(self, session: Session) -> None:
        """Send pending notification digests for all eligible users."""
        logger.info("Starting send_pending_notification_digests job")

        users_with_pending = self._get_users_with_pending_notifications(session)
        logger.info(f"Found {len(users_with_pending)} users with pending notifications")

        for user in users_with_pending:
            try:
                self._process_user_pending_notifications(session, user)
                session.commit()
            except Exception:
                logger.exception(
                    f"Error processing pending notifications for user {user.id}"
                )
                session.rollback()

        logger.info("Completed send_pending_notification_digests job")

    def _get_users_with_pending_notifications(self, session: Session) -> list[User]:
        """Get all users that have pending notifications and email enabled.

        Returns:
            List of users with pending notifications.
        """
        statement = (
            select(User)
            .join(Monitoring)
            .join(MonitoringAOI)
            .join(Scene)
            .join(Notification)
            .where(Notification.delivery_status == DeliveryStatus.PENDING)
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

    def _process_user_pending_notifications(self, session: Session, user: User) -> None:
        """Process pending notifications for a single user.

        Args:
            session: Database session.
            user: User to process notifications for.
        """
        set_user_id(str(user.id))
        try:
            if not self._should_send_digest(session, user):
                logger.debug(
                    f"Not time to send digest for user {user.id} "
                    f"(frequency: {user.notification_frequency})"
                )
                return

            pending_notifications = (
                self.notification_service._get_pending_notifications(session, user)
            )

            if not pending_notifications:
                logger.debug(f"No pending notifications for user {user.id}")
                return

            notifications_to_send = pending_notifications[:MAX_NOTIFICATIONS_PER_DIGEST]

            logger.info(
                f"Sending digest with {len(notifications_to_send)} notifications "
                f"for user {user.id} (frequency: {user.notification_frequency})"
            )

            self.notification_service._send_digest_email(
                session, user, notifications_to_send
            )
        finally:
            set_user_id(None)

    def _should_send_digest(self, session: Session, user: User) -> bool:
        """Determine if a digest should be sent for a user.

        Args:
            session: Database session.
            user: User to check.

        Returns:
            True if digest should be sent, False otherwise.
        """
        if user.notification_frequency == NotificationFrequency.IMMEDIATE:
            interval_seconds = settings.EMAIL_RATE_LIMIT_MINUTES * 60
        elif user.notification_frequency == NotificationFrequency.DAILY_DIGEST:
            interval_seconds = DAILY_DIGEST_HOURS * 3600
        elif user.notification_frequency == NotificationFrequency.WEEKLY_DIGEST:
            interval_seconds = WEEKLY_DIGEST_HOURS * 3600
        else:
            return False

        # Check time since last sent notification for consistent intervals
        last_sent_time = self.notification_service._get_last_notification_time(
            session, user
        )
        if last_sent_time is None:
            return True  # First-time user: send immediately

        seconds_since_sent = (datetime.now(UTC) - last_sent_time).total_seconds()
        return seconds_since_sent >= interval_seconds
