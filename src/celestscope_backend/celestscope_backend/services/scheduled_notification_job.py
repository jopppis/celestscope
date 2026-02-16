"""Background job for sending scheduled notifications after debounce period."""

import time
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, col, or_, select

from celestscope_backend.constants import MAX_NOTIFICATIONS_PER_DIGEST
from celestscope_backend.core.config import settings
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
from celestscope_backend.services.notification_service import NotificationService
from celestscope_backend.services.storage_service import StorageService
from celestscope_backend.utils.email import DeliveryStatus

logger = get_logger(__name__)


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
        storage_service: StorageService | None = None,
    ) -> None:
        """Initialize the scheduled notification job service.

        Args:
            notification_service: Service for sending notifications.
            storage_service: Service for storage operations.
        """
        storage = storage_service or StorageService()
        self.notification_service = notification_service or NotificationService(
            storage_service=storage
        )

    def run(self, session: Session | None = None) -> None:
        """Process scheduled notifications that are ready to send.

        Args:
            session: Database session. If None, creates a new session.
        """
        start_time = time.time()
        job_name = "process_scheduled_notifications"
        status = "success"

        try:
            if session is None:
                with Session(get_engine()) as context_session:
                    # rollback to clear any stale transaction state from pooled connection
                    context_session.rollback()
                    self._process_scheduled_email_notifications(context_session)
            else:
                self._process_scheduled_email_notifications(session)
        except Exception:
            status = "failure"
            raise
        finally:
            duration = time.time() - start_time
            SCHEDULER_JOB_DURATION_SECONDS.labels(job_name=job_name).observe(duration)
            SCHEDULER_JOB_EXECUTIONS_TOTAL.labels(
                job_name=job_name, status=status
            ).inc()

    def _process_scheduled_email_notifications(self, session: Session) -> None:
        """Process all scheduled notifications."""
        users = self._get_users_with_ready_email_notifications(session)
        if not users:
            return

        users_processed = 0
        errors = 0

        for user in users:
            try:
                self._process_user_email_notifications(session, user)
                session.commit()
                users_processed += 1
            except Exception:
                logger.exception(
                    "error processing scheduled notifications", user_id=str(user.id)
                )
                session.rollback()
                errors += 1

        logger.info(
            "scheduled notification job completed",
            user_count=len(users),
            users_processed=users_processed,
            errors=errors,
        )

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
        bind_context(user_id=str(user.id))
        try:
            if not self._can_send_to_user(session, user):
                logger.debug("rate limit prevents sending")
                return

            notifications = self.notification_service.get_scheduled_email_notifications(
                session, user
            )

            if not notifications:
                return

            notifications_to_send = notifications[:MAX_NOTIFICATIONS_PER_DIGEST]

            logger.info(
                "sending scheduled notifications",
                notification_count=len(notifications_to_send),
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
            clear_context()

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
