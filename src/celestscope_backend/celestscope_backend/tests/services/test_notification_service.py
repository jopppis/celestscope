"""Tests for notification service."""

import json
import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from sqlmodel import Session

from celestscope_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    SceneImage,
    User,
)
from celestscope_backend.models.monitoring import MonitoringType
from celestscope_backend.models.push_subscription import PushSubscription
from celestscope_backend.models.user import EmailNotificationFrequency
from celestscope_backend.services.notification_service import (
    NotificationService,
    NotificationServiceError,
)
from celestscope_backend.utils.email import DeliveryStatus


@pytest.fixture
def mock_s3_client() -> MagicMock:
    """Create a mock S3 client."""
    mock_client = MagicMock()
    mock_client.generate_presigned_url.return_value = (
        "https://signed-url.example.com/scene.jpg"
    )
    return mock_client


@pytest.fixture
def notification_service(mock_s3_client: MagicMock) -> NotificationService:
    """Create a notification service with mocked S3 client."""
    return NotificationService(s3_client=mock_s3_client, storage_bucket="test-bucket")


def test_generate_signed_scene_url(
    notification_service: NotificationService, db_session: Session
) -> None:
    """Test generating a signed URL for a scene."""
    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_signed_url",
        monitoring_aoi_id=uuid.uuid4(),
        url="s3://test-bucket/scenes/test-scene.jpg",
    )

    signed_url = notification_service.generate_signed_scene_url(scene)

    assert signed_url is not None
    assert signed_url.startswith("https://")
    notification_service.s3_client.generate_presigned_url.assert_called_once_with(
        "get_object",
        Params={"Bucket": "test-bucket", "Key": "scenes/test-scene.jpg"},
        ExpiresIn=604800,
    )


def test_generate_signed_scene_url_no_url(
    notification_service: NotificationService,
) -> None:
    """Test generating a signed URL for a scene without URL."""
    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_no_url",
        monitoring_aoi_id=uuid.uuid4(),
    )

    signed_url = notification_service.generate_signed_scene_url(scene)

    assert signed_url is None


def test_generate_signed_scene_url_invalid_url(
    notification_service: NotificationService,
) -> None:
    """Test generating a signed URL with invalid URL format."""
    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_invalid_url",
        monitoring_aoi_id=uuid.uuid4(),
        url="https://example.com/scene.jpg",
    )

    with pytest.raises(NotificationServiceError, match="Unsupported URL format"):
        notification_service.generate_signed_scene_url(scene)


def test_generate_signed_scene_url_s3_error(
    notification_service: NotificationService,
) -> None:
    """Test generating a signed URL when S3 client raises an error."""
    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_s3_error",
        monitoring_aoi_id=uuid.uuid4(),
        url="s3://test-bucket/scenes/test-scene.jpg",
    )

    notification_service.s3_client.generate_presigned_url.side_effect = ClientError(
        {"Error": {"Code": "NoSuchKey", "Message": "Key not found"}}, "GetObject"
    )

    with pytest.raises(NotificationServiceError, match="Failed to generate signed URL"):
        notification_service.generate_signed_scene_url(scene)


def test_schedule_ai_alert_notification(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
) -> None:
    """Test creating an alert notification."""
    notification = notification_service.schedule_ai_alert_notification(
        db_session, test_interpretation
    )

    assert notification is not None
    assert notification.interpretation_id == test_interpretation.id
    assert notification.scene_id == test_interpretation.scene_id
    assert notification.email_delivery_status == DeliveryStatus.PENDING
    assert notification.scheduled_send_at is not None
    assert notification.email_sent_at is None


