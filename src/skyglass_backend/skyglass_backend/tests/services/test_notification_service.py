"""Tests for notification service."""

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from sqlmodel import Session

from skyglass_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    SceneImage,
    User,
)
from skyglass_backend.models.monitoring import MonitoringType
from skyglass_backend.models.user import NotificationFrequency
from skyglass_backend.services.notification_service import (
    NotificationService,
    NotificationServiceError,
)
from skyglass_backend.utils.email import DeliveryStatus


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

    with pytest.raises(NotificationServiceError, match="Unsupported scene URL format"):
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


def test_send_ai_alert_notification(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
) -> None:
    """Test sending an alert notification."""
    with patch(
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.SENT
        notification = notification_service.send_ai_alert_notification(
            db_session, test_interpretation
        )

    assert notification is not None
    assert notification.interpretation_id == test_interpretation.id
    assert notification.delivery_status == DeliveryStatus.SENT
    assert notification.sent_at is not None
    assert notification.failed_at is None

    mock_send.assert_called_once()
    call_kwargs = mock_send.call_args.kwargs
    assert call_kwargs["email_to"] == test_user.email
    assert "Test Monitoring" in call_kwargs["subject"]


def test_send_ai_alert_notification_no_alert(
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
        notification_service.send_ai_alert_notification(db_session, interpretation)


def test_send_ai_alert_notification_email_fails(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test sending notification when email sending fails."""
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
        datatake_id="test_datatake_email_fails",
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

    with patch(
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.FAILED
        mock_send.side_effect = Exception("SMTP connection failed")
        with pytest.raises(
            NotificationServiceError,
            match="Failed to send notification email for interpretation",
        ):
            notification_service.send_ai_alert_notification(db_session, interpretation)

    notification = (
        db_session.query(Notification)
        .filter_by(interpretation_id=interpretation.id)
        .first()
    )
    assert notification is not None
    assert notification.delivery_status == DeliveryStatus.FAILED
    assert notification.failed_at is not None
    assert "SMTP connection failed" in notification.failure_reason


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
        "skyglass_backend.services.notification_service.send_email"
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
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.FAILED
        mock_send.side_effect = Exception("SMTP error")
        with pytest.raises(
            NotificationServiceError,
            match="Failed to send monitoring confirmation email",
        ):
            notification_service.send_monitoring_confirmation(monitoring, test_user)


def test_get_last_notification_time_no_notifications(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test getting last notification time when user has no notifications."""
    last_time = notification_service.get_last_notification_time(db_session, test_user)
    assert last_time is None


def test_get_last_notification_time_with_sent_notification(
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
        delivery_status=DeliveryStatus.SENT,
        sent_at=sent_time,
    )
    db_session.add(notification)
    db_session.commit()

    last_time = notification_service.get_last_notification_time(db_session, test_user)
    assert last_time == sent_time


@pytest.mark.parametrize(
    "delivery_status",
    [
        DeliveryStatus.PENDING,
        DeliveryStatus.FAILED,
    ],
)
def test_get_last_notification_time_ignores_non_sent(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    delivery_status: DeliveryStatus,
) -> None:
    """Test that non-sent notifications (pending/failed) are ignored."""
    notification_kwargs = {
        "id": uuid.uuid4(),
        "scene_id": test_interpretation.scene_id,
        "interpretation_id": test_interpretation.id,
        "delivery_status": delivery_status,
    }

    if delivery_status == DeliveryStatus.FAILED:
        notification_kwargs["failed_at"] = datetime.now(UTC)
        notification_kwargs["failure_reason"] = "SMTP error"

    notification = Notification(**notification_kwargs)
    db_session.add(notification)
    db_session.commit()

    last_time = notification_service.get_last_notification_time(db_session, test_user)
    assert last_time is None


def test_get_last_notification_time_returns_latest(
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
        delivery_status=DeliveryStatus.SENT,
        sent_at=older_time,
    )
    db_session.add(notification1)

    notification2 = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
        delivery_status=DeliveryStatus.SENT,
        sent_at=newer_time,
    )
    db_session.add(notification2)
    db_session.commit()

    last_time = notification_service.get_last_notification_time(db_session, test_user)
    assert last_time == newer_time


def test_should_send_immediately_email_disabled(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that notification is not sent when email is disabled."""
    test_user.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.commit()

    should_send = notification_service._should_send_immediately(
        db_session, test_monitoring
    )
    assert should_send == False


@pytest.mark.parametrize(
    "frequency",
    [
        NotificationFrequency.DAILY_DIGEST,
        NotificationFrequency.WEEKLY_DIGEST,
    ],
)
def test_should_send_immediately_not_immediate_frequency(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    frequency: NotificationFrequency,
) -> None:
    """Test that notification is not sent for non-immediate frequency."""
    test_user.notification_frequency = frequency
    db_session.add(test_user)
    db_session.commit()

    should_send = notification_service._should_send_immediately(
        db_session, test_monitoring
    )
    assert should_send == False


def test_should_send_immediately_no_previous_notifications(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that notification is sent when there are no previous notifications."""
    test_user.email_notifications_enabled = True
    test_user.notification_frequency = NotificationFrequency.IMMEDIATE
    db_session.add(test_user)
    db_session.commit()

    should_send = notification_service._should_send_immediately(
        db_session, test_monitoring
    )
    assert should_send == True


def test_should_send_immediately_rate_limit_cleared(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that notification is sent when rate limit window has passed."""
    test_user.email_notifications_enabled = True
    test_user.notification_frequency = NotificationFrequency.IMMEDIATE
    db_session.add(test_user)

    old_time = datetime.now(UTC) - timedelta(minutes=20)
    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        delivery_status=DeliveryStatus.SENT,
        sent_at=old_time,
    )
    db_session.add(notification)
    db_session.commit()

    should_send = notification_service._should_send_immediately(
        db_session, test_monitoring
    )
    assert should_send == True


def test_should_send_immediately_rate_limited(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that notification is not sent when within rate limit window."""
    test_user.email_notifications_enabled = True
    test_user.notification_frequency = NotificationFrequency.IMMEDIATE
    db_session.add(test_user)

    recent_time = datetime.now(UTC) - timedelta(minutes=5)
    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        delivery_status=DeliveryStatus.SENT,
        sent_at=recent_time,
    )
    db_session.add(notification)
    db_session.commit()

    should_send = notification_service._should_send_immediately(
        db_session, test_monitoring
    )
    assert should_send is False


def test_send_image_notification_creates_notification(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that send_image_notification creates a notification for non-AI monitoring."""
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

    with patch(
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.SENT
        notification = notification_service.send_image_notification(db_session, scene)

    assert notification is not None
    assert notification.scene_id == scene.id
    assert notification.interpretation_id is None
    assert notification.delivery_status == DeliveryStatus.SENT
    assert notification.sent_at is not None


def test_send_image_notification_respects_disabled_emails(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that send_image_notification creates PENDING notification when emails disabled."""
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

    with patch(
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        notification = notification_service.send_image_notification(db_session, scene)

    mock_send.assert_not_called()
    assert notification is not None
    assert notification.scene_id == scene.id
    assert notification.interpretation_id is None
    assert notification.delivery_status == DeliveryStatus.PENDING


def test_send_image_notification_email_fails(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test send_image_notification when email sending fails."""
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
        datatake_id="test-datatake-error-logging",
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

    with patch(
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.side_effect = Exception("SMTP error")
        with pytest.raises(
            NotificationServiceError,
            match="Failed to send notification email for scene",
        ):
            notification_service.send_image_notification(db_session, scene)

    notification = db_session.query(Notification).filter_by(scene_id=scene.id).first()
    assert notification is not None
    assert notification.delivery_status == DeliveryStatus.FAILED
    assert notification.failed_at is not None
    assert "SMTP error" in notification.failure_reason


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

    with patch(
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.SENT
        notification = notification_service.send_ai_alert_notification(
            db_session, interpretation
        )

    assert notification.scene_id == scene.id
    assert notification.interpretation_id == interpretation.id


def test_notification_has_only_scene_id_for_image_only(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that IMAGE_ONLY notifications have scene_id but no interpretation_id."""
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

    with patch(
        "skyglass_backend.services.notification_service.send_email"
    ) as mock_send:
        mock_send.return_value = DeliveryStatus.SENT
        notification = notification_service.send_image_notification(db_session, scene)

    assert notification.scene_id == scene.id
    assert notification.interpretation_id is None


def test_monitoring_email_settings_override_user_settings(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that monitoring-specific email settings override user settings."""
    test_user.email_notifications_enabled = True
    test_user.notification_frequency = NotificationFrequency.IMMEDIATE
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
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_monitoring.email_notifications_enabled = None
    test_monitoring.notification_frequency = None
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_monitoring)

    assert test_monitoring.get_effective_email_notifications_enabled() == True
    assert (
        test_monitoring.get_effective_notification_frequency()
        == NotificationFrequency.DAILY_DIGEST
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


def test_monitoring_notification_frequency_override(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that monitoring-specific notification frequency overrides user setting."""
    test_user.email_notifications_enabled = True
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_monitoring.email_notifications_enabled = True
    test_monitoring.notification_frequency = NotificationFrequency.WEEKLY_DIGEST
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_monitoring)

    assert (
        test_monitoring.get_effective_notification_frequency()
        == NotificationFrequency.WEEKLY_DIGEST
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

    notification = notification_service.send_ai_alert_notification(
        db_session, test_interpretation
    )

    assert notification.delivery_status == DeliveryStatus.PENDING
    assert notification.sent_at is None


def test_get_pending_notifications_filters_by_monitoring_settings(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that _get_pending_notifications filters out notifications from monitorings with disabled emails."""
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.add(test_monitoring)

    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()

    pending = notification_service.get_pending_notifications(db_session, test_user)
    assert len(pending) == 0


def test_get_pending_notifications_includes_enabled_monitorings(
    notification_service: NotificationService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that _get_pending_notifications includes notifications from monitorings with enabled emails."""
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.add(test_monitoring)

    notification = Notification(
        id=uuid.uuid4(),
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
        delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()

    pending = notification_service.get_pending_notifications(db_session, test_user)
    assert len(pending) == 1
    assert pending[0].id == notification.id
