"""Tests for the monitoring job service."""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

import pytest
from shapely.geometry import Polygon
from sqlmodel import Session, select

from celestscope_backend.models import (
    Image,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Scene,
    User,
)
from celestscope_backend.models.image import ImageCreate
from celestscope_backend.models.scene_image import SceneImage
from celestscope_backend.services import MonitoringJobService, NotificationService
from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY


@pytest.fixture
def monitoring_job_service() -> MonitoringJobService:
    """Create a monitoring job service with mocked dependencies."""
    storage_service = Mock()
    storage_service.try_generate_signed_scene_url = Mock(
        return_value="https://example.com/signed-url"
    )
    notification_service = NotificationService(storage_service=storage_service)
    notification_service.schedule_ai_alert_notification = Mock()
    notification_service.schedule_image_notification = Mock()

    return MonitoringJobService(
        stac_client=Mock(),
        scene_processing_service=Mock(),
        interpretation_service=Mock(),
        notification_service=notification_service,
    )


@pytest.fixture
def mock_get_engine(db_session: Session):
    """Mock get_engine to return the test database engine."""
    with patch("celestscope_backend.services.monitoring_job.get_engine") as mock:
        mock.return_value = db_session.get_bind()
        yield mock


def test_process_active_monitorings_no_monitorings(
    monitoring_job_service: MonitoringJobService, mock_get_engine: Session
):
    """Test processing when there are no active monitorings."""
    monitoring_job_service.run()

    monitoring_job_service.stac_client.search_images.assert_not_called()


def test_process_active_monitorings_skips_inactive(
    monitoring_job_service: MonitoringJobService,
    test_inactive_monitoring: Monitoring,
    mock_get_engine: Session,
):
    """Test that inactive monitorings are skipped."""
    monitoring_job_service.run()

    monitoring_job_service.stac_client.search_images.assert_not_called()


