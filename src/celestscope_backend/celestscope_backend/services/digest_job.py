"""Background job for sending pending notification digests."""

import time
from datetime import UTC, datetime

from sqlmodel import Session, col, or_, select

from celestscope_backend.constants import (
    DAILY_DIGEST_HOURS,
    MAX_NOTIFICATIONS_PER_DIGEST,
    WEEKLY_DIGEST_HOURS,
)
from celestscope_backend.core.logging import bind_context, clear_context, get_logger
from celestscope_backend.core.metrics import (
    SCHEDULER_JOB_DURATION_SECONDS,
    SCHEDULER_JOB_EXECUTIONS_TOTAL,
)
from celestscope_backend.db.engine import get_engine
from celestscope_backend.models import (
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    User,
)
from celestscope_backend.models.user import EmailNotificationFrequency
from celestscope_backend.services.notification_service import NotificationService
from celestscope_backend.utils.email import DeliveryStatus

logger = get_logger(__name__)


class DigestJobService:
    """Service for processing and sending pending notification digests.

    This job handles DAILY_DIGEST and WEEKLY_DIGEST notifications only.
    IMMEDIATE notifications are handled by ScheduledNotificationJobService.

    This job:
    1. Groups pending notifications by user
    2. For each user with pending notifications:
       - If DAILY_DIGEST and 24+ hours since last digest, send digest
       - If WEEKLY_DIGEST and 7+ days since last digest, send digest
    3. Respects rate-limits and user preferences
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
        start_time = time.time()
        job_name = "send_pending_notification_digests"
        status = "success"

        try:
            if session is None:
                with Session(get_engine()) as context_session:
                    # rollback to clear any stale transaction state from pooled connection
                    context_session.rollback()
                    self._send_pending_email_notification_digests(context_session)
            else:
                self._send_pending_email_notification_digests(session)
        except Exception:
            status = "failure"
            raise
        finally:
            duration = time.time() - start_time
            SCHEDULER_JOB_DURATION_SECONDS.labels(job_name=job_name).observe(duration)
            SCHEDULER_JOB_EXECUTIONS_TOTAL.labels(
                job_name=job_name, status=status
            ).inc()

    def _send_pending_email_notification_digests(self, session: Session) -> None:
        """Send pending notification digests for all eligible users."""
        users_with_pending = self._get_users_with_pending_email_notifications(session)

        users_processed = 0
        errors = 0

        for user in users_with_pending:
            try:
                self._process_user_pending_email_notifications(session, user)
                session.commit()
                users_processed += 1
            except Exception:
                logger.exception(
                    "error processing pending notifications", user_id=str(user.id)
                )
                session.rollback()
                errors += 1

        logger.info(
            "digest job completed",
            user_count=len(users_with_pending),
            users_processed=users_processed,
            errors=errors,
        )

    def _get_users_with_pending_email_notifications(
        self, session: Session
    ) -> list[User]:
        """Get users with pending digest notifications.

        Returns users who have pending notifications without scheduled_send_at.

        These are notifications for monitorings with DAILY_DIGEST or WEEKLY_DIGEST
        effective frequency.

        Returns:
            List of users with pending digest notifications.
        """
        statement = (
            select(User)
            .join(Monitoring)
            .join(MonitoringAOI)
            .join(Scene)
            .join(Notification)
            .where(Notification.email_delivery_status == DeliveryStatus.PENDING)
            .where(col(Notification.scheduled_send_at).is_(None))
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

    def _process_user_pending_email_notifications(
        self, session: Session, user: User
    ) -> None:
        """Process pending notifications for a single user.

        Groups notifications by their monitoring's effective frequency and checks
        each group with its own last_sent_time.

        Args:
            session: Database session.
            user: User to process notifications for.
        """
        bind_context(user_id=str(user.id))
        try:
            pending_notifications = (
                self.notification_service.get_pending_unscheduled_email_notifications(
                    session, user
                )
            )

            if not pending_notifications:
                logger.debug("no pending notifications for user")
                return

            now = datetime.now(UTC)
            ready_notifications = []

            for frequency in [
                EmailNotificationFrequency.DAILY_DIGEST,
                EmailNotificationFrequency.WEEKLY_DIGEST,
            ]:
                last_sent_time = (
                    self.notification_service.get_last_email_notification_time(
                        session,
                        user,
                        frequency=frequency,
                    )
                )

                for notification in pending_notifications:
                    monitoring = notification.scene.monitoring_aoi.monitoring
                    effective_freq = (
                        monitoring.get_effective_email_notification_frequency()
                    )

                    if effective_freq != frequency:
                        continue

                    if self._is_ready_for_digest(frequency, last_sent_time, now):
                        ready_notifications.append(notification)

            if not ready_notifications:
                logger.debug("no notifications ready for digest")
                return

            notifications_to_send = ready_notifications[:MAX_NOTIFICATIONS_PER_DIGEST]

            logger.info(
                "sending digest",
                notification_count=len(notifications_to_send),
            )

            self.notification_service.send_email_digest(
                session, user, notifications_to_send
            )
        finally:
            clear_context()

    def _is_ready_for_digest(
        self,
        frequency: EmailNotificationFrequency,
        last_sent_time: datetime | None,
        now: datetime,
    ) -> bool:
        """Check if a notification with given frequency is ready for digest.

        Args:
            frequency: The effective notification frequency.
            last_sent_time: When the last notification was sent to the user.
            now: Current time.

        Returns:
            True if ready for digest, False otherwise.
        """
        if frequency == EmailNotificationFrequency.DAILY_DIGEST:
            interval_seconds = DAILY_DIGEST_HOURS * 3600
        elif frequency == EmailNotificationFrequency.WEEKLY_DIGEST:
            interval_seconds = WEEKLY_DIGEST_HOURS * 3600
        else:
            return False

        if last_sent_time is None:
            return True

        seconds_since_sent = (now - last_sent_time).total_seconds()
        return seconds_since_sent >= interval_seconds
