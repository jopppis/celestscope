"""Tests for scene CRUD operations."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import exc as sa_exc
from sqlmodel import Session, select

from skyglass_backend.models.image import Image
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI, MonitoringType
from skyglass_backend.models.scene import Scene
from skyglass_backend.models.user import User, UserRole
from skyglass_backend.tests.testing_utils.utils import random_email, random_lower_string


def test_create_scene(db_session: Session) -> None:
    """Test creating a scene."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)
    db_session.commit()

    # Create image
    image = Image(
        product_id=f"S2A_SCENE_TEST_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/scene_123.tif",
        cloud_cover=15.5,
        data_coverage=95.0,
        processed=False,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.id is not None
    assert scene.image_id == image.id
    assert scene.monitoring_aoi_id == monitoring_aoi.id
    assert scene.file_path == "s3://bucket/scenes/scene_123.tif"
    assert scene.cloud_cover == 15.5
    assert scene.data_coverage == 95.0
    assert scene.processed is False
    assert scene.created_at is not None
    assert scene.updated_at is not None


def test_scene_minimal_creation(db_session: Session) -> None:
    """Test creating scene with only required fields."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_MINIMAL_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene with minimal fields (cloud_cover is optional)
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/minimal.tif",
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.id is not None
    assert scene.cloud_cover is None
    assert scene.processed is False  # Default value


def test_scene_cloud_cover_validation(db_session: Session) -> None:
    """Test that cloud_cover must be between 0 and 100 or NULL."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_CLOUD_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Test valid values at boundaries
    scene_0 = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/cloud_0.tif",
        cloud_cover=0.0,
        data_coverage=100.0,
    )
    db_session.add(scene_0)
    db_session.commit()
    db_session.refresh(scene_0)
    assert scene_0.cloud_cover == 0.0

    # Create another image for next test
    image_100 = Image(
        product_id=f"S2A_CLOUD_100_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/image100.tif",
    )
    db_session.add(image_100)
    db_session.commit()

    scene_100 = Scene(
        image_id=image_100.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/cloud_100.tif",
        cloud_cover=100.0,
        data_coverage=50.0,
    )
    db_session.add(scene_100)
    db_session.commit()
    db_session.refresh(scene_100)
    assert scene_100.cloud_cover == 100.0

    # Test invalid value > 100
    image_invalid = Image(
        product_id=f"S2A_CLOUD_INVALID_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/invalid.tif",
    )
    db_session.add(image_invalid)
    db_session.commit()

    scene_invalid = Scene(
        image_id=image_invalid.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/cloud_invalid.tif",
        cloud_cover=101.0,
        data_coverage=50.0,
    )
    db_session.add(scene_invalid)

    with pytest.raises(sa_exc.IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_scene_data_coverage_validation(db_session: Session) -> None:
    """Test that data_coverage must be between 0 and 100."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create images for testing
    image_valid = Image(
        product_id=f"S2A_COVERAGE_VALID_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/valid.tif",
    )
    db_session.add(image_valid)
    db_session.commit()

    # Test valid value
    scene_valid = Scene(
        image_id=image_valid.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/coverage_valid.tif",
        data_coverage=75.5,
    )
    db_session.add(scene_valid)
    db_session.commit()
    db_session.refresh(scene_valid)
    assert scene_valid.data_coverage == 75.5

    # Test invalid value > 100
    image_invalid = Image(
        product_id=f"S2A_COVERAGE_INVALID_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/invalid.tif",
    )
    db_session.add(image_invalid)
    db_session.commit()

    scene_invalid = Scene(
        image_id=image_invalid.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/coverage_invalid.tif",
        data_coverage=150.0,
    )
    db_session.add(scene_invalid)

    with pytest.raises(sa_exc.IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_scene_image_relationship(db_session: Session) -> None:
    """Test the relationship between Scene and Image."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_RELATIONSHIP_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create multiple scenes for the same image
    scene_1 = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/scene_1.tif",
        data_coverage=100.0,
    )
    scene_2 = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/scene_2.tif",
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.commit()
    db_session.refresh(image)

    # Check relationship
    assert len(image.scenes) == 2
    assert scene_1 in image.scenes
    assert scene_2 in image.scenes