def test_process_active_monitorings_with_monitoring(
    monitoring_job_service: MonitoringJobService,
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

    monitoring_job_service.stac_client.search_images.return_value = [image_create]

    monitoring_job_service.notification_service.schedule_ai_alert_notification = Mock()

    # Set monitoring created_at to be old enough so that lookback_limit (7 days) is used
    test_monitoring.created_at = datetime.now(UTC) - timedelta(days=10)
    db_session.add(test_monitoring)
    db_session.commit()

    monitoring_job_service.run()

    monitoring_job_service.stac_client.search_images.assert_called_once()
    call_args = monitoring_job_service.stac_client.search_images.call_args

    end_datetime = call_args.kwargs["end_datetime"]
    start_datetime = call_args.kwargs["start_datetime"]
    assert (end_datetime - start_datetime).days == 7

    image = db_session.exec(
        select(Image).where(Image.product_id == "test-image-1")
    ).first()
    assert image is not None
    assert image.product_id == "test-image-1"

    scene = db_session.exec(
        select(Scene).join(SceneImage).where(SceneImage.image_id == image.id)
    ).first()
    assert scene is not None
    assert scene.monitoring_aoi_id == test_monitoring.aois[0].id

    monitoring_job_service.scene_processing_service.process_scene.assert_called_once()


def test_process_active_monitorings_avoids_duplicate_scenes(
    monitoring_job_service: MonitoringJobService,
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
        datatake_id="test-datatake-existing",
        monitoring_aoi_id=test_monitoring_aoi.id,
        processed=True,
    )
    db_session.add(existing_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=existing_scene.id, image_id=image.id)
    db_session.add(scene_image)
    db_session.commit()

    image_create = ImageCreate(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
        datatake_id="test-datatake-existing",  # Must match existing scene's datatake_id
    )

    monitoring_job_service.stac_client.search_images.return_value = [image_create]

    monitoring_job_service.run()

    scenes = db_session.exec(
        select(Scene)
        .join(SceneImage)
        .join(Image)
        .where(Image.product_id == "test-image-1")
    ).all()
    assert len(scenes) == 1

    monitoring_job_service.scene_processing_service.process_scene.assert_not_called()


def test_process_active_monitorings_skips_non_intersecting_images(
    monitoring_job_service: MonitoringJobService,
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

    monitoring_job_service.stac_client.search_images.return_value = [image]

    monitoring_job_service.run()

    scenes = db_session.exec(select(Scene)).all()
    assert len(scenes) == 0

    monitoring_job_service.scene_processing_service.process_scene.assert_not_called()


def test_process_active_monitorings_handles_scene_processing_error(
    monitoring_job_service: MonitoringJobService,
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

    monitoring_job_service.stac_client.search_images.return_value = [image_create]
    monitoring_job_service.scene_processing_service.process_scene.side_effect = (
        Exception("Processing failed")
    )

    monitoring_job_service.run()

    image = db_session.exec(
        select(Image).where(Image.product_id == "test-image-error")
    ).first()
    assert image is None

    scene = db_session.exec(
        select(Scene)
        .join(SceneImage)
        .join(Image)
        .where(Image.product_id == "test-image-error")
    ).first()
    assert scene is None


def test_process_monitoring_without_aois(
    monitoring_job_service: MonitoringJobService,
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

    monitoring_job_service.run()

    monitoring_job_service.stac_client.search_images.assert_not_called()


def test_get_search_start_datetime_no_start_time_created_after_lookback(
    monitoring_job_service: MonitoringJobService,
):
    """Test when no monitoring start time is set and created_at is after lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    created_at = datetime(2023, 1, 4, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=None, created_at=created_at)
    aoi = Mock(scenes=[])

    result = monitoring_job_service._get_search_start_datetime(
        monitoring, aoi, end_datetime
    )
    assert result == created_at


def test_get_search_start_datetime_no_start_time_created_before_lookback(
    monitoring_job_service: MonitoringJobService,
):
    """Test when no monitoring start time is set and created_at is before lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    lookback_limit = end_datetime - timedelta(days=7)  # 2023-01-03
    created_at = datetime(2023, 1, 2, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=None, created_at=created_at)
    aoi = Mock(scenes=[])

    result = monitoring_job_service._get_search_start_datetime(
        monitoring, aoi, end_datetime
    )
    assert result == lookback_limit


def test_get_search_start_datetime_with_start_time_and_scenes_start_after_lookback(
    monitoring_job_service: MonitoringJobService,
):
    """Test when start time is set, scenes exist, and start time is after lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    monitoring_start_time = datetime(2023, 1, 4, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=monitoring_start_time)
    aoi = Mock(scenes=[Mock()])

    result = monitoring_job_service._get_search_start_datetime(
        monitoring, aoi, end_datetime
    )
    assert result == monitoring_start_time


def test_get_search_start_datetime_with_start_time_and_scenes_start_before_lookback(
    monitoring_job_service: MonitoringJobService,
):
    """Test when start time is set, scenes exist, and start time is before lookback."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    lookback_limit = end_datetime - timedelta(days=7)  # 2023-01-03
    monitoring_start_time = datetime(2023, 1, 2, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=monitoring_start_time)
    aoi = Mock(scenes=[Mock()])

    result = monitoring_job_service._get_search_start_datetime(
        monitoring, aoi, end_datetime
    )
    assert result == lookback_limit


def test_get_search_start_datetime_with_start_time_no_scenes(
    monitoring_job_service: MonitoringJobService,
):
    """Test when start time is set but no scenes exist."""
    end_datetime = datetime(2023, 1, 10, tzinfo=UTC)
    monitoring_start_time = datetime(2023, 1, 2, tzinfo=UTC)
    monitoring = Mock(monitoring_start_time=monitoring_start_time)
    aoi = Mock(scenes=[])

    result = monitoring_job_service._get_search_start_datetime(
        monitoring, aoi, end_datetime
    )
    assert result == monitoring_start_time


def test_reprocess_scene_ai_monitoring(
    monitoring_job_service: MonitoringJobService,
    db_session: Session,
    test_scene: Scene,
):
    """Test reprocessing a scene for an AI monitoring."""
    mock_interpretation = Mock(alert_triggered=True)
    monitoring_job_service.interpretation_service.interpret_scene.return_value = (
        mock_interpretation
    )

    monitoring_job_service.reprocess_scene(db_session, test_scene)

    monitoring_job_service.scene_processing_service.process_scene.assert_called_once()
    monitoring_job_service.interpretation_service.interpret_scene.assert_called_once()
    monitoring_job_service.notification_service.schedule_ai_alert_notification.assert_called_once_with(
        db_session, mock_interpretation
    )


def test_reprocess_scene_image_only_monitoring(
    monitoring_job_service: MonitoringJobService,
    db_session: Session,
):
    """Test reprocessing a scene for an image-only monitoring."""
    mock_monitoring = Mock(monitoring_type=MonitoringType.IMAGE_ONLY)
    mock_aoi = Mock(monitoring=mock_monitoring)
    mock_scene = Mock(
        monitoring_aoi=mock_aoi,
        interpretation=None,
    )

    monitoring_job_service.reprocess_scene(db_session, mock_scene)

    monitoring_job_service.scene_processing_service.process_scene.assert_called_once()
    monitoring_job_service.interpretation_service.interpret_scene.assert_not_called()
    monitoring_job_service.notification_service.schedule_ai_alert_notification.assert_not_called()


def test_process_monitoring_limits_search_by_end_time(
    monitoring_job_service: MonitoringJobService,
    db_session: Session,
):
    """Test that monitoring_end_time limits the search end datetime."""
    end_time = datetime(2023, 1, 5, tzinfo=UTC)
    mock_aoi = Mock(scenes=[])
    mock_monitoring = Mock(
        aois=[mock_aoi],
        monitoring_start_time=None,
        monitoring_end_time=end_time,
        created_at=datetime(2023, 1, 1, tzinfo=UTC),
        active=True,
    )

    monitoring_job_service.stac_client.search_images.return_value = []

    monitoring_job_service.process_monitoring(db_session, mock_monitoring)

    # Verify search was called with end_time as end_datetime
    call_args = monitoring_job_service.stac_client.search_images.call_args
    assert call_args.kwargs["end_datetime"] == end_time


def test_process_monitoring_auto_deactivates_when_end_time_passed(
    monitoring_job_service: MonitoringJobService,
    db_session: Session,
):
    """Test that monitoring is auto-deactivated when end time has passed."""
    past_end_time = datetime.now(UTC) - timedelta(days=1)
    mock_aoi = Mock(scenes=[])
    mock_monitoring = Mock(
        aois=[mock_aoi],
        monitoring_start_time=None,
        monitoring_end_time=past_end_time,
        created_at=datetime.now(UTC) - timedelta(days=10),
        active=True,
    )

    monitoring_job_service.stac_client.search_images.return_value = []

    monitoring_job_service.process_monitoring(db_session, mock_monitoring)

    assert mock_monitoring.active == False


def test_process_monitoring_no_deactivation_when_end_time_future(
    monitoring_job_service: MonitoringJobService,
    db_session: Session,
):
    """Test that monitoring is not deactivated when end time is in the future."""
    future_end_time = datetime.now(UTC) + timedelta(days=7)
    mock_aoi = Mock(scenes=[])
    mock_monitoring = Mock(
        aois=[mock_aoi],
        monitoring_start_time=None,
        monitoring_end_time=future_end_time,
        created_at=datetime.now(UTC) - timedelta(days=10),
        active=True,
    )

    monitoring_job_service.stac_client.search_images.return_value = []

    monitoring_job_service.process_monitoring(db_session, mock_monitoring)

    # Should not change active status
    assert mock_monitoring.active == True


def test_process_monitoring_no_end_time_uses_current_datetime(
    monitoring_job_service: MonitoringJobService,
    db_session: Session,
):
    """Test that search uses current time when no end_time is set."""
    mock_aoi = Mock(scenes=[])
    mock_monitoring = Mock(
        aois=[mock_aoi],
        monitoring_start_time=None,
        monitoring_end_time=None,
        created_at=datetime.now(UTC) - timedelta(days=10),
        active=True,
    )

    monitoring_job_service.stac_client.search_images.return_value = []

    before_call = datetime.now(UTC)
    monitoring_job_service.process_monitoring(db_session, mock_monitoring)
    after_call = datetime.now(UTC)

    # Verify search was called with current time (approximately)
    call_args = monitoring_job_service.stac_client.search_images.call_args
    search_end = call_args.kwargs["end_datetime"]
    assert before_call <= search_end <= after_call
    # Should not change active status
    assert mock_monitoring.active == True
