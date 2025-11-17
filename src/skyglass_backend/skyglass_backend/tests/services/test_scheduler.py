"""Tests for the scheduler service."""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

import pytest
from geoalchemy2.shape import from_shape
from shapely.geometry import Polygon
from sqlmodel import Session, select

from skyglass_backend.models.image import Image, ImageCreate
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI, MonitoringType
from skyglass_backend.models.scene import Scene
from skyglass_backend.models.user import User
from skyglass_backend.services.scheduler import SchedulerService


@pytest.fixture
def test_user(session: Session):
    """Create a test user."""
    user = User(
        email="test@example.com",
        hashed_password="hashedpassword",
        is_active=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture
def monitoring_type(session: Session):
    """Create a test monitoring type."""
    mon_type = MonitoringType(
        name="Test Monitoring",
        description="Test monitoring type",
    )
    session.add(mon_type)
    session.commit()
    session.refresh(mon_type)
    return mon_type


@pytest.fixture
def active_monitoring(session: Session, test_user: User, monitoring_type: MonitoringType):
    """Create an active monitoring with an AOI."""
    monitoring = Monitoring(
        name="Test Active Monitoring",
        description="Test description",
        user_id=test_user.id,
        monitoring_type_id=monitoring_type.id,
        active=True,
    )
    session.add(monitoring)
    session.commit()
    session.refresh(monitoring)

    aoi_geometry = Polygon(
        [
            [24.0, 60.0],
            [25.0, 60.0],
            [25.0, 61.0],
            [24.0, 61.0],
            [24.0, 60.0],
        ]
    )
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry=from_shape(aoi_geometry, srid=4326),
    )
    session.add(aoi)
    session.commit()
    session.refresh(aoi)
    session.refresh(monitoring)

    return monitoring


@pytest.fixture
def inactive_monitoring(
    session: Session, test_user: User, monitoring_type: MonitoringType
):
    """Create an inactive monitoring."""
    monitoring = Monitoring(
        name="Test Inactive Monitoring",
        description="Test description",
        user_id=test_user.id,
        monitoring_type_id=monitoring_type.id,
        active=False,
    )
    session.add(monitoring)
    session.commit()
    session.refresh(monitoring)
    return monitoring


@pytest.fixture
def mock_stac_client():
    """Create a mock STAC client."""
    return Mock()


@pytest.fixture
def mock_scene_processing_service():
    """Create a mock scene processing service."""
    return Mock()


@pytest.fixture
def scheduler_service(mock_stac_client, mock_scene_processing_service):
    """Create a scheduler service with mocked dependencies."""
    return SchedulerService(
        stac_client=mock_stac_client,
        scene_processing_service=mock_scene_processing_service,
    )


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
    assert len(jobs) == 1
    assert jobs[0].id == "process_active_monitorings"

    scheduler_service.shutdown()
    assert not scheduler_service.scheduler.running


def test_process_active_monitorings_no_monitorings(
    scheduler_service: SchedulerService, session: Session
):
    """Test processing when there are no active monitorings."""
    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        scheduler_service.mock_stac_client.search_images.assert_not_called()


def test_process_active_monitorings_skips_inactive(
    scheduler_service: SchedulerService,
    session: Session,
    inactive_monitoring: Monitoring,
):
    """Test that inactive monitorings are skipped."""
    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        scheduler_service.mock_stac_client.search_images.assert_not_called()


def test_process_active_monitorings_with_monitoring(
    scheduler_service: SchedulerService,
    session: Session,
    active_monitoring: Monitoring,
):
    """Test processing active monitorings with STAC search."""
    image_create = ImageCreate(
        product_id="test-image-1",
        url="https://example.com/test-image-1.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=Polygon(
            [
                [24.0, 60.0],
                [25.0, 60.0],
                [25.0, 61.0],
                [24.0, 61.0],
                [24.0, 60.0],
            ]
        ).wkt,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.mock_stac_client.search_images.return_value = [image_create]

    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        scheduler_service.mock_stac_client.search_images.assert_called_once()
        call_args = scheduler_service.mock_stac_client.search_images.call_args

        assert call_args.kwargs["max_cloud_cover"] == 90.0

        end_datetime = call_args.kwargs["end_datetime"]
        start_datetime = call_args.kwargs["start_datetime"]
        assert (end_datetime - start_datetime).days == 7

        image = session.exec(
            select(Image).where(Image.product_id == "test-image-1")
        ).first()
        assert image is not None
        assert image.product_id == "test-image-1"

        scene = session.exec(
            select(Scene).where(Scene.image_id == image.id)
        ).first()
        assert scene is not None
        assert scene.monitoring_aoi_id == active_monitoring.aois[0].id

        scheduler_service.mock_scene_processing_service.process_scene.assert_called_once()


