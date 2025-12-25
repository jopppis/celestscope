"""Service for managing notifications and sending email alerts."""

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

import boto3
from mypy_boto3_s3 import S3Client
from sqlmodel import Session, col, select

from skyglass_backend.core.config import settings
from skyglass_backend.models import (
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    User,
)
from skyglass_backend.models.notification import (
    NotificationCreate,
)
from skyglass_backend.models.user import NotificationFrequency
from skyglass_backend.utils.email import (
    DeliveryStatus,
    generate_image_only_alert_email,
    generate_monitoring_alert_email,
    generate_monitoring_confirmation_email,
    generate_notification_digest_email,
    send_email,
)

logger = logging.getLogger(__name__)


class NotificationServiceError(Exception):
    """Base exception for notification service errors."""


@dataclass
class DigestData:
    """Data prepared for sending a digest email."""

    interpretations: list[Interpretation | None] = field(default_factory=list)
    scenes: list[Scene] = field(default_factory=list)
    signed_scene_urls: dict[UUID, str | None] = field(default_factory=dict)
    included_notifications: list[Notification] = field(default_factory=list)


class NotificationService:
    """Service for managing notifications and sending alerts.

    This service handles the creation and sending of alert notifications
    for monitoring alerts and confirmations.
    """

    def __init__(
        self,
        s3_client: S3Client | None = None,
        storage_bucket: str | None = None,
    ) -> None:
        """Initialize the notification service.

        Args:
            s3_client: S3 client for generating signed URLs.
            storage_bucket: S3 bucket name for scene storage.
        """
        self._s3_client = s3_client
        self.storage_bucket = (
            storage_bucket if storage_bucket is not None else settings.STORAGE_S3_BUCKET
        )

    @property
    def s3_client(self) -> S3Client:
        """Get or create S3 client for generating signed URLs."""
        if self._s3_client is None:
            if not settings.STORAGE_S3_ACCESS_KEY or not settings.STORAGE_S3_SECRET_KEY:
                msg = "S3 credentials not configured"
                raise NotificationServiceError(msg)

            self._s3_client = boto3.client(
                "s3",
                endpoint_url=settings.STORAGE_S3_ENDPOINT,
                aws_access_key_id=settings.STORAGE_S3_ACCESS_KEY,
                aws_secret_access_key=settings.STORAGE_S3_SECRET_KEY,
            )
        return self._s3_client

    def generate_signed_scene_url(
        self, scene: Scene, expiration: int = 604800
    ) -> str | None:
        """Generate a signed URL for a scene image.

        Args:
            scene: Scene with URL to image.
            expiration: URL expiration time in seconds (default: 7 days).

        Returns:
            Signed URL or None if scene has no URL.

        Raises:
            NotificationServiceError: If URL generation fails.
        """
        if not scene.url:
            return None

        if not scene.url.startswith("s3://"):
            msg = f"Unsupported scene URL format: {scene.url}"
            raise NotificationServiceError(msg)

        parts = scene.url[5:].split("/", 1)
        if len(parts) != 2:  # noqa: PLR2004
            msg = f"Invalid S3 URL: {scene.url}"
            raise NotificationServiceError(msg)

        try:
            bucket, key = parts
            signed_url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": key},
                ExpiresIn=expiration,
            )
        except Exception as e:
            msg = f"Failed to generate signed URL for {scene.url}: {e!s}"
            logger.exception(msg)
            raise NotificationServiceError(msg) from e

        return signed_url

    def _get_last_notification_time(
        self, session: Session, user: User
    ) -> datetime | None:
        """Get the time of the last sent notification for a user.

        Returns:
            Datetime of last sent notification or None if no notifications sent.
        """
        statement = (
            select(Notification)
            .join(Scene)
            .join(MonitoringAOI)
            .join(Monitoring)
            .where(Monitoring.user_id == user.id)
            .where(Notification.delivery_status == DeliveryStatus.SENT)
            .order_by(col(Notification.sent_at).desc())
        )
        last_notification = session.exec(statement).first()
        return last_notification.sent_at if last_notification else None

    def _should_send_immediately(self, session: Session, user: User) -> bool:
        """Check if a notification should be sent immediately based on rate limits.

        Args:
            session: Database session.
            user: User to check.

        Returns:
            True if notification should be sent, False if rate limited.
        """
        if not user.email_notifications_enabled:
            return False

        if user.notification_frequency != NotificationFrequency.IMMEDIATE:
            return False

        last_notification_time = self._get_last_notification_time(session, user)
        if last_notification_time is None:
            return True

        time_since_last = datetime.now(UTC) - last_notification_time
        return time_since_last >= timedelta(minutes=settings.EMAIL_RATE_LIMIT_MINUTES)

    def _get_pending_notifications(
        self, session: Session, user: User, exclude_id: UUID | None = None
    ) -> list[Notification]:
        """Get all pending notifications for a user.

        Args:
            session: Database session.
            user: User to get pending notifications for.
            exclude_id: Optional notification ID to exclude from results.

        Returns:
            List of pending notifications.
        """
        statement = (
            select(Notification)
            .join(Scene)
            .join(MonitoringAOI)
            .join(Monitoring)
            .where(Monitoring.user_id == user.id)
            .where(Notification.delivery_status == DeliveryStatus.PENDING)
            .order_by(col(Notification.created_at))
        )
        if exclude_id is not None:
            statement = statement.where(Notification.id != exclude_id)
        return list(session.exec(statement).all())

    def send_alert_notification(
        self,
        session: Session,
        interpretation: Interpretation,
    ) -> Notification:
        """Send an alert notification for a triggered interpretation.

        Implements rate limiting and batching:
        - If user has email_notifications_enabled=False, creates PENDING notification
        - If IMMEDIATE frequency and rate limit allows, sends immediately
        - If rate limited, creates PENDING notification and sends digest with all pending
        - If DAILY/WEEKLY frequency, creates PENDING notification

        Args:
            session: Database session.
            interpretation: Interpretation that triggered the alert.

        Returns:
            Created notification record.

        Raises:
            NotificationServiceError: If notification fails.
        """
        if not interpretation.alert_triggered:
            msg = f"Interpretation {interpretation.id} did not trigger an alert"
            raise NotificationServiceError(msg)

        if not session.is_modified(interpretation):
            session.refresh(interpretation)

        scene = interpretation.scene
        monitoring = scene.monitoring_aoi.monitoring
        user = monitoring.user

        notification_create = NotificationCreate(
            scene_id=scene.id,
            interpretation_id=interpretation.id,
        )
        notification = Notification.model_validate(notification_create)
        session.add(notification)
        session.flush()

        if not user.email_notifications_enabled:
            logger.info(
                f"Email notifications disabled for user {user.id}, notification {notification.id} created as PENDING"
            )
            return notification

        should_send = self._should_send_immediately(session, user)

        if should_send:
            pending_notifications = self._get_pending_notifications(
                session, user, exclude_id=notification.id
            )

            if pending_notifications:
                logger.info(
                    f"Sending digest email with {len(pending_notifications) + 1} notifications for user {user.id}"
                )
                self._send_digest_email(
                    session, user, [*pending_notifications, notification]
                )
            else:
                logger.info(
                    f"Sending immediate notification {notification.id} for user {user.id}"
                )
                self._send_single_notification(session, notification)
        else:
            logger.info(
                f"Rate limit prevents sending, notification {notification.id} created as PENDING for user {user.id}"
            )

        return notification

    def send_image_notification(
        self,
        session: Session,
        scene: Scene,
    ) -> Notification:
        """Send an image notification for a non-AI monitoring.

        Creates a notification linked directly to a scene (no interpretation).
        Implements the same rate limiting and batching as AI notifications.

        Args:
            session: Database session.
            scene: Scene to send notification for.

        Returns:
            Created notification record.

        Raises:
            NotificationServiceError: If notification fails.
        """
        if not session.is_modified(scene):
            session.refresh(scene)

        monitoring = scene.monitoring_aoi.monitoring
        user = monitoring.user

        notification_create = NotificationCreate(
            scene_id=scene.id,
        )
        notification = Notification.model_validate(notification_create)
        session.add(notification)
        session.flush()

        if not user.email_notifications_enabled:
            logger.info(
                f"Email notifications disabled for user {user.id}, notification {notification.id} created as PENDING"
            )
            return notification

        should_send = self._should_send_immediately(session, user)

        if should_send:
            pending_notifications = self._get_pending_notifications(
                session, user, exclude_id=notification.id
            )

            if pending_notifications:
                logger.info(
                    f"Sending digest email with {len(pending_notifications) + 1} notifications for user {user.id}"
                )
                self._send_digest_email(
                    session, user, [*pending_notifications, notification]
                )
            else:
                logger.info(
                    f"Sending immediate image notification {notification.id} for user {user.id}"
                )
                self._send_single_image_notification(session, notification)
        else:
            logger.info(
                f"Rate limit prevents sending, notification {notification.id} created as PENDING for user {user.id}"
            )

        return notification

    def _send_single_notification(
        self, session: Session, notification: Notification
    ) -> None:
        """Send a single notification email.

        Args:
            session: Database session.
            notification: Notification to send (must have interpretation_id set).

        Raises:
            NotificationServiceError: If email sending fails.
        """
        interpretation = notification.interpretation
        if interpretation is None:
            msg = f"Notification {notification.id} has no interpretation"
            raise NotificationServiceError(msg)
        scene = interpretation.scene
        monitoring = scene.monitoring_aoi.monitoring
        user = monitoring.user

        try:
            signed_scene_image_url = self.generate_signed_scene_url(scene)
        except NotificationServiceError:
            logger.warning(
                f"Failed to generate signed URL for scene {scene.id}, continuing without image"
            )
            signed_scene_image_url = None

        dashboard_link = (
            f"{settings.FRONTEND_HOST}/dashboard/monitorings/{monitoring.id}"
        )

        email_data = generate_monitoring_alert_email(
            email_to=user.email,
            interpretation=interpretation,
            signed_scene_image_url=signed_scene_image_url,
            dashboard_link=dashboard_link,
        )

        try:
            delivery_status = send_email(
                email_to=user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
            )

            notification.delivery_status = delivery_status

            if delivery_status == DeliveryStatus.SENT:
                notification.sent_at = datetime.now(UTC)
            else:
                notification.failed_at = datetime.now(UTC)
            session.flush()

        except Exception as e:
            msg = f"Failed to send alert email for interpretation {interpretation.id}: {e!s}"
            logger.exception(msg)

            notification.delivery_status = DeliveryStatus.FAILED
            notification.failed_at = datetime.now(UTC)
            notification.failure_reason = str(e)[:1000]
            session.flush()

            raise NotificationServiceError(msg) from e

    def _send_single_image_notification(
        self, session: Session, notification: Notification
    ) -> None:
        """Send a single image-only notification email.

        Args:
            session: Database session.
            notification: Notification to send (must have scene_id set).

        Raises:
            NotificationServiceError: If email sending fails.
        """
        scene = notification.scene
        if scene is None:
            msg = f"Notification {notification.id} has no scene"
            raise NotificationServiceError(msg)
        monitoring = scene.monitoring_aoi.monitoring
        user = monitoring.user

        try:
            signed_scene_image_url = self.generate_signed_scene_url(scene)
        except NotificationServiceError:
            logger.warning(
                f"Failed to generate signed URL for scene {scene.id}, continuing without image"
            )
            signed_scene_image_url = None

        dashboard_link = (
            f"{settings.FRONTEND_HOST}/dashboard/monitorings/{monitoring.id}"
        )

        email_data = generate_image_only_alert_email(
            email_to=user.email,
            scene=scene,
            monitoring=monitoring,
            signed_scene_image_url=signed_scene_image_url,
            dashboard_link=dashboard_link,
        )

        try:
            delivery_status = send_email(
                email_to=user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
            )

            notification.delivery_status = delivery_status

            if delivery_status == DeliveryStatus.SENT:
                notification.sent_at = datetime.now(UTC)
            else:
                notification.failed_at = datetime.now(UTC)
            session.flush()

        except Exception as e:
            msg = f"Failed to send image notification for scene {scene.id}: {e!s}"
            logger.exception(msg)

            notification.delivery_status = DeliveryStatus.FAILED
            notification.failed_at = datetime.now(UTC)
            notification.failure_reason = str(e)[:1000]
            session.flush()

            raise NotificationServiceError(msg) from e

    def _send_digest_email(
        self, session: Session, user: User, notifications: list[Notification]
    ) -> None:
        """Send a digest email with multiple notifications.

        Handles both AI notifications (with interpretations) and non-AI notifications
        (with direct scene links).

        Args:
            session: Database session.
            user: User to send digest to.
            notifications: List of notifications to include in digest.

        Raises:
            NotificationServiceError: If email sending fails.
        """
        digest_data = self._prepare_digest_data(session, notifications)

        if not digest_data.included_notifications:
            logger.warning(
                f"No valid notifications to include in digest for user {user.id}, "
                "skipping email"
            )
            return

        email_data = generate_notification_digest_email(
            email_to=user.email,
            interpretations=digest_data.interpretations,
            scenes=digest_data.scenes,
            signed_scene_urls=digest_data.signed_scene_urls,
            dashboard_link=f"{settings.FRONTEND_HOST}/dashboard/monitorings",
        )

        try:
            delivery_status = send_email(
                email_to=user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
            )
            self._update_notification_statuses(
                session,
                notifications,
                digest_data.included_notifications,
                delivery_status,
            )
        except Exception as e:
            self._handle_digest_send_failure(
                session, user, digest_data.included_notifications, e
            )

    def _prepare_digest_data(
        self, session: Session, notifications: list[Notification]
    ) -> DigestData:
        """Prepare data for a digest email from notifications.

        Extracts interpretations, scenes, and generates signed URLs for each
        valid notification.

        Args:
            session: Database session.
            notifications: List of notifications to process.

        Returns:
            DigestData containing prepared email content.
        """
        digest_data = DigestData()

        for notification in notifications:
            if not session.is_modified(notification):
                session.refresh(notification)

            if notification.interpretation_id is not None:
                self._prepare_ai_notification_for_digest(notification, digest_data)
            else:
                self._prepare_image_notification_for_digest(notification, digest_data)

        return digest_data

    def _prepare_ai_notification_for_digest(
        self, notification: Notification, digest_data: DigestData
    ) -> None:
        """Prepare an AI notification for inclusion in a digest.

        Args:
            notification: Notification with interpretation to process.
            digest_data: DigestData to append results to.
        """
        interpretation = notification.interpretation
        if interpretation is None:
            logger.warning(
                f"Notification {notification.id} has interpretation_id "
                "but no interpretation, skipping"
            )
            return

        digest_data.interpretations.append(interpretation)
        digest_data.scenes.append(interpretation.scene)
        digest_data.included_notifications.append(notification)

        try:
            digest_data.signed_scene_urls[interpretation.scene.id] = (
                self.generate_signed_scene_url(interpretation.scene)
            )
        except NotificationServiceError:
            logger.warning(
                f"Failed to generate signed URL for scene {interpretation.scene.id}, "
                "continuing without image"
            )

    def _prepare_image_notification_for_digest(
        self, notification: Notification, digest_data: DigestData
    ) -> None:
        """Prepare a non-AI (image-only) notification for inclusion in a digest.

        Args:
            notification: Notification with scene to process.
            digest_data: DigestData to append results to.
        """
        scene = notification.scene
        if scene is None:
            logger.warning(f"Notification {notification.id} has no scene, skipping")
            return

        digest_data.interpretations.append(None)
        digest_data.scenes.append(scene)
        digest_data.included_notifications.append(notification)

        try:
            digest_data.signed_scene_urls[scene.id] = self.generate_signed_scene_url(
                scene
            )
        except NotificationServiceError:
            logger.warning(
                f"Failed to generate signed URL for scene {scene.id}, "
                "continuing without image"
            )

    def _update_notification_statuses(
        self,
        session: Session,
        all_notifications: list[Notification],
        included_notifications: list[Notification],
        delivery_status: DeliveryStatus,
    ) -> None:
        """Update notification statuses after sending a digest.

        Args:
            session: Database session.
            all_notifications: All notifications that were candidates for the digest.
            included_notifications: Notifications actually included in the email.
            delivery_status: Result of the email send attempt.
        """
        timestamp = datetime.now(UTC)

        for notification in included_notifications:
            notification.delivery_status = delivery_status
            if delivery_status == DeliveryStatus.SENT:
                notification.sent_at = timestamp
            else:
                notification.failed_at = timestamp

        for notification in all_notifications:
            if notification not in included_notifications:
                notification.delivery_status = DeliveryStatus.FAILED
                notification.failed_at = timestamp
                notification.failure_reason = "Missing scene or interpretation data"

        session.flush()

    def _handle_digest_send_failure(
        self,
        session: Session,
        user: User,
        included_notifications: list[Notification],
        error: Exception,
    ) -> None:
        """Handle a failed digest email send attempt.

        Args:
            session: Database session.
            user: User the digest was for.
            included_notifications: Notifications that were in the digest.
            error: The exception that occurred.

        Raises:
            NotificationServiceError: Always raised after updating statuses.
        """
        msg = f"Failed to send digest email for user {user.id}: {error!s}"
        logger.exception(msg)

        failed_at = datetime.now(UTC)
        for notification in included_notifications:
            notification.delivery_status = DeliveryStatus.FAILED
            notification.failed_at = failed_at
            notification.failure_reason = str(error)[:1000]

        session.flush()

        raise NotificationServiceError(msg) from error

    def send_monitoring_confirmation(
        self,
        monitoring: Monitoring,
        user: User,
    ) -> None:
        """Send a confirmation email when a monitoring is created.

        Args:
            monitoring: The created monitoring.
            user: The user who created the monitoring.

        Raises:
            NotificationServiceError: If email fails to send.
        """
        dashboard_link = (
            f"{settings.FRONTEND_HOST}/dashboard/monitorings/{monitoring.id}"
        )

        email_data = generate_monitoring_confirmation_email(
            email_to=user.email,
            monitoring=monitoring,
            dashboard_link=dashboard_link,
        )

        try:
            send_email(
                email_to=user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
            )
        except Exception as e:
            msg = f"Failed to send monitoring confirmation email for monitoring {monitoring.id}: {e!s}"
            logger.exception(msg)
            raise NotificationServiceError(msg) from e