def test_scene_monitoring_aoi_relationship(db_session: Session) -> None:
    """Test the relationship between Scene and MonitoringAOI."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create images
    image_1 = Image(
        product_id=f"S2A_MONITORING_REL_1_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/image1.tif",
    )
    image_2 = Image(
        product_id=f"S2A_MONITORING_REL_2_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
        url="https://example.com/image2.tif",
    )
    db_session.add(image_1)
    db_session.add(image_2)
    db_session.commit()

    # Create scenes for the monitoring AOI
    scene_1 = Scene(
        image_id=image_1.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/mon_scene_1.tif",
        data_coverage=100.0,
    )
    scene_2 = Scene(
        image_id=image_2.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/mon_scene_2.tif",
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.commit()
    db_session.refresh(monitoring_aoi)

    # Check relationship
    assert len(monitoring_aoi.scenes) == 2
    assert scene_1 in monitoring_aoi.scenes
    assert scene_2 in monitoring_aoi.scenes


def test_cascade_delete_image_scene(db_session: Session) -> None:
    """Test that deleting an image cascades to delete its scenes."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_CASCADE_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/cascade.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/cascade_scene.tif",
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()

    scene_id = scene.id

    # Delete image
    db_session.delete(image)
    db_session.commit()

    # Verify scene is deleted
    result = db_session.get(Scene, scene_id)
    assert result is None


def test_cascade_delete_monitoring_aoi_scene(db_session: Session) -> None:
    """Test that deleting a monitoring AOI cascades to delete its scenes."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_CASCADE_MON_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/cascade_mon.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/cascade_mon_scene.tif",
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()

    scene_id = scene.id

    # Delete monitoring AOI
    db_session.delete(monitoring_aoi)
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
        data_coverage=100.0,
    )
    db_session.add(scene)

    with pytest.raises(sa_exc.IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_scene_update_flags(db_session: Session) -> None:
    """Test updating the processed flag."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_UPDATE_FLAGS_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/update_flags.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/update_flags.tif",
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


def test_query_scenes_by_monitoring_aoi(db_session: Session) -> None:
    """Test querying scenes by monitoring_aoi_id."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create two monitorings
    monitoring_1 = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Monitoring 1",
        active=True,
    )
    monitoring_2 = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Monitoring 2",
        active=True,
    )
    db_session.add(monitoring_1)
    db_session.add(monitoring_2)
    db_session.commit()

    # Create monitoring AOIs
    monitoring_aoi_1 = MonitoringAOI(
        monitoring_id=monitoring_1.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    monitoring_aoi_2 = MonitoringAOI(
        monitoring_id=monitoring_2.id,
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
    )
    db_session.add(monitoring_aoi_1)
    db_session.add(monitoring_aoi_2)

    # Create image
    image = Image(
        product_id=f"S2A_QUERY_MON_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/query_mon.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scenes for different monitoring AOIs
    scene_1 = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi_1.id,
        file_path="s3://bucket/scenes/query_mon_1.tif",
        data_coverage=100.0,
    )
    scene_2 = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi_2.id,
        file_path="s3://bucket/scenes/query_mon_2.tif",
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.commit()

    # Query scenes for monitoring_aoi_1
    statement = select(Scene).where(Scene.monitoring_aoi_id == monitoring_aoi_1.id)
    results = db_session.exec(statement).all()

    assert len(results) == 1
    assert results[0].monitoring_aoi_id == monitoring_aoi_1.id


def test_query_unprocessed_scenes(db_session: Session) -> None:
    """Test querying unprocessed scenes."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create images
    image_1 = Image(
        product_id=f"S2A_UNPROCESSED_1_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/unprocessed_1.tif",
    )
    image_2 = Image(
        product_id=f"S2A_UNPROCESSED_2_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
        url="https://example.com/unprocessed_2.tif",
    )
    db_session.add(image_1)
    db_session.add(image_2)
    db_session.commit()

    # Create unprocessed and processed scenes
    scene_unprocessed = Scene(
        image_id=image_1.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/unprocessed.tif",
        data_coverage=100.0,
        processed=False,
    )
    scene_processed = Scene(
        image_id=image_2.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/processed.tif",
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


def test_scene_timestamps(db_session: Session) -> None:
    """Test that scene timestamps are set correctly."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_TIMESTAMPS_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/timestamps.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/timestamps.tif",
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


def test_delete_scene(db_session: Session) -> None:
    """Test deleting a scene."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_DELETE_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/delete.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path="s3://bucket/scenes/delete.tif",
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


def test_scene_file_path_max_length(db_session: Session) -> None:
    """Test that file_path respects max_length=1000."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create monitoring AOI
    monitoring_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(monitoring_aoi)

    # Create image
    image = Image(
        product_id=f"S2A_MAX_LENGTH_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        url="https://example.com/maxlength.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene with max length file_path (1000 chars)
    long_path = "s3://bucket/" + "a" * 988  # Total = 1000
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=monitoring_aoi.id,
        file_path=long_path,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    assert len(scene.file_path) == 1000
