"""Tests for interpretation CRUD operations."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from skyglass_backend.models.image import Image
from skyglass_backend.models.interpretation import Interpretation
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI, MonitoringType
from skyglass_backend.models.scene import Scene
from skyglass_backend.models.user import User, UserRole
from skyglass_backend.tests.testing_utils.utils import random_email, random_lower_string

# Test geometry constants
TEST_GEOMETRY = "POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))"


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
def test_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> Scene:
    """Create a test scene."""
    scene = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/scene_123.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=15.5,
        data_coverage=95.0,
        processed=True,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)
    return scene


def test_create_interpretation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test creating an interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="The scene shows significant changes in land use.",
        alert_triggered=True,
        confidence=0.95,
        model_name="gpt-4o",
        prompt_version="v1.0",
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    assert interpretation.id is not None
    assert interpretation.scene_id == test_scene.id
    assert interpretation.monitoring_aoi_id == test_monitoring_aoi.id
    assert interpretation.interpretation_text == "The scene shows significant changes in land use."
    assert interpretation.alert_triggered is True
    assert interpretation.confidence == 0.95
    assert interpretation.model_name == "gpt-4o"
    assert interpretation.prompt_version == "v1.0"
    assert interpretation.created_at is not None


def test_interpretation_minimal_creation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test creating interpretation with only required fields."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Minimal interpretation text.",
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    assert interpretation.id is not None
    assert interpretation.alert_triggered is False  # Default value
    assert interpretation.confidence is None
    assert interpretation.model_name is None
    assert interpretation.prompt_version is None


def test_interpretation_confidence_validation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that confidence must be between 0 and 1."""
    # Test valid value at boundary
    interpretation_valid = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Valid confidence.",
        confidence=1.0,
    )
    db_session.add(interpretation_valid)
    db_session.commit()
    db_session.refresh(interpretation_valid)
    assert interpretation_valid.confidence == 1.0

    # Test invalid value > 1
    interpretation_invalid = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Invalid confidence.",
        confidence=1.5,
    )
    db_session.add(interpretation_invalid)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_interpretation_scene_relationship(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test the relationship between Interpretation and Scene."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Scene interpretation.",
        alert_triggered=False,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(test_scene)

    # Check relationship
    assert test_scene.interpretation is not None
    assert test_scene.interpretation.id == interpretation.id


def test_interpretation_monitoring_aoi_relationship(
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_image: Image,
) -> None:
    """Test the relationship between Interpretation and MonitoringAOI."""
    # Create two scenes for the same monitoring AOI
    scene_1 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/scene_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.commit()
    db_session.refresh(scene_1)

    # Create interpretation for scene_1
    interpretation_1 = Interpretation(
        scene_id=scene_1.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Interpretation 1.",
    )
    db_session.add(interpretation_1)
    db_session.commit()
    db_session.refresh(test_monitoring_aoi)

    # Check relationship
    assert len(test_monitoring_aoi.interpretations) >= 1
    assert interpretation_1 in test_monitoring_aoi.interpretations


def test_cascade_delete_scene_interpretation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that deleting a scene cascades to delete its interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Cascade test.",
    )
    db_session.add(interpretation)
    db_session.commit()

    interpretation_id = interpretation.id

    # Delete scene
    db_session.delete(test_scene)
    db_session.commit()

    # Verify interpretation is deleted
    result = db_session.get(Interpretation, interpretation_id)
    assert result is None


def test_cascade_delete_monitoring_aoi_interpretation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that deleting a monitoring AOI cascades to delete its interpretations."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Cascade test.",
    )
    db_session.add(interpretation)
    db_session.commit()

    interpretation_id = interpretation.id

    # Delete monitoring AOI
    db_session.delete(test_monitoring_aoi)
    db_session.commit()

    # Verify interpretation is deleted
    result = db_session.get(Interpretation, interpretation_id)
    assert result is None


def test_interpretation_foreign_key_constraints(db_session: Session) -> None:
    """Test that foreign key constraints are enforced."""
    interpretation = Interpretation(
        scene_id=uuid.uuid4(),  # Random UUID that doesn't exist
        monitoring_aoi_id=uuid.uuid4(),  # Random UUID that doesn't exist
        interpretation_text="Invalid interpretation.",
    )
    db_session.add(interpretation)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_interpretation_text_max_length(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that interpretation_text respects max_length=5000."""
    long_text = "a" * 5000
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text=long_text,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    assert len(interpretation.interpretation_text) == 5000


def test_unique_scene_constraint(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that the unique constraint on scene_id is enforced."""
    # Create first interpretation
    interpretation_1 = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="First interpretation.",
    )
    db_session.add(interpretation_1)
    db_session.commit()
    db_session.refresh(interpretation_1)

    # Try to create duplicate interpretation for same scene
    interpretation_2 = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Second interpretation.",
    )
    db_session.add(interpretation_2)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_query_interpretations_by_alert_triggered(
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_image: Image,
) -> None:
    """Test querying interpretations by alert_triggered flag."""
    # Create scenes and interpretations
    scene_1 = Scene(
        image_id=test_image.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        file_path="s3://bucket/scenes/alert_1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene_1)
    db_session.commit()
    db_session.refresh(scene_1)

    interpretation_alert = Interpretation(
        scene_id=scene_1.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Alert triggered.",
        alert_triggered=True,
    )
    db_session.add(interpretation_alert)
    db_session.commit()

    # Query only interpretations with alerts
    statement = select(Interpretation).where(Interpretation.alert_triggered == True)  # noqa: E712
    results = db_session.exec(statement).all()

    assert len(results) >= 1
    assert all(i.alert_triggered is True for i in results)


def test_delete_interpretation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test deleting an interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="To be deleted.",
    )
    db_session.add(interpretation)
    db_session.commit()

    interpretation_id = interpretation.id

    # Delete the interpretation
    db_session.delete(interpretation)
    db_session.commit()

    # Verify interpretation is deleted
    result = db_session.get(Interpretation, interpretation_id)
    assert result is None


def test_interpretation_timestamp(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that interpretation timestamp is set correctly."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Timestamp test.",
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    assert interpretation.created_at is not None

    # Verify timestamp is recent (within last minute)
    now = datetime.now(UTC)
    created_at = (
        interpretation.created_at.replace(tzinfo=UTC)
        if interpretation.created_at.tzinfo is None
        else interpretation.created_at
    )
    time_diff = (now - created_at).total_seconds()
    assert 0 <= time_diff < 60
