"""Tests for the scheduled notification job service."""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

import pytest
from sqlmodel import Session

from celestscope_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Notification,
    Scene,
    User,
)
from celestscope_backend.models.notification import NotificationCreate
from celestscope_backend.models.scene_image import SceneImage
from celestscope_backend.models.user import EmailNotificationFrequency
from celestscope_backend.services import NotificationService
from celestscope_backend.services.scheduled_notification_job import (
    ScheduledNotificationJobService,
)
from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY
from celestscope_backend.utils.email import DeliveryStatus


@pytest.fixture
def scheduled_job_service() -> ScheduledNotificationJobService:
    """Create a scheduled notification job service with mocked dependencies."""
    storage_service = Mock()
    storage_service.try_generate_signed_scene_url = Mock(
        return_value="https://example.com/signed-url"
    )
    notification_service = NotificationService(storage_service=storage_service)

    return ScheduledNotificationJobService(notification_service=notification_service)


@pytest.fixture
def mock_get_engine(db_session: Session):
    """Mock get_engine to return the test database engine."""
    with patch(
        "celestscope_backend.services.scheduled_notification_job.get_engine"
    ) as mock:
        mock.return_value = db_session.get_bind()
        yield mock


def test_run_no_ready_notifications(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    mock_get_engine: Session,
):
    """Test that job completes successfully when no notifications are ready."""
    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_digest.assert_not_called()
    scheduled_job_service.notification_service.send_email_notification.assert_not_called()