def test_schedule_ai_alert_notification_no_alert(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test sending notification for interpretation without alert."""
    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
    )
    db_session.add(monitoring)

    monitoring_aoi = MonitoringAOI(
        id=uuid.uuid4(),
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
    )
    db_session.add(monitoring_aoi)

    image = Image(
        id=uuid.uuid4(),
        product_id="test-product",
        acquisition_datetime=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)

    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_no_alert",
        monitoring_aoi_id=monitoring_aoi.id,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)

    interpretation = Interpretation(
        id=uuid.uuid4(),
        scene_id=scene.id,
        interpretation_text="No snow detected",
        alert_triggered=False,
        model_name="claude-sonnet-4-5",
        prompt_version="v1",
    )
    db_session.add(interpretation)
    db_session.commit()

    with pytest.raises(NotificationServiceError, match="did not trigger an alert"):
        notification_service.schedule_ai_alert_notification(db_session, interpretation)


def test_schedule_ai_alert_notification_sets_scheduled_send_at(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that notification gets scheduled_send_at for IMMEDIATE frequency users."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)

    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
    )
    db_session.add(monitoring)

    monitoring_aoi = MonitoringAOI(
        id=uuid.uuid4(),
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
    )
    db_session.add(monitoring_aoi)

    image = Image(
        id=uuid.uuid4(),
        product_id="test-product",
        acquisition_datetime=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)

    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_scheduled",
        monitoring_aoi_id=monitoring_aoi.id,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)

    interpretation = Interpretation(
        id=uuid.uuid4(),
        scene_id=scene.id,
        interpretation_text="Snow detected",
        alert_triggered=True,
        model_name="claude-sonnet-4-5",
        prompt_version="v1",
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    notification = notification_service.schedule_ai_alert_notification(
        db_session, interpretation
    )

    assert notification is not None
    assert notification.email_delivery_status == DeliveryStatus.PENDING
    assert notification.scheduled_send_at is not None
    assert notification.scheduled_send_at > datetime.now(UTC)
    assert notification.scheduled_send_at < datetime.now(UTC) + timedelta(minutes=10)
    assert notification.email_sent_at is None


def test_send_monitoring_confirmation(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test sending a monitoring confirmation email."""
    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Monitoring",
        description="Test description",
        monitoring_type=MonitoringType.SNOW_DETECTION,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    with patch(
        "celestscope_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.SENT
        notification_service.send_monitoring_confirmation(monitoring, test_user)

    mock_send.assert_called_once()
    call_kwargs = mock_send.call_args.kwargs
    assert call_kwargs["email_to"] == test_user.email
    assert "Test Monitoring" in call_kwargs["subject"]
    assert "Test Monitoring" in call_kwargs["html_content"]
    assert "Snow Detection" in call_kwargs["html_content"]


def test_send_monitoring_confirmation_email_fails(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test sending monitoring confirmation when email fails."""
    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
    )
    db_session.add(monitoring)
    db_session.commit()

    with patch(
        "celestscope_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.FAILED
        mock_send.side_effect = Exception("SMTP error")
        with pytest.raises(
            NotificationServiceError,
            match="Failed to send monitoring confirmation email",
        ):
            notification_service.send_monitoring_confirmation(monitoring, test_user)


def test_get_last_email_notification_time_no_notifications(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test getting last notification time when user has no notifications."""
    last_time = notification_service.get_last_email_notification_time(
        db_session, test_user
    )
    assert last_time is None


def test_get_last_email_notification_time_with_sent_notification(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
) -> None:
    """Test getting last notification time with a sent notification."""
    sent_time = datetime(2024, 1, 15, 12, 0, tzinfo=UTC)
    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        email_delivery_status=DeliveryStatus.SENT,
        email_sent_at=sent_time,
    )
    db_session.add(notification)
    db_session.commit()

    last_time = notification_service.get_last_email_notification_time(
        db_session, test_user
    )
    assert last_time == sent_time


@pytest.mark.parametrize(
    "email_delivery_status",
    [
        DeliveryStatus.PENDING,
        DeliveryStatus.FAILED,
    ],
)
def test_get_last_email_notification_time_ignores_non_sent(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    email_delivery_status: DeliveryStatus,
) -> None:
    """Test that non-sent notifications (pending/failed) are ignored."""
    notification_kwargs = {
        "id": uuid.uuid4(),
        "scene_id": test_interpretation.scene_id,
        "interpretation_id": test_interpretation.id,
        "email_delivery_status": email_delivery_status,
    }

    if email_delivery_status == DeliveryStatus.FAILED:
        notification_kwargs["email_failed_at"] = datetime.now(UTC)
        notification_kwargs["email_failure_reason"] = "SMTP error"

    notification = Notification(**notification_kwargs)
    db_session.add(notification)
    db_session.commit()

    last_time = notification_service.get_last_email_notification_time(
        db_session, test_user
    )
    assert last_time is None


def test_get_last_email_notification_time_returns_latest(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    test_interpretation_alt: Interpretation,
) -> None:
    """Test that the most recent notification time is returned."""
    older_time = datetime(2024, 1, 15, 10, 0, tzinfo=UTC)
    newer_time = datetime(2024, 1, 15, 12, 0, tzinfo=UTC)

    notification1 = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        email_delivery_status=DeliveryStatus.SENT,
        email_sent_at=older_time,
    )
    db_session.add(notification1)

    notification2 = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
        email_delivery_status=DeliveryStatus.SENT,
        email_sent_at=newer_time,
    )
    db_session.add(notification2)
    db_session.commit()

    last_time = notification_service.get_last_email_notification_time(
        db_session, test_user
    )
    assert last_time == newer_time


