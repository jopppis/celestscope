"""Tests for scene CRUD operations."""

import time
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from skyglass_backend.models.image import Image
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI, MonitoringType
from skyglass_backend.models.scene import Scene
from skyglass_backend.models.user import User, UserRole
from skyglass_backend.tests.testing_utils.utils import random_email, random_lower_string

# Test geometry constants
TEST_GEOMETRY = "POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))"
TEST_GEOMETRY_ALT = "POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))"


@pytest.fixture
def test_user(db_session: Session) -> User:
    """Create a test user."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_monitoring_type(db_session: Session) -> MonitoringType:
    """Create a test monitoring type."""
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()
    db_session.refresh(monitoring_type)
    return monitoring_type


@pytest.fixture
def test_monitoring(
    db_session: Session, test_user: User, test_monitoring_type: MonitoringType
) -> Monitoring:
    """Create a test monitoring."""
    monitoring = Monitoring(
        user_id=test_user.id,
        monitoring_type_id=test_monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)
    return monitoring


@pytest.fixture
def test_monitoring_alt(
    db_session: Session, test_user: User, test_monitoring_type: MonitoringType
) -> Monitoring:
    """Create an alternative test monitoring."""
    monitoring = Monitoring(
        user_id=test_user.id,
        monitoring_type_id=test_monitoring_type.id,
        name="Test Monitoring Alt",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)
    return monitoring


@pytest.fixture
def test_monitoring_aoi(
    db_session: Session, test_monitoring: Monitoring
) -> MonitoringAOI:
    """Create a test monitoring AOI."""
    monitoring_aoi = MonitoringAOI(
        monitoring_id=test_monitoring.id,
        geometry=TEST_GEOMETRY,
    )
    db_session.add(monitoring_aoi)
    db_session.commit()
    db_session.refresh(monitoring_aoi)
    return monitoring_aoi


@pytest.fixture
def test_monitoring_aoi_alt(
    db_session: Session, test_monitoring_alt: Monitoring
) -> MonitoringAOI:
    """Create an alternative test monitoring AOI."""
    monitoring_aoi = MonitoringAOI(
        monitoring_id=test_monitoring_alt.id,
        geometry=TEST_GEOMETRY_ALT,
    )
    db_session.add(monitoring_aoi)
    db_session.commit()
    db_session.refresh(monitoring_aoi)
    return monitoring_aoi


@pytest.fixture
def test_image(db_session: Session) -> Image:
    """Create a test image."""
    image = Image(
        product_id=f"S2A_TEST_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)
    return image


@pytest.fixture
def test_image_alt(db_session: Session) -> Image:
    """Create an alternative test image."""
    image = Image(
        product_id=f"S2A_TEST_ALT_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY_ALT,
        url="https://example.com/image_alt.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)
    return image


def test_create_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test creating a scene."""
    # Create scene
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/scene_123.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=15.5,
        data_coverage=95.0,
        processed=False,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.id is not None
    assert scene.image_id == test_image.id
    assert scene.monitoring_aoi_id == test_monitoring_aoi.id
    assert scene.file_path == "s3://bucket/scenes/scene_123.tif"
    assert scene.cloud_cover == 15.5
    assert scene.data_coverage == 95.0
    assert scene.processed is False
    assert scene.created_at is not None
    assert scene.updated_at is not None


def test_scene_minimal_creation(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test creating scene with only required fields."""
    # Create scene with minimal fields
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/minimal.tif",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.id is not None
    assert scene.cloud_cover is None
    assert scene.data_coverage is None
    assert scene.processed is False  # Default value


def test_scene_cloud_cover_validation(
    db_session: Session,
    test_image: Image,
    test_image_alt: Image,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test that cloud_cover must be between 0 and 100."""
    # Test valid values at boundaries
    scene_0 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/cloud_0.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=0.0,
        data_coverage=100.0,
    )
    db_session.add(scene_0)
    db_session.commit()
    db_session.refresh(scene_0)
    assert scene_0.cloud_cover == 0.0

    scene_100 = Scene(
        image_id=test_image_alt.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/cloud_100.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=100.0,
        data_coverage=50.0,
    )
    db_session.add(scene_100)
    db_session.commit()
    db_session.refresh(scene_100)
    assert scene_100.cloud_cover == 100.0

    # Test invalid value > 100
    scene_invalid = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/cloud_invalid.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=101.0,
        data_coverage=50.0,
    )
    db_session.add(scene_invalid)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_scene_data_coverage_validation(
    db_session: Session,
    test_image: Image,
    test_image_alt: Image,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test that data_coverage must be between 0 and 100."""
    # Test valid value
    scene_valid = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/coverage_valid.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=75.5,
    )
    db_session.add(scene_valid)
    db_session.commit()
    db_session.refresh(scene_valid)
    assert scene_valid.data_coverage == 75.5

    # Test invalid value > 100
    scene_invalid = Scene(
        image_id=test_image_alt.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/coverage_invalid.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=150.0,
    )
    db_session.add(scene_invalid)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_scene_image_relationship(
    db_session: Session,
    test_image: Image,
    test_monitoring_aoi: MonitoringAOI,
    test_monitoring_aoi_alt: MonitoringAOI,
) -> None:
    """Test the relationship between Scene and Image."""
    # Create multiple scenes for the same image
    scene_1 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/scene_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    scene_2 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi_alt.id,
        file_path="s3://bucket/scenes/scene_2.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.commit()
    db_session.refresh(test_image)

    # Check relationship
    assert len(test_image.scenes) == 2
    assert scene_1 in test_image.scenes
    assert scene_2 in test_image.scenes


def test_scene_monitoring_aoi_relationship(
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_image: Image,
    test_image_alt: Image,
) -> None:
    """Test the relationship between Scene and MonitoringAOI."""
    # Create scenes for the monitoring AOI
    scene_1 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/mon_scene_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    scene_2 = Scene(
        image_id=test_image_alt.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/mon_scene_2.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.commit()
    db_session.refresh(test_monitoring_aoi)

    # Check relationship
    assert len(test_monitoring_aoi.scenes) == 2
    assert scene_1 in test_monitoring_aoi.scenes
    assert scene_2 in test_monitoring_aoi.scenes


def test_cascade_delete_image_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that deleting an image cascades to delete its scenes."""
    # Create scene
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/cascade_scene.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()

    scene_id = scene.id

    # Delete image
    db_session.delete(test_image)
    db_session.commit()

    # Verify scene is deleted
    result = db_session.get(Scene, scene_id)
    assert result is None


def test_cascade_delete_monitoring_aoi_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that deleting a monitoring AOI cascades to delete its scenes."""
    # Create scene
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/cascade_mon_scene.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()

    scene_id = scene.id

    # Delete monitoring AOI
    db_session.delete(test_monitoring_aoi)
    db_session.commit()

    # Verify scene is deleted
    result = db_session.get(Scene, scene_id)
    assert result is None


def test_scene_foreign_key_constraints(db_session: Session) -> None:
    """Test that foreign key constraints are enforced."""
    # Try to create scene with non-existent image_id and monitoring_aoi_id
    scene = Scene(
        image_id=uuid.uuid4(),  # Random UUID that doesn't exist
        monitoring_aoi_id=uuid.uuid4(),  # Random UUID that doesn't exist
        file_path="s3://bucket/scenes/invalid.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_scene_update_flags(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test updating the processed flag."""
    # Create scene
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/update_flags.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.processed is False

    # Update processed flag
    scene.processed = True
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)
    assert scene.processed is True