def test_run_sends_single_notification(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that a single ready notification is sent as single email."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    notification.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_called_once()
    scheduled_job_service.notification_service.send_email_digest.assert_not_called()


def test_run_sends_digest_for_multiple(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that multiple ready notifications are sent as digest."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    for _ in range(3):
        notification_create = NotificationCreate(
            scene_id=test_interpretation.scene_id,
            interpretation_id=test_interpretation.id,
        )
        notification = Notification.model_validate(notification_create)
        notification.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
        db_session.add(notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_not_called()
    scheduled_job_service.notification_service.send_email_digest.assert_called_once()
    call_args = scheduled_job_service.notification_service.send_email_digest.call_args
    assert len(call_args.args[2]) == 3


def test_run_respects_rate_limit(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that rate-limited users are skipped."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    sent_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    sent_notification = Notification.model_validate(sent_notification_create)
    sent_notification.email_delivery_status = DeliveryStatus.SENT
    sent_notification.email_sent_at = datetime.now(UTC) - timedelta(minutes=5)
    db_session.add(sent_notification)
    db_session.commit()

    pending_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    pending_notification = Notification.model_validate(pending_notification_create)
    pending_notification.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(pending_notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_not_called()
    scheduled_job_service.notification_service.send_email_digest.assert_not_called()


def test_run_sends_after_rate_limit_clears(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that notifications are sent after rate limit window passes."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.email_delivery_status = DeliveryStatus.SENT
    old_notification.email_sent_at = datetime.now(UTC) - timedelta(minutes=20)
    db_session.add(old_notification)
    db_session.commit()

    pending_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    pending_notification = Notification.model_validate(pending_notification_create)
    pending_notification.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(pending_notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_called_once()


def test_run_ignores_future_scheduled(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that notifications with future scheduled_send_at are not processed."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    notification.scheduled_send_at = datetime.now(UTC) + timedelta(minutes=5)
    db_session.add(notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_not_called()
    scheduled_job_service.notification_service.send_email_digest.assert_not_called()


def test_run_filters_disabled_email_users(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that users with email disabled are skipped."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    notification.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_not_called()
    scheduled_job_service.notification_service.send_email_digest.assert_not_called()


def test_run_ignores_notifications_without_scheduled_send_at(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that notifications without scheduled_send_at are ignored (digest users)."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_not_called()
    scheduled_job_service.notification_service.send_email_digest.assert_not_called()


def test_run_handles_error_per_user(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that one user's failure doesn't prevent other users from receiving notifications."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)

    user2 = User(
        email="scheduled-job-user2@example.com",
        hashed_password="hashed",
        email_notification_frequency=EmailNotificationFrequency.IMMEDIATE,
        email_notifications_enabled=True,
    )
    db_session.add(user2)
    db_session.commit()

    monitoring2 = Monitoring(
        name="Test Monitoring 2",
        user_id=user2.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        monitoring_definition="Detect changes in the area",
        active=True,
    )
    db_session.add(monitoring2)
    db_session.commit()

    aoi2 = MonitoringAOI(
        monitoring_id=monitoring2.id,
        name="Test AOI 2",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi2)
    db_session.commit()

    image2 = Image(
        product_id="test-image-2",
        url="https://example.com/test-2.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )
    db_session.add(image2)
    db_session.commit()

    scene2 = Scene(
        datatake_id="test-datatake-scheduled-2",
        monitoring_aoi_id=aoi2.id,
        processed=True,
    )
    db_session.add(scene2)
    db_session.flush()
    scene_image2 = SceneImage(scene_id=scene2.id, image_id=image2.id)
    db_session.add(scene_image2)
    db_session.commit()

    interp2 = Interpretation(
        scene_id=scene2.id,
        model_name="gpt-4o",
        prompt_version="v0.22",
        interpretation_text="Test interpretation for user 2",
        alert_triggered=True,
        confidence=0.95,
    )
    db_session.add(interp2)
    db_session.commit()

    notification1_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification1 = Notification.model_validate(notification1_create)
    notification1.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(notification1)

    notification2_create = NotificationCreate(
        scene_id=interp2.scene_id, interpretation_id=interp2.id
    )
    notification2 = Notification.model_validate(notification2_create)
    notification2.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(notification2)
    db_session.commit()

    call_count = 0

    def mock_send_single(session, notification):
        nonlocal call_count
        call_count += 1
        if notification.scene.monitoring_aoi.monitoring.user_id == test_user.id:
            raise Exception("Email failed for user 1")

    scheduled_job_service.notification_service.send_email_notification = (
        mock_send_single
    )

    scheduled_job_service.run(db_session)

    assert call_count == 2


def test_batches_notifications(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that all pending notifications are sent together."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    now = datetime.now(UTC)
    for i in range(10):
        notification_create = NotificationCreate(
            scene_id=test_interpretation.scene_id,
            interpretation_id=test_interpretation.id,
        )
        notification = Notification.model_validate(notification_create)
        notification.scheduled_send_at = now - timedelta(minutes=5 - i)
        db_session.add(notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_not_called()
    scheduled_job_service.notification_service.send_email_digest.assert_called_once()
    call_args = scheduled_job_service.notification_service.send_email_digest.call_args
    assert call_args.args[1] == test_user
    assert len(call_args.args[2]) == 10


def test_run_filters_monitoring_disabled_email(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that notifications from monitorings with disabled email are skipped."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    notification.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_not_called()
    scheduled_job_service.notification_service.send_email_digest.assert_not_called()


def test_run_sends_at_exact_rate_limit_boundary(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that notification is sent at exactly the rate limit boundary (15 min)."""
    from celestscope_backend.core.config import settings

    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.email_delivery_status = DeliveryStatus.SENT
    old_notification.email_sent_at = datetime.now(UTC) - timedelta(
        minutes=settings.EMAIL_RATE_LIMIT_MINUTES
    )
    db_session.add(old_notification)
    db_session.commit()

    pending_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    pending_notification = Notification.model_validate(pending_notification_create)
    pending_notification.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(pending_notification)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_called_once()


def test_run_mixed_monitoring_settings(
    scheduled_job_service: ScheduledNotificationJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    test_interpretation_alt: Interpretation,
    test_monitoring: Monitoring,
    test_monitoring_alt: Monitoring,
    mock_get_engine: Session,
):
    """Test that only notifications from email-enabled monitorings are sent."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = True
    test_monitoring_alt.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.add(test_monitoring_alt)
    db_session.commit()

    enabled_notification = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    enabled_notif = Notification.model_validate(enabled_notification)
    enabled_notif.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(enabled_notif)

    disabled_notification = NotificationCreate(
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
    )
    disabled_notif = Notification.model_validate(disabled_notification)
    disabled_notif.scheduled_send_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(disabled_notif)
    db_session.commit()

    scheduled_job_service.notification_service.send_email_digest = Mock()
    scheduled_job_service.notification_service.send_email_notification = Mock()

    scheduled_job_service.run(db_session)

    scheduled_job_service.notification_service.send_email_notification.assert_called_once()
    scheduled_job_service.notification_service.send_email_digest.assert_not_called()