def test_send_notification_no_scheduled_send_at_for_daily_digest(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that notification has no scheduled_send_at for DAILY_DIGEST users."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)

    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
    )
    db_session.add(monitoring)

    monitoring_aoi = MonitoringAOI(
        id=uuid.uuid4(),
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
    )
    db_session.add(monitoring_aoi)

    image = Image(
        id=uuid.uuid4(),
        product_id="test-product",
        acquisition_datetime=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)

    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_daily",
        monitoring_aoi_id=monitoring_aoi.id,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)

    interpretation = Interpretation(
        id=uuid.uuid4(),
        scene_id=scene.id,
        interpretation_text="Snow detected",
        alert_triggered=True,
        model_name="claude-sonnet-4-5",
        prompt_version="v1",
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    notification = notification_service.schedule_ai_alert_notification(
        db_session, interpretation
    )

    assert notification is not None
    assert notification.email_delivery_status == DeliveryStatus.PENDING
    assert notification.scheduled_send_at is None


def test_schedule_image_notification_creates_notification(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that schedule_image_notification creates a scheduled notification for non-AI monitoring."""
    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Image Monitoring",
        monitoring_type=MonitoringType.IMAGE_ONLY,
    )
    db_session.add(monitoring)

    monitoring_aoi = MonitoringAOI(
        id=uuid.uuid4(),
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
    )
    db_session.add(monitoring_aoi)

    image = Image(
        id=uuid.uuid4(),
        product_id="test-product",
        acquisition_datetime=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)

    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_image_notif",
        monitoring_aoi_id=monitoring_aoi.id,
        url="s3://test-bucket/scenes/test-scene.jpg",
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    notification = notification_service.schedule_image_notification(db_session, scene)

    assert notification is not None
    assert notification.scene_id == scene.id
    assert notification.interpretation_id is not None
    assert notification.email_delivery_status == DeliveryStatus.PENDING
    assert notification.scheduled_send_at is not None

    interpretation = db_session.get(Interpretation, notification.interpretation_id)
    assert interpretation is not None
    assert interpretation.is_image_notification == True
    assert interpretation.model_name is None
    assert interpretation.prompt_version is None
    assert interpretation.alert_triggered == True


def test_schedule_image_notification_respects_disabled_emails(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that schedule_image_notification creates PENDING notification without scheduled_send_at when emails disabled."""
    test_user.email_notifications_enabled = False
    db_session.add(test_user)

    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Image Monitoring",
        monitoring_type=MonitoringType.IMAGE_ONLY,
    )
    db_session.add(monitoring)

    monitoring_aoi = MonitoringAOI(
        id=uuid.uuid4(),
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
    )
    db_session.add(monitoring_aoi)

    image = Image(
        id=uuid.uuid4(),
        product_id="test-product",
        acquisition_datetime=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)

    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test_datatake_disabled_email",
        monitoring_aoi_id=monitoring_aoi.id,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    notification = notification_service.schedule_image_notification(db_session, scene)

    assert notification is not None
    assert notification.scene_id == scene.id
    assert notification.interpretation_id is not None
    assert notification.email_delivery_status == DeliveryStatus.PENDING
    assert notification.scheduled_send_at is None

    interpretation = db_session.get(Interpretation, notification.interpretation_id)
    assert interpretation is not None
    assert interpretation.is_image_notification == True


def test_notification_has_scene_id_and_interpretation_id_for_ai(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that AI notifications have both scene_id and interpretation_id."""
    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test AI Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
    )
    db_session.add(monitoring)

    monitoring_aoi = MonitoringAOI(
        id=uuid.uuid4(),
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
    )
    db_session.add(monitoring_aoi)

    image = Image(
        id=uuid.uuid4(),
        product_id="test-product",
        acquisition_datetime=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)

    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test-datatake-ai-notification",
        monitoring_aoi_id=monitoring_aoi.id,
        url="s3://test-bucket/scenes/test-scene.jpg",
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)

    interpretation = Interpretation(
        id=uuid.uuid4(),
        scene_id=scene.id,
        interpretation_text="Snow detected",
        alert_triggered=True,
        model_name="claude-sonnet-4-5",
        prompt_version="v1",
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    notification = notification_service.schedule_ai_alert_notification(
        db_session, interpretation
    )

    assert notification.scene_id == scene.id
    assert notification.interpretation_id == interpretation.id


def test_notification_has_scene_id_and_image_interpretation_for_image_only(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that IMAGE_ONLY notifications have scene_id and interpretation_id with is_image_notification=True."""
    monitoring = Monitoring(
        id=uuid.uuid4(),
        user_id=test_user.id,
        name="Test Image Monitoring",
        monitoring_type=MonitoringType.IMAGE_ONLY,
    )
    db_session.add(monitoring)

    monitoring_aoi = MonitoringAOI(
        id=uuid.uuid4(),
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
    )
    db_session.add(monitoring_aoi)

    image = Image(
        id=uuid.uuid4(),
        product_id="test-product",
        acquisition_datetime=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
        geometry="POLYGON((0 0, 0 1, 1 1, 1 0, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)

    scene = Scene(
        id=uuid.uuid4(),
        datatake_id="test-datatake-image-only",
        monitoring_aoi_id=monitoring_aoi.id,
        url="s3://test-bucket/scenes/test-scene.jpg",
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    notification = notification_service.schedule_image_notification(db_session, scene)

    assert notification.scene_id == scene.id
    assert notification.interpretation_id is not None

    interpretation = db_session.get(Interpretation, notification.interpretation_id)
    assert interpretation is not None
    assert interpretation.is_image_notification == True
    assert interpretation.model_name is None
    assert interpretation.prompt_version is None


def test_monitoring_email_settings_override_user_settings(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that monitoring-specific email settings override user settings."""
    test_user.email_notifications_enabled = True
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_monitoring.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_monitoring)

    assert test_monitoring.get_effective_email_notifications_enabled() == False


def test_monitoring_email_settings_fallback_to_user_settings(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that monitoring falls back to user settings when monitoring settings are None."""
    test_user.email_notifications_enabled = True
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_monitoring.email_notifications_enabled = None
    test_monitoring.email_notification_frequency = None
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_monitoring)

    assert test_monitoring.get_effective_email_notifications_enabled() == True
    assert (
        test_monitoring.get_effective_email_notification_frequency()
        == EmailNotificationFrequency.DAILY_DIGEST
    )


def test_monitoring_email_disabled_when_user_disabled(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that monitoring email is disabled when user email is disabled, even if monitoring setting is True."""
    test_user.email_notifications_enabled = False
    test_monitoring.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_monitoring)

    assert test_monitoring.get_effective_email_notifications_enabled() is False


def test_monitoring_email_notification_frequency_override(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that monitoring-specific notification frequency overrides user setting."""
    test_user.email_notifications_enabled = True
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_monitoring.email_notifications_enabled = True
    test_monitoring.email_notification_frequency = (
        EmailNotificationFrequency.WEEKLY_DIGEST
    )
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_monitoring)

    assert (
        test_monitoring.get_effective_email_notification_frequency()
        == EmailNotificationFrequency.WEEKLY_DIGEST
    )


def test_send_notification_with_monitoring_email_disabled(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that notification is created as PENDING when monitoring email is disabled."""
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_interpretation)

    notification = notification_service.schedule_ai_alert_notification(
        db_session, test_interpretation
    )

    assert notification.email_delivery_status == DeliveryStatus.PENDING
    assert notification.email_sent_at is None


def test_get_pending_unscheduled_email_notifications_filters_by_monitoring_settings(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that _get_pending_unscheduled_email_notifications filters out notifications from monitorings with disabled emails."""
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.add(test_monitoring)

    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        email_delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()

    pending = notification_service.get_pending_unscheduled_email_notifications(
        db_session, test_user
    )
    assert len(pending) == 0


def test_get_pending_unscheduled_email_notifications_includes_enabled_monitorings(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that _get_pending_unscheduled_email_notifications includes notifications from monitorings with enabled emails."""
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.add(test_monitoring)

    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        email_delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()

    pending = notification_service.get_pending_unscheduled_email_notifications(
        db_session, test_user
    )
    assert len(pending) == 1
    assert pending[0].id == notification.id


def test_get_last_email_notification_time_filters_by_frequency(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_monitoring_alt: Monitoring,
    test_interpretation: Interpretation,
    test_interpretation_alt: Interpretation,
) -> None:
    """Test that get_last_email_notification_time filters by frequency when specified."""
    daily_sent_time = datetime(2024, 1, 15, 12, 0, tzinfo=UTC)
    weekly_sent_time = datetime(2024, 1, 10, 12, 0, tzinfo=UTC)

    test_monitoring.email_notification_frequency = (
        EmailNotificationFrequency.DAILY_DIGEST
    )
    test_monitoring_alt.email_notification_frequency = (
        EmailNotificationFrequency.WEEKLY_DIGEST
    )
    db_session.add(test_monitoring)
    db_session.add(test_monitoring_alt)

    daily_notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        email_delivery_status=DeliveryStatus.SENT,
        email_sent_at=daily_sent_time,
    )
    db_session.add(daily_notification)

    weekly_notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
        email_delivery_status=DeliveryStatus.SENT,
        email_sent_at=weekly_sent_time,
    )
    db_session.add(weekly_notification)
    db_session.commit()

    last_daily = notification_service.get_last_email_notification_time(
        db_session, test_user, frequency=EmailNotificationFrequency.DAILY_DIGEST
    )
    assert last_daily == daily_sent_time

    last_weekly = notification_service.get_last_email_notification_time(
        db_session, test_user, frequency=EmailNotificationFrequency.WEEKLY_DIGEST
    )
    assert last_weekly == weekly_sent_time

    last_any = notification_service.get_last_email_notification_time(
        db_session, test_user
    )
    assert last_any == daily_sent_time


def test_get_last_email_notification_time_uses_user_frequency_when_monitoring_is_none(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test frequency filter works when monitoring has None frequency (falls back to user)."""
    sent_time = datetime(2024, 1, 15, 12, 0, tzinfo=UTC)

    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_monitoring.email_notification_frequency = None
    db_session.add(test_user)
    db_session.add(test_monitoring)

    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        email_delivery_status=DeliveryStatus.SENT,
        email_sent_at=sent_time,
    )
    db_session.add(notification)
    db_session.commit()

    last_daily = notification_service.get_last_email_notification_time(
        db_session, test_user, frequency=EmailNotificationFrequency.DAILY_DIGEST
    )
    assert last_daily == sent_time

    last_weekly = notification_service.get_last_email_notification_time(
        db_session, test_user, frequency=EmailNotificationFrequency.WEEKLY_DIGEST
    )
    assert last_weekly is None


def test_send_push_notification_success(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
) -> None:
    """Test sending a push notification successfully."""
    # Setup subscription
    subscription = PushSubscription(
        user_id=test_user.id,
        endpoint="https://fcm.fakeapis.com/fcm/send/test-endpoint",
        p256dh="test-key",
        auth="test-auth",
    )
    db_session.add(subscription)
    db_session.commit()

    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
    )
    db_session.add(notification)
    db_session.commit()

    with (
        patch(
            "celestscope_backend.services.notification_service.webpush"
        ) as mock_webpush,
        patch(
            "celestscope_backend.services.notification_service.settings"
        ) as mock_settings,
    ):
        mock_settings.VAPID_PRIVATE_KEY = "test-private-key"
        mock_settings.VAPID_CLAIM_EMAIL = "test@example.com"

        notification_service._send_push_notification(db_session, notification)

        mock_webpush.assert_called_once()
        call_kwargs = mock_webpush.call_args.kwargs
        assert call_kwargs["subscription_info"]["endpoint"] == subscription.endpoint
        assert call_kwargs["vapid_private_key"] == "test-private-key"

        # Verify payload structure
        payload = json.loads(call_kwargs["data"])
        assert (
            payload["data"]["url"]
            == f"/dashboard/scenes/{test_interpretation.scene_id}"
        )
        assert payload["data"]["notification_id"] == str(notification.id)

        db_session.refresh(notification)
        assert notification.push_delivery_status == DeliveryStatus.SENT
        assert notification.push_sent_at is not None


def test_send_push_notification_no_subscriptions(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
) -> None:
    """Test sending push notification when user has no subscriptions."""
    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
    )
    db_session.add(notification)
    db_session.commit()

    with (
        patch(
            "celestscope_backend.services.notification_service.webpush"
        ) as mock_webpush,
        patch(
            "celestscope_backend.services.notification_service.settings"
        ) as mock_settings,
    ):
        mock_settings.VAPID_PRIVATE_KEY = "test-private-key"
        mock_settings.VAPID_CLAIM_EMAIL = "test@example.com"

        notification_service._send_push_notification(db_session, notification)

        mock_webpush.assert_not_called()

        db_session.refresh(notification)
        assert notification.push_delivery_status == DeliveryStatus.FAILED
        assert "No push subscriptions found" in notification.push_failure_reason


def test_send_push_notification_failure(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
) -> None:
    """Test sending push notification when webpush fails."""
    subscription = PushSubscription(
        user_id=test_user.id,
        endpoint="https://fcm.fakeapis.com/fcm/send/test-endpoint-fail",
        p256dh="test-key",
        auth="test-auth",
    )
    db_session.add(subscription)
    db_session.commit()

    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
    )
    db_session.add(notification)
    db_session.commit()

    with patch(
        "celestscope_backend.services.notification_service.webpush"
    ) as mock_webpush:
        mock_webpush.side_effect = Exception("Push failed")
        with patch(
            "celestscope_backend.services.notification_service.settings"
        ) as mock_settings:
            mock_settings.VAPID_PRIVATE_KEY = "test-private-key"
            mock_settings.VAPID_CLAIM_EMAIL = "test@example.com"

            notification_service._send_push_notification(db_session, notification)

            mock_webpush.assert_called_once()

            db_session.refresh(notification)
            assert notification.push_delivery_status == DeliveryStatus.FAILED
            assert (
                "Failed to send to any subscription" in notification.push_failure_reason
            )