def test_process_active_monitorings_avoids_duplicate_images(
    scheduler_service: SchedulerService,
    session: Session,
    active_monitoring: Monitoring,
):
    """Test that existing images are not duplicated."""
    existing_image = Image(
        product_id="existing-image",
        url="https://example.com/existing.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=from_shape(
            Polygon(
                [
                    [24.0, 60.0],
                    [25.0, 60.0],
                    [25.0, 61.0],
                    [24.0, 61.0],
                    [24.0, 60.0],
                ]
            ),
            srid=4326,
        ),
        cloud_cover=10.0,
    )
    session.add(existing_image)
    session.commit()
    session.refresh(existing_image)

    image_create = ImageCreate(
        product_id="existing-image",
        url="https://example.com/existing.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=Polygon(
            [
                [24.0, 60.0],
                [25.0, 60.0],
                [25.0, 61.0],
                [24.0, 61.0],
                [24.0, 60.0],
            ]
        ).wkt,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.mock_stac_client.search_images.return_value = [image_create]

    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        images = session.exec(
            select(Image).where(Image.product_id == "existing-image")
        ).all()
        assert len(images) == 1


def test_process_active_monitorings_avoids_duplicate_scenes(
    scheduler_service: SchedulerService,
    session: Session,
    active_monitoring: Monitoring,
):
    """Test that existing scenes are not duplicated."""
    image = Image(
        product_id="test-image",
        url="https://example.com/test.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=from_shape(
            Polygon(
                [
                    [24.0, 60.0],
                    [25.0, 60.0],
                    [25.0, 61.0],
                    [24.0, 61.0],
                    [24.0, 60.0],
                ]
            ),
            srid=4326,
        ),
        cloud_cover=10.0,
    )
    session.add(image)
    session.commit()
    session.refresh(image)

    existing_scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=active_monitoring.aois[0].id,
        processed=True,
    )
    session.add(existing_scene)
    session.commit()

    image_create = ImageCreate(
        product_id="test-image",
        url="https://example.com/test.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=Polygon(
            [
                [24.0, 60.0],
                [25.0, 60.0],
                [25.0, 61.0],
                [24.0, 61.0],
                [24.0, 60.0],
            ]
        ).wkt,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.mock_stac_client.search_images.return_value = [image_create]

    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        scenes = session.exec(
            select(Scene).where(Scene.image_id == image.id)
        ).all()
        assert len(scenes) == 1

        scheduler_service.mock_scene_processing_service.process_scene.assert_not_called()


def test_process_active_monitorings_skips_non_intersecting_images(
    scheduler_service: SchedulerService,
    session: Session,
    active_monitoring: Monitoring,
):
    """Test that images not intersecting with AOIs are skipped."""
    image_create = ImageCreate(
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

    scheduler_service.mock_stac_client.search_images.return_value = [image_create]

    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        scenes = session.exec(select(Scene)).all()
        assert len(scenes) == 0

        scheduler_service.mock_scene_processing_service.process_scene.assert_not_called()


def test_process_active_monitorings_handles_scene_processing_error(
    scheduler_service: SchedulerService,
    session: Session,
    active_monitoring: Monitoring,
):
    """Test that scene processing errors are handled gracefully."""
    image_create = ImageCreate(
        product_id="test-image-error",
        url="https://example.com/test-error.tif",
        acquisition_datetime=datetime.now(UTC),
        geometry=Polygon(
            [
                [24.0, 60.0],
                [25.0, 60.0],
                [25.0, 61.0],
                [24.0, 61.0],
                [24.0, 60.0],
            ]
        ).wkt,
        cloud_cover=10.0,
        snow_cover=0.0,
    )

    scheduler_service.mock_stac_client.search_images.return_value = [image_create]
    scheduler_service.mock_scene_processing_service.process_scene.side_effect = (
        Exception("Processing failed")
    )

    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        image = session.exec(
            select(Image).where(Image.product_id == "test-image-error")
        ).first()
        assert image is not None

        scene = session.exec(
            select(Scene).where(Scene.image_id == image.id)
        ).first()
        assert scene is not None
        assert scene.processed is False


def test_process_monitoring_without_aois(
    scheduler_service: SchedulerService,
    session: Session,
    test_user: User,
    monitoring_type: MonitoringType,
):
    """Test that monitorings without AOIs are skipped."""
    monitoring_no_aoi = Monitoring(
        name="No AOI Monitoring",
        description="Monitoring without AOIs",
        user_id=test_user.id,
        monitoring_type_id=monitoring_type.id,
        active=True,
    )
    session.add(monitoring_no_aoi)
    session.commit()

    with patch("skyglass_backend.services.scheduler.get_engine") as mock_get_engine:
        mock_get_engine.return_value = session.get_bind()

        scheduler_service.process_active_monitorings()

        scheduler_service.mock_stac_client.search_images.assert_not_called()
