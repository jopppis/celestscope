"""Tests for the digest job service."""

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
from celestscope_backend.services import DigestJobService, NotificationService
from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY
from celestscope_backend.utils.email import DeliveryStatus


@pytest.fixture
def digest_job_service() -> DigestJobService:
    """Create a digest job service with mocked dependencies."""
    storage_service = Mock()
    storage_service.try_generate_signed_scene_url = Mock(
        return_value="https://example.com/signed-url"
    )
    notification_service = NotificationService(storage_service=storage_service)

    return DigestJobService(notification_service=notification_service)


@pytest.fixture
def mock_get_engine(db_session: Session):
    """Mock get_engine to return the test database engine."""
    with patch("celestscope_backend.services.digest_job.get_engine") as mock:
        mock.return_value = db_session.get_bind()
        yield mock


def test_send_pending_notification_digests_no_pending(
    digest_job_service: DigestJobService,
    db_session: Session,
    mock_get_engine: Session,
):
    """Test that job completes successfully when there are no pending notifications."""
    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)
    digest_job_service.notification_service.send_email_digest.assert_not_called()
    digest_job_service.notification_service.send_email_notification.assert_not_called()


def test_send_pending_notification_digests_daily_timing(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that daily digest is sent after 24 hours since last sent notification."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.commit()

    # Create a previously sent notification 25 hours ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.email_delivery_status = DeliveryStatus.SENT
    old_notification.email_sent_at = datetime.now(UTC) - timedelta(hours=25)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_notification.assert_not_called()
    digest_job_service.notification_service.send_email_digest.assert_called_once()
    call_args = digest_job_service.notification_service.send_email_digest.call_args
    assert call_args.args[1] == test_user
    assert len(call_args.args[2]) == 1


def test_send_pending_notification_digests_daily_timing_not_ready(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that daily digest is NOT sent if less than 24 hours since last sent notification."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.commit()

    # Create a previously sent notification only 1 hour ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.email_delivery_status = DeliveryStatus.SENT
    old_notification.email_sent_at = datetime.now(UTC) - timedelta(hours=1)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_notification.assert_not_called()
    digest_job_service.notification_service.send_email_digest.assert_not_called()


def test_send_pending_notification_digests_daily_first_time_user(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that first-time daily user gets immediate digest."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.commit()

    # No previous sent notifications - first time user gets immediate send
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_digest.assert_called_once()


def test_send_pending_notification_digests_weekly_timing(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that weekly digest is sent after 7 days since last sent notification."""
    test_user.email_notification_frequency = EmailNotificationFrequency.WEEKLY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    # Create a previously sent notification 8 days ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.email_delivery_status = DeliveryStatus.SENT
    old_notification.email_sent_at = datetime.now(UTC) - timedelta(days=8)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_digest.assert_called_once()
    digest_job_service.notification_service.send_email_notification.assert_not_called()


def test_send_pending_notification_digests_weekly_timing_not_ready(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that weekly digest is NOT sent if less than 7 days since last sent notification."""
    test_user.email_notification_frequency = EmailNotificationFrequency.WEEKLY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    # Create a previously sent notification only 3 days ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.email_delivery_status = DeliveryStatus.SENT
    old_notification.email_sent_at = datetime.now(UTC) - timedelta(days=3)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_digest.assert_not_called()
    digest_job_service.notification_service.send_email_notification.assert_not_called()


def test_send_pending_notification_digests_weekly_first_time_user(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that first-time weekly user gets immediate digest."""
    test_user.email_notification_frequency = EmailNotificationFrequency.WEEKLY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    # No previous sent notifications - first time user gets immediate send
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_digest.assert_called_once()


def test_send_pending_notification_digests_skips_immediate_users(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that IMMEDIATE users are NOT processed by DigestJobService."""
    test_user.email_notification_frequency = EmailNotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_digest.assert_not_called()
    digest_job_service.notification_service.send_email_notification.assert_not_called()


def test_send_pending_notification_digests_rate_limit_not_cleared(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that digest is not sent if rate limit has not cleared."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    sent_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    sent_notification = Notification.model_validate(sent_notification_create)
    sent_notification.email_delivery_status = DeliveryStatus.SENT
    sent_notification.email_sent_at = datetime.now(UTC)
    db_session.add(sent_notification)
    db_session.commit()

    pending_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    pending_notification = Notification.model_validate(pending_notification_create)
    db_session.add(pending_notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_notification.assert_not_called()
    digest_job_service.notification_service.send_email_digest.assert_not_called()


def test_send_pending_notification_digests_max_notifications(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that digest is limited to MAX_NOTIFICATIONS_PER_DIGEST notifications."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    # Create notifications with old created_at so they trigger the digest
    old_time = datetime.now(UTC) - timedelta(hours=25)
    for _ in range(60):
        notification_create = NotificationCreate(
            scene_id=test_interpretation.scene_id,
            interpretation_id=test_interpretation.id,
        )
        notification = Notification.model_validate(notification_create)
        notification.created_at = old_time
        db_session.add(notification)

    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_notification.assert_not_called()
    digest_job_service.notification_service.send_email_digest.assert_called_once()
    call_args = digest_job_service.notification_service.send_email_digest.call_args
    assert len(call_args.args[2]) == 50


def test_send_pending_notification_digests_email_disabled(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that users with email_notifications_enabled=False are skipped."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()
    digest_job_service.notification_service.send_email_notification = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_notification.assert_not_called()
    digest_job_service.notification_service.send_email_digest.assert_not_called()


def test_send_pending_notification_digests_error_handling(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that one user's failure doesn't prevent other users from receiving digests."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)

    user2 = User(
        email="user5@example.com",
        hashed_password="hashed",
        email_notification_frequency=EmailNotificationFrequency.DAILY_DIGEST,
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
        datatake_id="test-datatake-digest-2",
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

    # Create notifications with old created_at so they trigger the digest
    old_time = datetime.now(UTC) - timedelta(hours=25)

    notification1_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification1 = Notification.model_validate(notification1_create)
    notification1.created_at = old_time
    db_session.add(notification1)

    notification2_create = NotificationCreate(
        scene_id=interp2.scene_id, interpretation_id=interp2.id
    )
    notification2 = Notification.model_validate(notification2_create)
    notification2.created_at = old_time
    db_session.add(notification2)
    db_session.commit()

    call_count = 0

    def mock_send_digest(session, user, notifications):
        nonlocal call_count
        call_count += 1
        if user.id == test_user.id:
            raise Exception("Email failed for user 1")

    digest_job_service.notification_service.send_email_digest = mock_send_digest

    digest_job_service.run(db_session)

    assert call_count == 2


def test_send_pending_notification_digests_mixed_frequencies(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    test_interpretation_alt: Interpretation,
    test_monitoring: Monitoring,
    test_monitoring_alt: Monitoring,
    mock_get_engine: Session,
):
    """Test that daily digests don't block weekly digests from being sent."""
    test_user.email_notifications_enabled = True
    test_monitoring.email_notification_frequency = (
        EmailNotificationFrequency.DAILY_DIGEST
    )
    test_monitoring_alt.email_notification_frequency = (
        EmailNotificationFrequency.WEEKLY_DIGEST
    )
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.add(test_monitoring_alt)
    db_session.commit()

    # Create sent daily notification 2 days ago
    daily_sent = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    daily_sent_notification = Notification.model_validate(daily_sent)
    daily_sent_notification.email_delivery_status = DeliveryStatus.SENT
    daily_sent_notification.email_sent_at = datetime.now(UTC) - timedelta(days=2)
    db_session.add(daily_sent_notification)

    # Create sent weekly notification 10 days ago
    weekly_sent = NotificationCreate(
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
    )
    weekly_sent_notification = Notification.model_validate(weekly_sent)
    weekly_sent_notification.email_delivery_status = DeliveryStatus.SENT
    weekly_sent_notification.email_sent_at = datetime.now(UTC) - timedelta(days=10)
    db_session.add(weekly_sent_notification)

    # Create pending daily notification
    daily_pending = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    daily_pending_notification = Notification.model_validate(daily_pending)
    db_session.add(daily_pending_notification)

    # Create pending weekly notification
    weekly_pending = NotificationCreate(
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
    )
    weekly_pending_notification = Notification.model_validate(weekly_pending)
    db_session.add(weekly_pending_notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()

    digest_job_service.run(db_session)

    # Both daily and weekly should be ready:
    # - Daily: 2 days since last daily sent (>= 24 hours)
    # - Weekly: 10 days since last weekly sent (>= 7 days)
    digest_job_service.notification_service.send_email_digest.assert_called_once()
    call_args = digest_job_service.notification_service.send_email_digest.call_args
    notifications = call_args.args[2]
    assert len(notifications) == 2


def test_send_pending_notification_digests_weekly_blocked_daily_allowed(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    test_interpretation_alt: Interpretation,
    test_monitoring: Monitoring,
    test_monitoring_alt: Monitoring,
    mock_get_engine: Session,
):
    """Test that weekly digest is not sent if sent recently, but daily is allowed."""
    test_user.email_notifications_enabled = True
    test_monitoring.email_notification_frequency = (
        EmailNotificationFrequency.DAILY_DIGEST
    )
    test_monitoring_alt.email_notification_frequency = (
        EmailNotificationFrequency.WEEKLY_DIGEST
    )
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.add(test_monitoring_alt)
    db_session.commit()

    # Create sent daily notification 2 days ago (ready for next daily)
    daily_sent = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    daily_sent_notification = Notification.model_validate(daily_sent)
    daily_sent_notification.email_delivery_status = DeliveryStatus.SENT
    daily_sent_notification.email_sent_at = datetime.now(UTC) - timedelta(days=2)
    db_session.add(daily_sent_notification)

    # Create sent weekly notification only 3 days ago (NOT ready yet)
    weekly_sent = NotificationCreate(
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
    )
    weekly_sent_notification = Notification.model_validate(weekly_sent)
    weekly_sent_notification.email_delivery_status = DeliveryStatus.SENT
    weekly_sent_notification.email_sent_at = datetime.now(UTC) - timedelta(days=3)
    db_session.add(weekly_sent_notification)

    # Create pending daily notification
    daily_pending = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    daily_pending_notification = Notification.model_validate(daily_pending)
    db_session.add(daily_pending_notification)

    # Create pending weekly notification
    weekly_pending = NotificationCreate(
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
    )
    weekly_pending_notification = Notification.model_validate(weekly_pending)
    db_session.add(weekly_pending_notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()

    digest_job_service.run(db_session)

    # Only daily should be ready (2 days since last daily)
    # Weekly should NOT be ready (only 3 days since last weekly)
    digest_job_service.notification_service.send_email_digest.assert_called_once()
    call_args = digest_job_service.notification_service.send_email_digest.call_args
    notifications = call_args.args[2]
    assert len(notifications) == 1
    assert notifications[0].id == daily_pending_notification.id


def test_send_pending_notification_digests_monitoring_email_disabled(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that notifications from monitorings with disabled email are skipped."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    test_monitoring.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.add(test_monitoring)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_digest.assert_not_called()


def test_send_pending_notification_digests_mixed_monitoring_settings(
    digest_job_service: DigestJobService,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_monitoring_alt: Monitoring,
    test_interpretation: Interpretation,
    test_interpretation_alt: Interpretation,
    mock_get_engine: Session,
):
    """Test that only notifications from email-enabled monitorings are included."""
    test_user.email_notification_frequency = EmailNotificationFrequency.DAILY_DIGEST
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
    db_session.add(enabled_notif)

    disabled_notification = NotificationCreate(
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
    )
    disabled_notif = Notification.model_validate(disabled_notification)
    db_session.add(disabled_notif)
    db_session.commit()

    digest_job_service.notification_service.send_email_digest = Mock()

    digest_job_service.run(db_session)

    digest_job_service.notification_service.send_email_digest.assert_called_once()
    call_args = digest_job_service.notification_service.send_email_digest.call_args
    notifications = call_args.args[2]
    assert len(notifications) == 1
    assert notifications[0].id == enabled_notif.id
