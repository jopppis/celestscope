"""Service for managing notifications and sending email alerts."""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import UUID

import boto3
from fastapi import status
from pywebpush import WebPushException, webpush
from sqlmodel import Session, and_, col, or_, select

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.core.metrics import (
    NOTIFICATIONS_FAILED_TOTAL,
    NOTIFICATIONS_SENT_TOTAL,
    PUSH_SUBSCRIPTIONS_EXPIRED_TOTAL,
)
from celestscope_backend.models import (
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    User,
)
from celestscope_backend.models.interpretation import InterpretationCreate
from celestscope_backend.models.notification import (
    NotificationCreate,
)
from celestscope_backend.models.user import EmailNotificationFrequency
from celestscope_backend.utils import token as token_utils
from celestscope_backend.utils.email import (
    DeliveryStatus,
    generate_image_only_alert_email,
    generate_monitoring_alert_email,
    generate_monitoring_confirmation_email,
    generate_notification_digest_email,
    send_email,
)

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

logger = get_logger(__name__)


class NotificationServiceError(Exception):
    """Base exception for notification service errors."""


@dataclass
class DigestData:
    """Data prepared for sending a digest email."""

    interpretations: list[Interpretation] = field(default_factory=list)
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
        s3_client: "S3Client | None" = None,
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
    def s3_client(self) -> "S3Client":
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

    def generate_signed_url(
        self, s3_url: str | None, expiration: int = 604800
    ) -> str | None:
        """Generate a signed URL for an S3 path.

        Args:
            s3_url: S3 URL in format s3://bucket/key.
            expiration: URL expiration time in seconds (default: 7 days).

        Returns:
            Signed URL or None if URL is empty/None.

        Raises:
            NotificationServiceError: If URL generation fails.
        """
        if not s3_url:
            return None

        if not s3_url.startswith("s3://"):
            msg = f"Unsupported URL format: {s3_url}"
            raise NotificationServiceError(msg)

        parts = s3_url[5:].split("/", 1)
        if len(parts) != 2:  # noqa: PLR2004
            msg = f"Invalid S3 URL: {s3_url}"
            raise NotificationServiceError(msg)

        try:
            bucket, key = parts
            return self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": key},
                ExpiresIn=expiration,
            )
        except Exception as e:
            logger.exception("failed to generate signed url", url=s3_url)
            raise NotificationServiceError(
                f"Failed to generate signed URL for {s3_url}"
            ) from e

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
        return self.generate_signed_url(scene.url, expiration)

    def get_last_email_notification_time(
        self,
        session: Session,
        user: User,
        frequency: EmailNotificationFrequency | None = None,
    ) -> datetime | None:
        """Get the time of the last sent notification for a user.

        Args:
            session: Database session.
            user: User to get last notification time for.
            frequency: If provided, only consider notifications from monitorings
                with this effective frequency.

        Returns:
            Datetime of last sent notification or None if no notifications sent.
        """
        statement = (
            select(Notification)
            .join(Scene)
            .join(MonitoringAOI)
            .join(Monitoring)
            .where(Monitoring.user_id == user.id)
            .where(Notification.email_delivery_status == DeliveryStatus.SENT)
            .order_by(col(Notification.email_sent_at).desc())
        )

        if frequency is not None:
            statement = statement.where(
                or_(
                    Monitoring.email_notification_frequency == frequency,
                    and_(
                        col(Monitoring.email_notification_frequency).is_(None),
                        user.email_notification_frequency == frequency,
                    ),
                )
            )

        last_notification = session.exec(statement).first()
        return last_notification.email_sent_at if last_notification else None

    def get_pending_unscheduled_email_notifications(
        self, session: Session, user: User
    ) -> list[Notification]:
        """Get pending unscheduled notifications for a user.

        Returns notifications where:
        - delivery_status is PENDING
        - scheduled_send_at is None (i.e. notification without immidiate sending)
        - monitoring has email notifications enabled

        Args:
            session: Database session.
            user: User to get pending unscheduled notifications for.

        Returns:
            List of pending unscheduled notifications for a user.
        """
        statement = (
            select(Notification)
            .join(Scene)
            .join(MonitoringAOI)
            .join(Monitoring)
            .where(Monitoring.user_id == user.id)
            .where(Notification.email_delivery_status == DeliveryStatus.PENDING)
            .where(col(Notification.scheduled_send_at).is_(None))
            .where(
                or_(
                    Monitoring.email_notifications_enabled == True,
                    col(Monitoring.email_notifications_enabled).is_(None),
                )
            )
            .order_by(col(Notification.created_at))
        )

        return list(session.exec(statement).all())

    def get_scheduled_email_notifications(
        self, session: Session, user: User
    ) -> list[Notification]:
        """Get all notifications ready to be sent for a user.

        Returns notifications where:
        - delivery_status is PENDING
        - scheduled_send_at is not None (i.e. notification with immidiate sending)
        - monitoring has email notifications enabled

        Args:
            session: Database session.
            user: User to get scheduled notifications for.

        Returns:
            List of scheduled notifications ready to be sent.
        """
        statement = (
            select(Notification)
            .join(Scene)
            .join(MonitoringAOI)
            .join(Monitoring)
            .where(Monitoring.user_id == user.id)
            .where(Notification.email_delivery_status == DeliveryStatus.PENDING)
            .where(
                or_(
                    Monitoring.email_notifications_enabled == True,
                    col(Monitoring.email_notifications_enabled).is_(None),
                )
            )
            .where(col(Notification.scheduled_send_at).isnot(None))
            .order_by(col(Notification.created_at))
        )
        return list(session.exec(statement).all())

    def schedule_ai_alert_notification(
        self,
        session: Session,
        interpretation: Interpretation,
    ) -> Notification:
        """Schedule an alert notification for a triggered AI interpretation.

        Creates a PENDING notification. Actual sending is handled by background jobs.

        Args:
            session: Database session.
            interpretation: Interpretation that triggered the alert.

        Returns:
            Created notification record.

        Raises:
            NotificationServiceError: If interpretation did not trigger an alert.
        """
        if not interpretation.alert_triggered:
            msg = f"Interpretation {interpretation.id} did not trigger an alert"
            raise NotificationServiceError(msg)

        if not session.is_modified(interpretation):
            session.refresh(interpretation)

        scene = interpretation.scene
        return self._schedule_notification(
            session=session,
            scene=scene,
            interpretation_id=interpretation.id,
        )

    def schedule_image_notification(
        self,
        session: Session,
        scene: Scene,
    ) -> Notification:
        """Schedule an image notification for a non-AI monitoring.

        Creates an Interpretation with is_image_notification=True and a PENDING
        notification linked to it.

        Args:
            session: Database session.
            scene: Scene to schedule notification for.

        Returns:
            Created notification record.
        """
        if not session.is_modified(scene):
            session.refresh(scene)

        acquisition_date = ""
        if scene.acquisition_datetime:
            acquisition_date = f" at {scene.acquisition_datetime.strftime('%b %d, %Y')}"

        interpretation_create = InterpretationCreate(
            scene_id=scene.id,
            interpretation_text=f"Image captured{acquisition_date}",
            model_name=None,
            prompt_version=None,
            alert_triggered=True,
            is_image_notification=True,
            confidence=None,
        )
        interpretation = Interpretation.model_validate(interpretation_create)
        session.add(interpretation)
        session.flush()

        return self._schedule_notification(
            session=session,
            scene=scene,
            interpretation_id=interpretation.id,
        )

    def _schedule_notification(
        self,
        session: Session,
        scene: Scene,
        interpretation_id: UUID | None,
    ) -> Notification:
        """Create a notification record scheduled for debounced delivery.

        All notifications are created as PENDING. For IMMEDIATE frequency users,
        scheduled_send_at is set to now + debounce delay. Actual sending is
        handled by ScheduledNotificationJobService.

        Args:
            session: Database session.
            scene: Scene to send notification for.
            interpretation_id: Optional interpretation ID for alert notifications.

        Returns:
            Created notification record.
        """
        monitoring = scene.monitoring_aoi.monitoring
        user = monitoring.user

        notification_create = NotificationCreate(
            scene_id=scene.id,
            interpretation_id=interpretation_id,
        )
        notification = Notification.model_validate(notification_create)

        if (
            monitoring.get_effective_email_notifications_enabled()
            and monitoring.get_effective_email_notification_frequency()
            == EmailNotificationFrequency.IMMEDIATE
        ):
            notification.scheduled_send_at = datetime.now(UTC) + timedelta(
                minutes=settings.NOTIFICATION_DEBOUNCE_MINUTES
            )

        if not monitoring.get_effective_email_notifications_enabled():
            notification.email_delivery_status = None
        else:
            notification.email_delivery_status = DeliveryStatus.PENDING

        session.add(notification)
        session.flush()

        if monitoring.get_effective_push_notifications_enabled():
            notification.push_delivery_status = DeliveryStatus.PENDING
            self._send_push_notification(session, notification)
        else:
            notification.push_delivery_status = None

        logger.info(
            "created notification",
            notification_id=str(notification.id),
            user_id=str(user.id),
            interpretation_id=str(interpretation_id) if interpretation_id else None,
            scheduled_send_at=notification.scheduled_send_at.isoformat()
            if notification.scheduled_send_at
            else None,
        )
        return notification

    def _send_push_notification(
        self, session: Session, notification: Notification
    ) -> None:
        """Send a push notification to all user devices.

        Args:
            session: Database session.
            notification: Notification to send.
        """
        scene = notification.scene
        if not session.is_modified(notification):
            session.refresh(notification)

        monitoring = scene.monitoring_aoi.monitoring
        user = monitoring.user

        if not settings.VAPID_PRIVATE_KEY or not settings.VAPID_CLAIM_EMAIL:
            logger.error(
                "vapid keys not configured, skipping push notification",
                notification_id=str(notification.id),
                user_id=str(user.id),
            )
            notification.push_delivery_status = DeliveryStatus.FAILED
            notification.push_failure_reason = "VAPID keys not configured"
            notification.push_failed_at = datetime.now(UTC)
            session.flush()
            return

        payload = self._construct_push_payload(notification, monitoring, scene)

        subscriptions = user.push_subscriptions
        if not subscriptions:
            notification.push_delivery_status = DeliveryStatus.FAILED
            notification.push_failure_reason = "No push subscriptions found"
            notification.push_failed_at = datetime.now(UTC)
            session.flush()
            return

        sent_count, failed_count, expired_count = self._send_push_to_subscriptions(
            session, user, subscriptions, payload
        )

        logger.info(
            "push notification sent",
            notification_id=str(notification.id),
            subscription_count=len(subscriptions),
            sent_count=sent_count,
            failed_count=failed_count,
            expired_count=expired_count,
        )

        if sent_count > 0:
            notification.push_delivery_status = DeliveryStatus.SENT
            notification.push_sent_at = datetime.now(UTC)
            NOTIFICATIONS_SENT_TOTAL.labels(channel="push").inc()
        else:
            notification.push_delivery_status = DeliveryStatus.FAILED
            notification.push_failure_reason = "Failed to send to any subscription"
            notification.push_failed_at = datetime.now(UTC)
            NOTIFICATIONS_FAILED_TOTAL.labels(channel="push").inc()

        session.flush()

    def _construct_push_payload(
        self, notification: Notification, monitoring: Monitoring, scene: Scene
    ) -> dict[str, Any]:
        """Construct the push notification payload."""
        acquisition_date_str = (
            scene.acquisition_datetime.strftime("%Y-%m-%d %H:%M:%S")
            if scene.acquisition_datetime
            else None
        )
        if (
            notification.interpretation is None
            or notification.interpretation.is_image_notification
        ):
            title = "New Satellite Image"
            body = f"New image captured for {monitoring.name}"
            if acquisition_date_str:
                body = f"{body} at {acquisition_date_str}"
        else:
            title = "New Alert"
            body = f"New alert available for {monitoring.name}"
            if acquisition_date_str:
                body = f"{body}, image captured at {acquisition_date_str}"
            if (
                notification.interpretation
                and notification.interpretation.interpretation_text
            ):
                body = (
                    f"{body}\n\n{notification.interpretation.interpretation_text[:100]}"
                )

        try:
            signed_scene_image_url = self.generate_signed_scene_url(scene)
        except NotificationServiceError:
            logger.warning(
                "failed to generate signed url, continuing without image",
                scene_id=str(scene.id),
                user_id=str(monitoring.user_id),
            )
            signed_scene_image_url = None

        return {
            "title": title,
            "body": body,
            "icon": "/pwa-192x192.png",
            "image": signed_scene_image_url,
            "data": {
                "url": f"/dashboard/scenes/{scene.id}",
                "notification_id": str(notification.id),
            },
        }

    def _send_push_to_subscriptions(
        self,
        session: Session,
        user: User,
        subscriptions: list[Any],
        payload: dict[str, Any],
    ) -> tuple[int, int, int]:
        """Send push notification to a list of subscriptions.

        Returns:
            Tuple of (sent_count, failed_count, expired_count).
        """
        sent_count = 0
        failed_count = 0
        expired_count = 0
        json_payload = json.dumps(payload)

        for sub in subscriptions:
            try:
                webpush(
                    subscription_info={
                        "endpoint": sub.endpoint,
                        "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                    },
                    data=json_payload,
                    vapid_private_key=settings.VAPID_PRIVATE_KEY,
                    vapid_claims={"sub": f"mailto:{settings.VAPID_CLAIM_EMAIL}"},
                )
                sent_count += 1
            except WebPushException as e:
                # Check for 410 Gone (expired subscription)
                if (
                    (
                        e.response is not None
                        and e.response.status_code == status.HTTP_410_GONE
                    )
                    or "410" in str(e)
                    or "Gone" in str(e)
                ):
                    logger.warning(
                        "push subscription expired, removing",
                        subscription_id=str(sub.id),
                        user_id=str(user.id),
                    )
                    session.delete(sub)
                    PUSH_SUBSCRIPTIONS_EXPIRED_TOTAL.inc()
                    expired_count += 1
                else:
                    logger.exception("webpush failed", subscription_id=str(sub.id))
                    failed_count += 1
            except Exception:
                logger.exception("webpush failed", subscription_id=str(sub.id))
                failed_count += 1

        return sent_count, failed_count, expired_count

    def send_email_notification(
        self, session: Session, notification: Notification
    ) -> None:
        """Send a single notification email.

        Args:
            session: Database session.
            notification: Notification to send.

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
                "failed to generate signed url, continuing without image",
                scene_id=str(scene.id),
                user_id=str(monitoring.user_id),
            )
            signed_scene_image_url = None

        dashboard_link = f"{settings.FRONTEND_HOST}/dashboard/scenes/{scene.id}"
        unsubscribe_token = token_utils.generate_unsubscribe_token(user.id)
        unsubscribe_link = (
            f"{settings.FRONTEND_HOST}/unsubscribe?token={unsubscribe_token}"
        )
        monitoring_unsubscribe_token = (
            token_utils.generate_monitoring_unsubscribe_token(user.id, monitoring.id)
        )
        monitoring_unsubscribe_link = f"{settings.FRONTEND_HOST}/monitoring-unsubscribe?token={monitoring_unsubscribe_token}"

        interpretation = notification.interpretation
        if interpretation is None:
            msg = f"Notification {notification.id} has no interpretation"
            raise NotificationServiceError(msg)

        if interpretation.is_image_notification:
            email_data = generate_image_only_alert_email(
                email_to=user.email,
                scene=scene,
                monitoring=monitoring,
                signed_scene_image_url=signed_scene_image_url,
                dashboard_link=dashboard_link,
                unsubscribe_link=unsubscribe_link,
                monitoring_unsubscribe_link=monitoring_unsubscribe_link,
            )
            error_context = f"image notification for scene {scene.id}"
        else:
            email_data = generate_monitoring_alert_email(
                email_to=user.email,
                interpretation=interpretation,
                signed_scene_image_url=signed_scene_image_url,
                dashboard_link=dashboard_link,
                unsubscribe_link=unsubscribe_link,
                monitoring_unsubscribe_link=monitoring_unsubscribe_link,
            )
            error_context = f"AI alert for interpretation {interpretation.id}"

        try:
            delivery_status = send_email(
                email_to=user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
            )

            notification.email_delivery_status = delivery_status

            if delivery_status == DeliveryStatus.SENT:
                notification.email_sent_at = datetime.now(UTC)
                NOTIFICATIONS_SENT_TOTAL.labels(channel="email").inc()
            else:
                notification.email_failed_at = datetime.now(UTC)
                NOTIFICATIONS_FAILED_TOTAL.labels(channel="email").inc()
            session.flush()

        except Exception as e:
            logger.exception(
                "failed to send notification email",
                error_context=error_context,
                user_id=str(user.id),
                notification_id=str(notification.id),
            )

            notification.email_delivery_status = DeliveryStatus.FAILED
            notification.email_failed_at = datetime.now(UTC)
            notification.email_failure_reason = str(e)[:1000]
            session.flush()

            raise NotificationServiceError(
                f"Failed to send notification email for {error_context}"
            ) from e

    def send_email_digest(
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
                "no valid notifications to include in digest, skipping email",
                user_id=str(user.id),
            )
            return

        unsubscribe_token = token_utils.generate_unsubscribe_token(user.id)
        unsubscribe_link = (
            f"{settings.FRONTEND_HOST}/unsubscribe?token={unsubscribe_token}"
        )

        email_data = generate_notification_digest_email(
            email_to=user.email,
            interpretations=digest_data.interpretations,
            scenes=digest_data.scenes,
            signed_scene_urls=digest_data.signed_scene_urls,
            dashboard_link=f"{settings.FRONTEND_HOST}/dashboard/monitorings",
            unsubscribe_link=unsubscribe_link,
        )

        try:
            delivery_status = send_email(
                email_to=user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
                unsubscribe_link=email_data.unsubscribe_link,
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

            interpretation = notification.interpretation
            if interpretation is None:
                logger.warning(
                    "notification has no interpretation, skipping",
                    notification_id=str(notification.id),
                    user_id=str(notification.scene.monitoring_aoi.monitoring.user_id),
                )
                continue

            if interpretation.is_image_notification:
                self._prepare_image_notification_for_digest(notification, digest_data)
            else:
                self._prepare_ai_notification_for_digest(notification, digest_data)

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
                "notification has no interpretation, skipping",
                notification_id=str(notification.id),
                user_id=str(notification.scene.monitoring_aoi.monitoring.user_id),
            )
            return

        scene = interpretation.scene

        digest_data.interpretations.append(interpretation)
        digest_data.scenes.append(scene)
        digest_data.included_notifications.append(notification)

        try:
            digest_data.signed_scene_urls[scene.id] = self.generate_signed_scene_url(
                scene
            )
        except NotificationServiceError:
            logger.warning(
                "failed to generate signed url, continuing without image",
                scene_id=str(scene.id),
                user_id=str(scene.monitoring_aoi.monitoring.user_id),
            )

    def _prepare_image_notification_for_digest(
        self, notification: Notification, digest_data: DigestData
    ) -> None:
        """Prepare a non-AI (image-only) notification for inclusion in a digest.

        Args:
            notification: Notification with interpretation to process.
            digest_data: DigestData to append results to.
        """
        interpretation = notification.interpretation
        if interpretation is None:
            logger.warning(
                "notification has no interpretation, skipping",
                notification_id=str(notification.id),
                user_id=str(notification.scene.monitoring_aoi.monitoring.user_id),
            )
            return

        scene = interpretation.scene

        digest_data.interpretations.append(interpretation)
        digest_data.scenes.append(scene)
        digest_data.included_notifications.append(notification)

        try:
            digest_data.signed_scene_urls[scene.id] = self.generate_signed_scene_url(
                scene
            )
        except NotificationServiceError:
            logger.warning(
                "failed to generate signed url, continuing without image",
                scene_id=str(scene.id),
                user_id=str(scene.monitoring_aoi.monitoring.user_id),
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
            notification.email_delivery_status = delivery_status
            if delivery_status == DeliveryStatus.SENT:
                notification.email_sent_at = timestamp
            else:
                notification.email_failed_at = timestamp

        for notification in all_notifications:
            if notification not in included_notifications:
                notification.email_delivery_status = DeliveryStatus.FAILED
                notification.email_failed_at = timestamp
                notification.email_failure_reason = (
                    "Missing scene or interpretation data"
                )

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
        logger.exception(
            "failed to send digest email",
            user_id=str(user.id),
        )

        failed_at = datetime.now(UTC)
        for notification in included_notifications:
            notification.email_delivery_status = DeliveryStatus.FAILED
            notification.email_failed_at = failed_at
            notification.email_failure_reason = str(error)[:1000]

        session.flush()

        raise NotificationServiceError(
            f"Failed to send digest email for user {user.id}"
        ) from error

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
            logger.exception(
                "failed to send monitoring confirmation email",
                monitoring_id=str(monitoring.id),
                user_id=str(monitoring.user_id),
            )
            raise NotificationServiceError(
                f"Failed to send monitoring confirmation email for monitoring {monitoring.id}"
            ) from e
