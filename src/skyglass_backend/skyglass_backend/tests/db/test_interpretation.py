"""Tests for interpretation CRUD operations."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from skyglass_backend.models.image import Image
from skyglass_backend.models.interpretation import Interpretation
from skyglass_backend.models.monitoring import MonitoringAOI
from skyglass_backend.models.scene import Scene

# Test geometry constants
TEST_GEOMETRY = "POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))"


def test_create_interpretation(db_session: Session, test_scene: Scene) -> None:
    """Test creating an interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-4x",
        prompt_version="v0.1",
        interpretation_text="The scene shows significant changes in land use.",
        alert_triggered=True,
        confidence=0.95,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    assert interpretation.id is not None
    assert interpretation.scene_id == test_scene.id
    assert (
        interpretation.interpretation_text
        == "The scene shows significant changes in land use."
    )
    assert interpretation.alert_triggered is True
    assert interpretation.confidence == 0.95
    assert interpretation.model_name == "gpt-4o"
    assert interpretation.prompt_version == "v1.0"
    assert interpretation.created_at is not None


def test_interpretation_minimal_creation(
    db_session: Session, test_scene: Scene
) -> None:
    """Test creating interpretation with only required fields."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        interpretation_text="Minimal interpretation text.",
        model_name="gpt-5a",
        prompt_version="v1.1",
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
        model_name="gpt-5a",
        prompt_version="v1.1",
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
        model_name="gpt-5a",
        prompt_version="v1.1",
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
        model_name="gpt-5a",
        prompt_version="v1.1",
        interpretation_text="Scene interpretation.",
        alert_triggered=False,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(test_scene)

    # Check relationship
    assert test_scene.interpretation is not None
    assert test_scene.interpretation.id == interpretation.id


def test_cascade_delete_scene_interpretation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test that deleting a scene cascades to delete its interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-5a",
        prompt_version="v1.1",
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


def test_interpretation_foreign_key_constraints(db_session: Session) -> None:
    """Test that foreign key constraints are enforced."""
    interpretation = Interpretation(
        scene_id=uuid.uuid4(),  # Random UUID that doesn't exist
        model_name="gpt-5a",
        prompt_version="v1.1",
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
        model_name="gpt-5a",
        prompt_version="v1.1",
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
        model_name="gpt-5a",
        prompt_version="v1.1",
        interpretation_text="First interpretation.",
    )
    db_session.add(interpretation_1)
    db_session.commit()
    db_session.refresh(interpretation_1)

    # Try to create duplicate interpretation for same scene
    interpretation_2 = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-5a",
        prompt_version="v1.1",
        interpretation_text="Second interpretation.",
    )
    db_session.add(interpretation_2)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_query_interpretations_by_alert_triggered(
    db_session: Session,
    test_scene: Scene,
    test_scene_alt: Scene,
    test_image: Image,
) -> None:
    """Test querying interpretations by alert_triggered flag."""
    # Create scenes and interpretations
    interpretation_alert = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-5a",
        prompt_version="v1.1",
        interpretation_text="Alert triggered.",
        alert_triggered=True,
    )
    db_session.add(interpretation_alert)
    db_session.commit()

    interpretation_no_alert = Interpretation(
        scene_id=test_scene_alt.id,
        model_name="gpt-5a",
        prompt_version="v1.1",
        interpretation_text="No alert.",
        alert_triggered=False,
    )
    db_session.add(interpretation_no_alert)
    db_session.commit()

    # Query only interpretations with alerts
    statement = select(Interpretation).where(Interpretation.alert_triggered)
    results = db_session.exec(statement).all()

    assert len(results) == 1
    assert all(i.alert_triggered is True for i in results)
    assert results[0].id == interpretation_alert.id


def test_delete_interpretation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test deleting an interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-5a",
        prompt_version="v1.1",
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


def test_interpretation_timestamp(db_session: Session, test_scene: Scene) -> None:
    """Test that interpretation timestamp is set correctly."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-5a",
        prompt_version="v1.1",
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
