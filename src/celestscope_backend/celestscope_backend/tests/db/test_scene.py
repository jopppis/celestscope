"""Tests for scene CRUD operations."""

import time
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from celestscope_backend.models.image import Image
from celestscope_backend.models.monitoring import MonitoringAOI
from celestscope_backend.models.scene import Scene
from celestscope_backend.models.scene_image import SceneImage
from celestscope_backend.tests.testing_utils.constants import (
    TEST_GEOMETRY,
    TEST_GEOMETRY_ALT,
)


def test_create_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test creating a scene."""
    # Create scene
    scene = Scene(
        datatake_id="test_datatake_create",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/scene_123.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=15.5,
        data_coverage=95.0,
        processed=False,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.id is not None
    assert scene.datatake_id == "test_datatake_create"
    assert scene.monitoring_aoi_id == test_monitoring_aoi.id
    assert scene.url == "s3://bucket/scenes/scene_123.tif"
    assert scene.cloud_cover == 15.5
    assert scene.data_coverage == 95.0
    assert not scene.processed
    assert scene.created_at is not None
    assert scene.updated_at is not None
    assert len(scene.images) == 1
    assert scene.images[0].id == test_image.id


def test_scene_minimal_creation(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test creating scene with only required fields."""
    # Create scene with minimal fields
    scene = Scene(
        datatake_id="test_datatake_minimal",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/minimal.tif",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    assert scene.id is not None
    assert scene.cloud_cover is None
    assert scene.data_coverage is None
    assert not scene.processed  # Default value


def test_scene_cloud_cover_validation(
    db_session: Session,
    test_image: Image,
    test_image_alt: Image,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test that cloud_cover must be between 0 and 100."""
    # Test valid values at boundaries
    scene_0 = Scene(
        datatake_id="test_datatake_cloud_0",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/cloud_0.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=0.0,
        data_coverage=100.0,
    )
    db_session.add(scene_0)
    db_session.flush()
    scene_image_0 = SceneImage(scene_id=scene_0.id, image_id=test_image.id)
    db_session.add(scene_image_0)
    db_session.commit()
    db_session.refresh(scene_0)
    assert scene_0.cloud_cover == 0.0

    scene_100 = Scene(
        datatake_id="test_datatake_cloud_100",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/cloud_100.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=100.0,
        data_coverage=50.0,
    )
    db_session.add(scene_100)
    db_session.flush()
    scene_image_100 = SceneImage(scene_id=scene_100.id, image_id=test_image_alt.id)
    db_session.add(scene_image_100)
    db_session.commit()
    db_session.refresh(scene_100)
    assert scene_100.cloud_cover == 100.0

    # Test invalid value > 100
    scene_invalid = Scene(
        datatake_id="test_datatake_cloud_invalid",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/cloud_invalid.tif",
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
        datatake_id="test_datatake_coverage_valid",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/coverage_valid.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=75.5,
    )
    db_session.add(scene_valid)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene_valid.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene_valid)
    assert scene_valid.data_coverage == 75.5

    # Test invalid value > 100
    scene_invalid = Scene(
        datatake_id="test_datatake_coverage_invalid",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/coverage_invalid.tif",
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
    test_image_alt: Image,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test the many-to-many relationship between Scene and Image."""
    # Create scene with multiple images (mosaicked scene)
    scene = Scene(
        datatake_id="test_datatake_multi_image",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/scene_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()

    # Link both images to the scene
    scene_image_1 = SceneImage(scene_id=scene.id, image_id=test_image.id)
    scene_image_2 = SceneImage(scene_id=scene.id, image_id=test_image_alt.id)
    db_session.add(scene_image_1)
    db_session.add(scene_image_2)
    db_session.commit()
    db_session.refresh(scene)

    # Check relationship
    assert len(scene.images) == 2
    assert test_image in scene.images
    assert test_image_alt in scene.images


def test_scene_monitoring_aoi_relationship(
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_image: Image,
    test_image_alt: Image,
) -> None:
    """Test the relationship between Scene and MonitoringAOI."""
    # Create scenes for the monitoring AOI
    scene_1 = Scene(
        datatake_id="test_datatake_mon_1",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/mon_scene_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    scene_2 = Scene(
        datatake_id="test_datatake_mon_2",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/mon_scene_2.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.flush()
    scene_image_1 = SceneImage(scene_id=scene_1.id, image_id=test_image.id)
    scene_image_2 = SceneImage(scene_id=scene_2.id, image_id=test_image_alt.id)
    db_session.add(scene_image_1)
    db_session.add(scene_image_2)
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
        datatake_id="test_datatake_cascade_image",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/cascade_scene.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()

    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()

    scene_id = scene.id

    # Delete image
    db_session.delete(test_image)
    db_session.commit()

    # Verify scene is deleted (via trigger when SceneImage is removed)
    result = db_session.get(Scene, scene_id)
    assert result is None


def test_cascade_delete_monitoring_aoi_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that deleting a monitoring AOI cascades to delete its scenes."""
    # Create scene
    scene = Scene(
        datatake_id="test_datatake_cascade_mon",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/cascade_mon_scene.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()

    scene_id = scene.id

    # Delete monitoring AOI
    db_session.delete(test_monitoring_aoi)
    db_session.commit()

    # Verify scene is deleted
    result = db_session.get(Scene, scene_id)
    assert result is None


def test_scene_update_flags(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test updating the processed flag."""
    # Create scene
    scene = Scene(
        datatake_id="test_datatake_flags",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/update_flags.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    assert not scene.processed

    # Update processed flag
    scene.processed = True
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)
    assert scene.processed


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
        datatake_id="test_datatake_query_1",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/query_mon_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    scene_2 = Scene(
        datatake_id="test_datatake_query_2",
        monitoring_aoi_id=test_monitoring_aoi_alt.id,
        url="s3://bucket/scenes/query_mon_2.tif",
        geometry=TEST_GEOMETRY_ALT,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.add(scene_2)
    db_session.flush()
    scene_image_1 = SceneImage(scene_id=scene_1.id, image_id=test_image.id)
    scene_image_2 = SceneImage(scene_id=scene_2.id, image_id=test_image_alt.id)
    db_session.add(scene_image_1)
    db_session.add(scene_image_2)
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
        datatake_id="test_datatake_unprocessed",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/unprocessed.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=False,
    )
    scene_processed = Scene(
        datatake_id="test_datatake_processed",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/processed.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=True,
    )
    db_session.add(scene_unprocessed)
    db_session.add(scene_processed)
    db_session.flush()
    scene_image_1 = SceneImage(scene_id=scene_unprocessed.id, image_id=test_image.id)
    scene_image_2 = SceneImage(scene_id=scene_processed.id, image_id=test_image_alt.id)
    db_session.add(scene_image_1)
    db_session.add(scene_image_2)
    db_session.commit()

    # Query only unprocessed scenes
    statement = select(Scene).where(Scene.processed == False)
    results = db_session.exec(statement).all()

    # Should include our unprocessed scene
    assert any(s.id == scene_unprocessed.id for s in results)
    assert all(not s.processed for s in results)
    assert len(results) == 1


def test_scene_timestamps(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that scene timestamps are set correctly."""
    # Create scene
    scene = Scene(
        datatake_id="test_datatake_timestamps",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/timestamps.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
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
        datatake_id="test_datatake_updated_at",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/update_test.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=False,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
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
        datatake_id="test_datatake_delete",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/delete.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()

    scene_id = scene.id

    # Delete the scene
    db_session.delete(scene)
    db_session.commit()

    # Verify scene is deleted
    result = db_session.get(Scene, scene_id)
    assert result is None


def test_scene_url_max_length(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that url respects max_length=1000."""
    # Create scene with max length url (1000 chars)
    long_path = "s3://bucket/" + "a" * 988  # Total = 1000
    scene = Scene(
        datatake_id="test_datatake_url_length",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url=long_path,
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    assert len(scene.url) == 1000


def test_unique_constraint_datatake_monitoring_aoi(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that the unique constraint on (datatake_id, monitoring_aoi_id) is enforced."""
    # Create first scene
    scene_1 = Scene(
        datatake_id="test_datatake_unique",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/unique_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.flush()
    scene_image_1 = SceneImage(scene_id=scene_1.id, image_id=test_image.id)
    db_session.add(scene_image_1)
    db_session.commit()
    db_session.refresh(scene_1)

    # Try to create duplicate scene with same datatake_id and monitoring_aoi_id
    scene_2 = Scene(
        datatake_id="test_datatake_unique",  # Same datatake_id
        monitoring_aoi_id=test_monitoring_aoi.id,  # Same monitoring_aoi_id
        url="s3://bucket/scenes/unique_2.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_2)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
