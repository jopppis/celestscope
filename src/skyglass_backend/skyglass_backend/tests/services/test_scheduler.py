"""Tests for the scheduler service."""

import contextlib
from collections.abc import Generator
from datetime import UTC, datetime
from unittest.mock import Mock, patch

import pytest
from shapely.geometry import Polygon
from sqlmodel import Session, select

from skyglass_backend.models import (
    Image,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Scene,
    User,
)
from skyglass_backend.models.image import ImageCreate
from skyglass_backend.services.scheduler import SchedulerService
from skyglass_backend.tests.testing_utils.constants import TEST_GEOMETRY


@pytest.fixture
def mock_stac_client():
    """Create a mock STAC client."""
    return Mock()


@pytest.fixture
def mock_scene_processing_service():
    """Create a mock scene processing service."""
    return Mock()


@pytest.fixture
def scheduler_service(
    mock_stac_client, mock_scene_processing_service
) -> SchedulerService:
    """Create a scheduler service with mocked dependencies."""
    return SchedulerService(
        stac_client=mock_stac_client,
        scene_processing_service=mock_scene_processing_service,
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
    assert len(jobs) == 2
    job_ids = {job.id for job in jobs}
    assert "process_active_monitorings" in job_ids
    assert "retry_failed_scenes" in job_ids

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
    existing_image = Image(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )
    db_session.add(existing_image)
    db_session.commit()
    db_session.refresh(existing_image)

    image_create = ImageCreate(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.stac_client.search_images.return_value = [image_create]

    scheduler_service.process_active_monitorings()

    images = db_session.exec(
        select(Image).where(Image.product_id == "test-image-1")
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
    """Test that scene processing errors leave scene unprocessed for retry."""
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
    assert image is not None

    scene = db_session.exec(
        select(Scene).where(Scene.image_id == image.id)
    ).first()
    assert scene is not None
    assert scene.processed is False


def test_process_monitoring_without_aois(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_user: User,
    test_monitoring_type: MonitoringType,
    mock_get_engine: Session,
):
    """Test that monitorings without AOIs are skipped."""
    monitoring_no_aoi = Monitoring(
        name="No AOI Monitoring",
        description="Monitoring without AOIs",
        user_id=test_user.id,
        monitoring_type_id=test_monitoring_type.id,
        active=True,
    )
    db_session.add(monitoring_no_aoi)
    db_session.commit()

    scheduler_service.process_active_monitorings()

    scheduler_service.stac_client.search_images.assert_not_called()


def test_retry_failed_scenes_success(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    mock_get_engine: Session,
):
    """Test successful retry of failed scenes."""
    image = Image(
        product_id="test-image-retry",
        url="https://example.com/test-retry.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    failed_scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        processed=False,
    )
    db_session.add(failed_scene)
    db_session.commit()
    db_session.refresh(failed_scene)

    scheduler_service.retry_failed_scenes()

    scheduler_service.scene_processing_service.process_scene.assert_called_once_with(
        failed_scene
    )

    db_session.refresh(failed_scene)
    assert failed_scene.processed is True


def test_retry_failed_scenes_skips_inactive_monitorings(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_inactive_monitoring: Monitoring,
    mock_get_engine: Session,
):
    """Test that failed scenes from inactive monitorings are not retried."""
    aoi = MonitoringAOI(
        monitoring_id=test_inactive_monitoring.id,
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    image = Image(
        product_id="test-image-inactive",
        url="https://example.com/test-inactive.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    failed_scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=aoi.id,
        processed=False,
    )
    db_session.add(failed_scene)
    db_session.commit()

    scheduler_service.retry_failed_scenes()

    scheduler_service.scene_processing_service.process_scene.assert_not_called()


def test_retry_failed_scenes_handles_continued_failure(
    scheduler_service: SchedulerService,
    db_session: Session,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    mock_get_engine: Session,
):
    """Test that scenes remain unprocessed if retry fails."""
    image = Image(
        product_id="test-image-retry-fail",
        url="https://example.com/test-retry-fail.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        cloud_cover=10.0,
        snow_cover=0.0,
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    failed_scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        processed=False,
    )
    db_session.add(failed_scene)
    db_session.commit()
    db_session.refresh(failed_scene)

    scheduler_service.scene_processing_service.process_scene.side_effect = Exception(
        "Still failing"
    )

    scheduler_service.retry_failed_scenes()

    db_session.refresh(failed_scene)
    assert failed_scene.processed is False
