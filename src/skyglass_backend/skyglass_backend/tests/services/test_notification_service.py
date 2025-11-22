"""Tests for notification service."""

import uuid
from datetime import UTC, datetime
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
    User,
)
from skyglass_backend.models.monitoring import MonitoringType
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
        image_id=uuid.uuid4(),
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
        image_id=uuid.uuid4(),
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
        image_id=uuid.uuid4(),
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
        image_id=uuid.uuid4(),
        monitoring_aoi_id=uuid.uuid4(),
        url="s3://test-bucket/scenes/test-scene.jpg",
    )

    notification_service.s3_client.generate_presigned_url.side_effect = ClientError(
        {"Error": {"Code": "NoSuchKey", "Message": "Key not found"}}, "GetObject"
    )

    with pytest.raises(NotificationServiceError, match="Failed to generate signed URL"):
        notification_service.generate_signed_scene_url(scene)


def test_send_alert_notification(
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
        notification = notification_service.send_alert_notification(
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


def test_send_alert_notification_no_alert(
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
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        processed=True,
    )
    db_session.add(scene)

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
        notification_service.send_alert_notification(db_session, interpretation)


def test_send_alert_notification_email_fails(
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
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        processed=True,
    )
    db_session.add(scene)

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
            NotificationServiceError, match="Failed to send alert email"
        ):
            notification_service.send_alert_notification(db_session, interpretation)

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