def test_query_scenes_by_monitoring_aoi(
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_monitoring_aoi_alt: MonitoringAOI,
    test_image: Image,
    test_image_alt: Image,
) -> None:
    """Test querying scenes by monitoring_aoi_id."""
    # Create scenes for different monitoring AOIs
    scene_1 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/query_mon_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    scene_2 = Scene(
        image_id=test_image_alt.id,
        monitoring_aoi_id=test_monitoring_aoi_alt.id,
        file_path="s3://bucket/scenes/query_mon_2.tif",
        geometry=TEST_GEOMETRY_ALT,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.commit()

    # Query scenes for monitoring_aoi_1
    statement = select(Scene).where(Scene.monitoring_aoi_id == test_monitoring_aoi.id)
    results = db_session.exec(statement).all()

    assert len(results) == 1
    assert results[0].monitoring_aoi_id == test_monitoring_aoi.id


def test_query_unprocessed_scenes(
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_image: Image,
    test_image_alt: Image,
) -> None:
    """Test querying unprocessed scenes."""
    # Create unprocessed and processed scenes
    scene_unprocessed = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/unprocessed.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=False,
    )
    scene_processed = Scene(
        image_id=test_image_alt.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/processed.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=True,
    )
    db_session.add(scene_unprocessed)
    db_session.add(scene_processed)
    db_session.commit()

    # Query only unprocessed scenes
    statement = select(Scene).where(Scene.processed == False)  # noqa: E712
    results = db_session.exec(statement).all()

    # Should include our unprocessed scene
    assert any(s.id == scene_unprocessed.id for s in results)
    assert all(s.processed is False for s in results)
    assert len(results) == 1


def test_scene_timestamps(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that scene timestamps are set correctly."""
    # Create scene
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/timestamps.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.created_at is not None
    assert scene.updated_at is not None

    # Verify timestamps are recent (within last minute)
    now = datetime.now(UTC)
    created_at = (
        scene.created_at.replace(tzinfo=UTC)
        if scene.created_at.tzinfo is None
        else scene.created_at
    )
    updated_at = (
        scene.updated_at.replace(tzinfo=UTC)
        if scene.updated_at.tzinfo is None
        else scene.updated_at
    )
    time_diff_created = (now - created_at).total_seconds()
    time_diff_updated = (now - updated_at).total_seconds()
    assert 0 <= time_diff_created < 60
    assert 0 <= time_diff_updated < 60


def test_scene_updated_at_changes(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that updated_at timestamp changes when scene is modified."""
    # Create scene
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/update_test.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=False,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    original_updated_at = scene.updated_at
    assert original_updated_at is not None

    # Wait a moment to ensure timestamp difference
    time.sleep(0.1)

    # Update the scene
    scene.processed = True
    scene.cloud_cover = 25.0
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    # Verify updated_at has changed
    assert scene.updated_at is not None
    assert scene.updated_at > original_updated_at


def test_delete_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test deleting a scene."""
    # Create scene
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/delete.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()

    scene_id = scene.id

    # Delete the scene
    db_session.delete(scene)
    db_session.commit()

    # Verify scene is deleted
    result = db_session.get(Scene, scene_id)
    assert result is None


def test_scene_file_path_max_length(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that file_path respects max_length=1000."""
    # Create scene with max length file_path (1000 chars)
    long_path = "s3://bucket/" + "a" * 988  # Total = 1000
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path=long_path,
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert len(scene.file_path) == 1000


def test_unique_constraint_image_monitoring_aoi(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that the unique constraint on (image_id, monitoring_aoi_id) is enforced."""
    # Create first scene
    scene_1 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/unique_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.commit()
    db_session.refresh(scene_1)

    # Try to create duplicate scene with same image_id and monitoring_aoi_id
    scene_2 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/unique_2.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_2)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
