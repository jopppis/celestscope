"""Tests for the scheduler service."""

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

import pytest
from shapely.geometry import Polygon
from sqlmodel import Session, select

from skyglass_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Notification,
    Scene,
    User,
)
from skyglass_backend.models.image import ImageCreate
from skyglass_backend.models.notification import NotificationCreate
from skyglass_backend.models.user import NotificationFrequency
from skyglass_backend.services import (
    NotificationService,
    NotificationServiceError,
    SchedulerService,
)
from skyglass_backend.tests.testing_utils.constants import TEST_GEOMETRY
from skyglass_backend.utils.email import DeliveryStatus


@pytest.fixture
def scheduler_service() -> SchedulerService:
    """Create a scheduler service with mocked dependencies."""
    notification_service = NotificationService(s3_client=Mock())
    notification_service.generate_signed_scene_url = Mock()

    return SchedulerService(
        stac_client=Mock(),
        scene_processing_service=Mock(),
        interpretation_service=Mock(),
        notification_service=notification_service,
    )


@pytest.fixture
def mock_get_engine(db_session: Session) -> Generator[Session]:
    """Mock get_engine to return the test database engine."""
    with patch("skyglass_backend.services.scheduler.get_engine") as mock:
        mock.return_value = db_session.get_bind()
        yield mock


def test_scheduler_service_initialization():
    """Test scheduler service initialization."""
    service = SchedulerService()
    assert service.scheduler is not None
    assert service.stac_client is not None
    assert service.scene_processing_service is not None


def test_scheduler_start_and_shutdown(scheduler_service: SchedulerService):
    """Test starting and shutting down the scheduler."""
    scheduler_service.start()
    assert scheduler_service.scheduler.running

    jobs = scheduler_service.scheduler.get_jobs()
    assert len(jobs) == 3
    job_ids = {job.id for job in jobs}
    assert "process_active_monitorings" in job_ids
    assert "process_uninterpreted_scenes" in job_ids
    assert "send_pending_notification_digests" in job_ids

    scheduler_service.shutdown()
    assert not scheduler_service.scheduler.running


def test_process_active_monitorings_no_monitorings(
    scheduler_service: SchedulerService, mock_get_engine: Session
):
    """Test processing when there are no active monitorings."""
    scheduler_service.process_active_monitorings()

    scheduler_service.stac_client.search_images.assert_not_called()


def test_process_active_monitorings_skips_inactive(
    scheduler_service: SchedulerService,
    test_inactive_monitoring: Monitoring,
    mock_get_engine: Session,
):
    """Test that inactive monitorings are skipped."""
    scheduler_service.process_active_monitorings()

    scheduler_service.stac_client.search_images.assert_not_called()


def test_process_active_monitorings_with_monitoring(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    mock_get_engine: Session,
):
    """Test processing active monitorings with STAC search."""
    image_create = ImageCreate(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.stac_client.search_images.return_value = [image_create]

    scheduler_service.notification_service.send_ai_alert_notification = Mock()

    # Set monitoring created_at to be old enough so that lookback_limit (7 days) is used
    test_monitoring.created_at = datetime.now(UTC) - timedelta(days=10)
    db_session.add(test_monitoring)
    db_session.commit()

    scheduler_service.process_active_monitorings()

    scheduler_service.stac_client.search_images.assert_called_once()
    call_args = scheduler_service.stac_client.search_images.call_args

    end_datetime = call_args.kwargs["end_datetime"]
    start_datetime = call_args.kwargs["start_datetime"]
    assert (end_datetime - start_datetime).days == 7

    image = db_session.exec(
        select(Image).where(Image.product_id == "test-image-1")
    ).first()
    assert image is not None
    assert image.product_id == "test-image-1"

    scene = db_session.exec(select(Scene).where(Scene.image_id == image.id)).first()
    assert scene is not None
    assert scene.monitoring_aoi_id == test_monitoring.aois[0].id

    scheduler_service.scene_processing_service.process_scene.assert_called_once()


def test_process_active_monitorings_avoids_duplicate_images(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    mock_get_engine: Session,
):
    """Test that existing images are not duplicated."""
    acquisition_datetime = datetime.now(UTC)
    existing_image = Image(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=acquisition_datetime,
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )
    db_session.add(existing_image)
    db_session.commit()
    db_session.refresh(existing_image)

    image_create = ImageCreate(
        product_id="test-image-2",
        url="https://example.com/test-image-2.tif",
        acquisition_datetime=acquisition_datetime,
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.stac_client.search_images.return_value = [image_create]
    scheduler_service.notification_service.send_ai_alert_notification = Mock()

    scheduler_service.process_active_monitorings()

    images = db_session.exec(
        select(Image).where(Image.acquisition_datetime == acquisition_datetime)
    ).all()
    assert len(images) == 1


def test_process_active_monitorings_avoids_duplicate_scenes(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    mock_get_engine: Session,
):
    """Test that existing scenes are not duplicated."""
    image = Image(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    existing_scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        processed=True,
    )
    db_session.add(existing_scene)
    db_session.commit()

    image = ImageCreate(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.stac_client.search_images.return_value = [image]

    scheduler_service.process_active_monitorings()

    scenes = db_session.exec(
        select(Scene).join(Image).where(Image.product_id == "test-image-1")
    ).all()
    assert len(scenes) == 1

    scheduler_service.scene_processing_service.process_scene.assert_not_called()


def test_process_active_monitorings_skips_non_intersecting_images(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_monitoring_aoi,
    mock_get_engine: Session,
):
    """Test that images not intersecting with AOIs are skipped."""
    image = ImageCreate(
        product_id="distant-image",
        url="https://example.com/distant.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=Polygon(
            [
                [10.0, 50.0],
                [11.0, 50.0],
                [11.0, 51.0],
                [10.0, 51.0],
                [10.0, 50.0],
            ]
        ).wkt,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.stac_client.search_images.return_value = [image]

    scheduler_service.process_active_monitorings()

    scenes = db_session.exec(select(Scene)).all()
    assert len(scenes) == 0

    scheduler_service.scene_processing_service.process_scene.assert_not_called()


def test_process_active_monitorings_handles_scene_processing_error(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_monitoring_aoi,
    mock_get_engine: Session,
):
    """Test that scene processing errors leave db untouched."""
    image_create = ImageCreate(
        product_id="test-image-error",
        url="https://example.com/test-error.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.stac_client.search_images.return_value = [image_create]
    scheduler_service.scene_processing_service.process_scene.side_effect = Exception(
        "Processing failed"
    )

    scheduler_service.process_active_monitorings()

    image = db_session.exec(
        select(Image).where(Image.product_id == "test-image-error")
    ).first()
    assert image is None

    scene = db_session.exec(
        select(Scene).join(Image).where(Image.product_id == "test-image-error")
    ).first()
    assert scene is None


def test_process_monitoring_without_aois(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    mock_get_engine: Session,
):
    """Test that monitorings without AOIs are skipped."""
    monitoring_no_aoi = Monitoring(
        name="No AOI Monitoring",
        description="Monitoring without AOIs",
        user_id=test_user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        extra_info="Detect something",
        active=True,
    )
    db_session.add(monitoring_no_aoi)
    db_session.commit()

    scheduler_service.process_active_monitorings()

    scheduler_service.stac_client.search_images.assert_not_called()


def test_process_uninterpreted_scenes_sends_notification_on_alert(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_scene: Scene,
    mock_get_engine: Session,
):
    """Test that notifications are sent when interpretation triggers alert."""
    test_scene.processed = True
    db_session.add(test_scene)
    db_session.commit()

    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Significant changes detected.",
        alert_triggered=True,
        confidence=0.95,
    )

    scheduler_service.interpretation_service.interpret_scene = Mock(
        return_value=interpretation
    )
    scheduler_service.notification_service.send_ai_alert_notification = Mock()

    scheduler_service.process_uninterpreted_scenes(db_session)

    scheduler_service.interpretation_service.interpret_scene.assert_called_once()
    scheduler_service.notification_service.send_ai_alert_notification.assert_called_once()


def test_process_uninterpreted_scenes_no_notification_when_no_alert(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_scene_no_alert_interpretation: Scene,
    mock_get_engine: Session,
):
    """Test that no notification is sent when interpretation doesn't trigger alert."""
    interpretation = Interpretation(
        scene_id=test_scene_no_alert_interpretation.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="No significant changes detected.",
        alert_triggered=False,
        confidence=0.2,
    )

    scheduler_service.interpretation_service.interpret_scene = Mock(
        return_value=interpretation
    )
    scheduler_service.notification_service.send_ai_alert_notification = Mock()

    scheduler_service.process_uninterpreted_scenes(db_session)

    scheduler_service.interpretation_service.interpret_scene.assert_called_once()
    scheduler_service.notification_service.send_ai_alert_notification.assert_not_called()


def test_notification_failure_does_not_rollback_interpretation(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_scene: Scene,
    mock_get_engine: Session,
):
    """Test that notification failures don't rollback the interpretation."""
    test_scene.processed = True
    db_session.add(test_scene)
    db_session.commit()

    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Changes detected.",
        alert_triggered=True,
        confidence=0.8,
    )

    def mock_interpret_scene(*args, **kwargs):
        db_session.add(interpretation)
        db_session.flush()
        return interpretation

    scheduler_service.interpretation_service.interpret_scene = Mock(
        side_effect=mock_interpret_scene
    )
    scheduler_service.notification_service.send_ai_alert_notification = Mock(
        side_effect=NotificationServiceError("Email failed")
    )

    scheduler_service.process_uninterpreted_scenes(db_session)

    scheduler_service.interpretation_service.interpret_scene.assert_called_once()
    scheduler_service.notification_service.send_ai_alert_notification.assert_called_once()

    db_interpretations = db_session.exec(
        select(Interpretation).join(Scene).where(Scene.id == test_scene.id)
    ).all()

    assert len(db_interpretations) == 1
    db_interpretation = db_interpretations[0]
    assert db_interpretation is not None
    assert db_interpretation.alert_triggered
    assert db_interpretation.notification is None


def test_send_pending_notification_digests_no_pending(
    scheduler_service: SchedulerService,
    db_session: Session,
    mock_get_engine: Session,
):
    """Test that job completes successfully when there are no pending notifications."""
    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)
    scheduler_service.notification_service._send_digest_email.assert_not_called()
    scheduler_service.notification_service._send_single_notification_email.assert_not_called()


def test_send_pending_notification_digests_daily_timing(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that daily digest is sent after 24 hours since last sent notification."""
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.commit()

    # Create a previously sent notification 25 hours ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.delivery_status = DeliveryStatus.SENT
    old_notification.sent_at = datetime.now(UTC) - timedelta(hours=25)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_single_notification_email.assert_not_called()
    scheduler_service.notification_service._send_digest_email.assert_called_once()
    call_args = scheduler_service.notification_service._send_digest_email.call_args
    assert call_args.args[1] == test_user
    assert len(call_args.args[2]) == 1


def test_send_pending_notification_digests_daily_timing_not_ready(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that daily digest is NOT sent if less than 24 hours since last sent notification."""
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.commit()

    # Create a previously sent notification only 1 hour ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.delivery_status = DeliveryStatus.SENT
    old_notification.sent_at = datetime.now(UTC) - timedelta(hours=1)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_single_notification_email.assert_not_called()
    scheduler_service.notification_service._send_digest_email.assert_not_called()


def test_send_pending_notification_digests_daily_first_time_user(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that first-time daily user gets immediate digest."""
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.commit()

    # No previous sent notifications - first time user gets immediate send
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_digest_email.assert_called_once()


def test_send_pending_notification_digests_weekly_timing(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that weekly digest is sent after 7 days since last sent notification."""
    test_user.notification_frequency = NotificationFrequency.WEEKLY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    # Create a previously sent notification 8 days ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.delivery_status = DeliveryStatus.SENT
    old_notification.sent_at = datetime.now(UTC) - timedelta(days=8)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_digest_email.assert_called_once()
    scheduler_service.notification_service._send_single_notification_email.assert_not_called()


def test_send_pending_notification_digests_weekly_timing_not_ready(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that weekly digest is NOT sent if less than 7 days since last sent notification."""
    test_user.notification_frequency = NotificationFrequency.WEEKLY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    # Create a previously sent notification only 3 days ago
    old_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    old_notification = Notification.model_validate(old_notification_create)
    old_notification.delivery_status = DeliveryStatus.SENT
    old_notification.sent_at = datetime.now(UTC) - timedelta(days=3)
    db_session.add(old_notification)

    # Create a new pending notification
    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_digest_email.assert_not_called()
    scheduler_service.notification_service._send_single_notification_email.assert_not_called()


def test_send_pending_notification_digests_weekly_first_time_user(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that first-time weekly user gets immediate digest."""
    test_user.notification_frequency = NotificationFrequency.WEEKLY_DIGEST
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

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_digest_email.assert_called_once()


def test_send_pending_notification_digests_immediate_rate_limit_cleared(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that IMMEDIATE user's pending notifications are sent after rate limit clears."""
    test_user.notification_frequency = NotificationFrequency.IMMEDIATE
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_digest_email.assert_called_once()
    scheduler_service.notification_service._send_single_notification_email.assert_not_called()


def test_send_pending_notification_digests_rate_limit_not_cleared(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that digest is not sent if rate limit has not cleared."""
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    sent_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    sent_notification = Notification.model_validate(sent_notification_create)
    sent_notification.delivery_status = DeliveryStatus.SENT
    sent_notification.sent_at = datetime.now(UTC)
    db_session.add(sent_notification)
    db_session.commit()

    pending_notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    pending_notification = Notification.model_validate(pending_notification_create)
    db_session.add(pending_notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_single_notification_email.assert_not_called()
    scheduler_service.notification_service._send_digest_email.assert_not_called()


def test_send_pending_notification_digests_max_notifications(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that digest is limited to MAX_NOTIFICATIONS_PER_DIGEST notifications."""
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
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

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_single_notification_email.assert_not_called()
    scheduler_service.notification_service._send_digest_email.assert_called_once()
    call_args = scheduler_service.notification_service._send_digest_email.call_args
    assert len(call_args.args[2]) == 50


def test_send_pending_notification_digests_email_disabled(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that users with email_notifications_enabled=False are skipped."""
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = False
    db_session.add(test_user)
    db_session.commit()

    notification_create = NotificationCreate(
        scene_id=test_interpretation.scene_id, interpretation_id=test_interpretation.id
    )
    notification = Notification.model_validate(notification_create)
    db_session.add(notification)
    db_session.commit()

    scheduler_service.notification_service._send_digest_email = Mock()
    scheduler_service.notification_service._send_single_notification_email = Mock()

    scheduler_service.send_pending_notification_digests(db_session)

    scheduler_service.notification_service._send_single_notification_email.assert_not_called()
    scheduler_service.notification_service._send_digest_email.assert_not_called()


def test_send_pending_notification_digests_error_handling(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
    mock_get_engine: Session,
):
    """Test that one user's failure doesn't prevent other users from receiving digests."""
    test_user.notification_frequency = NotificationFrequency.DAILY_DIGEST
    test_user.email_notifications_enabled = True
    db_session.add(test_user)

    user2 = User(
        email="user5@example.com",
        hashed_password="hashed",
        notification_frequency=NotificationFrequency.DAILY_DIGEST,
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
        image_id=image2.id,
        monitoring_aoi_id=aoi2.id,
        processed=True,
    )
    db_session.add(scene2)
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

    scheduler_service.notification_service._send_digest_email = mock_send_digest

    scheduler_service.send_pending_notification_digests(db_session)

    assert call_count == 2


def test_get_search_start_datetime_no_start_time_created_after_lookback(
    scheduler_service: SchedulerService,
):
    """Test when no monitoring start time is set and created_at is after lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    created_at = datetime(2023, 1, 4, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=None, created_at=created_at)
    aoi = Mock(scenes=[])

    result = scheduler_service._get_search_start_datetime(monitoring, aoi, end_datetime)
    assert result == created_at


def test_get_search_start_datetime_no_start_time_created_before_lookback(
    scheduler_service: SchedulerService,
):
    """Test when no monitoring start time is set and created_at is before lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    lookback_limit = end_datetime - timedelta(days=7)  # 2023-01-03
    created_at = datetime(2023, 1, 2, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=None, created_at=created_at)
    aoi = Mock(scenes=[])

    result = scheduler_service._get_search_start_datetime(monitoring, aoi, end_datetime)
    assert result == lookback_limit


def test_get_search_start_datetime_with_start_time_and_scenes_start_after_lookback(
    scheduler_service: SchedulerService,
):
    """Test when start time is set, scenes exist, and start time is after lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    monitoring_start_time = datetime(2023, 1, 4, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=monitoring_start_time)
    aoi = Mock(scenes=[Mock()])

    result = scheduler_service._get_search_start_datetime(monitoring, aoi, end_datetime)
    assert result == monitoring_start_time


def test_get_search_start_datetime_with_start_time_and_scenes_start_before_lookback(
    scheduler_service: SchedulerService,
):
    """Test when start time is set, scenes exist, and start time is before lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    lookback_limit = end_datetime - timedelta(days=7)  # 2023-01-03
    monitoring_start_time = datetime(2023, 1, 2, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=monitoring_start_time)
    aoi = Mock(scenes=[Mock()])

    result = scheduler_service._get_search_start_datetime(monitoring, aoi, end_datetime)
    assert result == lookback_limit


def test_get_search_start_datetime_with_start_time_no_scenes(
    scheduler_service: SchedulerService,
):
    """Test when start time is set but no scenes exist."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    monitoring_start_time = datetime(2023, 1, 2, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=monitoring_start_time)
    aoi = Mock(scenes=[])

    result = scheduler_service._get_search_start_datetime(monitoring, aoi, end_datetime)
    assert result == monitoring_start_time
