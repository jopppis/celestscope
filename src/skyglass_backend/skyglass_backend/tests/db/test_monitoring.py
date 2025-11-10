"""Tests for monitoring CRUD operations."""

import uuid

import pytest
from sqlmodel import Session, select

from skyglass_backend.models.monitoring import (
    Monitoring,
    MonitoringAOI,
    MonitoringType,
)
from skyglass_backend.models.user import User, UserRole
from skyglass_backend.tests.testing_utils.utils import random_email, random_lower_string


def test_create_monitoring_type(db_session: Session) -> None:
    """Test creating a monitoring type."""
    name = "Generic LLM"
    description = "Generic LLM-based monitoring"
    monitoring_type = MonitoringType(name=name, description=description)
    db_session.add(monitoring_type)
    db_session.commit()
    db_session.refresh(monitoring_type)

    assert monitoring_type.id is not None
    assert monitoring_type.name == name
    assert monitoring_type.description == description
    assert monitoring_type.created_at is not None


def test_monitoring_type_unique_name(db_session: Session) -> None:
    """Test that monitoring type names must be unique."""
    name = "Unique Type"
    monitoring_type_1 = MonitoringType(name=name, description="First")
    db_session.add(monitoring_type_1)
    db_session.commit()

    # Try to create another with the same name
    monitoring_type_2 = MonitoringType(name=name, description="Second")
    db_session.add(monitoring_type_2)

    try:
        db_session.commit()
        pytest.fail("Should have raised an integrity error")
    except Exception:
        db_session.rollback()


def test_create_monitoring(db_session: Session) -> None:
    """Test creating a monitoring."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name="Snow Detection", description="Detect snow cover changes"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        description="Test description",
        extra_info="Look for snow cover",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    assert monitoring.id is not None
    assert monitoring.user_id == user.id
    assert monitoring.monitoring_type_id == monitoring_type.id
    assert monitoring.name == "Test Monitoring"
    assert monitoring.active is True
    assert monitoring.created_at is not None
    assert monitoring.updated_at is not None


def test_create_monitoring_aoi(db_session: Session) -> None:
    """Test creating a monitoring AOI with PostGIS geometry."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name="Test Type", description="Test monitoring type"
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

    # Create AOI with WKT geometry (a simple polygon)
    wkt_polygon = "POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))"
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry=wkt_polygon,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    assert aoi.id is not None
    assert aoi.monitoring_id == monitoring.id
    assert aoi.created_at is not None
    # Verify geometry is stored
    assert aoi.geometry is not None


def test_monitoring_user_relationship(db_session: Session) -> None:
    """Test the relationship between User and Monitoring."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitorings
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
    db_session.refresh(user)

    # Check relationship
    assert len(user.monitorings) == 2
    assert monitoring_1 in user.monitorings
    assert monitoring_2 in user.monitorings


def test_monitoring_type_relationship(db_session: Session) -> None:
    """Test the relationship between MonitoringType and Monitoring."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
    monitoring_type = MonitoringType(
        name=f"Generic LLM {random_lower_string()}", description="LLM monitoring"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitorings with the same type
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
    db_session.refresh(monitoring_type)

    # Check relationship
    assert len(monitoring_type.monitorings) == 2
    assert monitoring_1 in monitoring_type.monitorings
    assert monitoring_2 in monitoring_type.monitorings


def test_monitoring_aoi_relationship(db_session: Session) -> None:
    """Test the relationship between Monitoring and MonitoringAOI."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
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

    # Create multiple AOIs for the same monitoring
    aoi_1 = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    aoi_2 = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((2 2, 3 2, 3 3, 2 3, 2 2))",
    )
    db_session.add(aoi_1)
    db_session.add(aoi_2)
    db_session.commit()
    db_session.refresh(monitoring)

    # Check relationship
    assert len(monitoring.aois) == 2
    assert aoi_1 in monitoring.aois
    assert aoi_2 in monitoring.aois


def test_cascade_delete_user_monitoring(db_session: Session) -> None:
    """Test that deleting a user cascades to delete their monitorings."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    monitoring_id = monitoring.id

    # Delete user
    db_session.delete(user)
    db_session.commit()

    # Verify monitoring is deleted
    result = db_session.get(Monitoring, monitoring_id)
    assert result is None


def test_cascade_delete_monitoring_aoi(db_session: Session) -> None:
    """Test that deleting a monitoring cascades to delete its AOIs."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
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

    # Create AOI
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(aoi)
    db_session.commit()

    aoi_id = aoi.id

    # Delete monitoring
    db_session.delete(monitoring)
    db_session.commit()

    # Verify AOI is deleted
    result = db_session.get(MonitoringAOI, aoi_id)
    assert result is None


def test_monitoring_foreign_key_constraints(db_session: Session) -> None:
    """Test that foreign key constraints are enforced."""
    # Try to create monitoring with non-existent user_id
    monitoring = Monitoring(
        user_id=uuid.uuid4(),  # Random UUID that doesn't exist
        monitoring_type_id=uuid.uuid4(),  # Random UUID that doesn't exist
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)

    try:
        db_session.commit()
        pytest.fail("Should have raised a foreign key constraint error")
    except Exception:
        db_session.rollback()


def test_monitoring_aoi_foreign_key_constraint(db_session: Session) -> None:
    """Test that AOI foreign key constraint is enforced."""
    # Try to create AOI with non-existent monitoring_id
    aoi = MonitoringAOI(
        monitoring_id=uuid.uuid4(),  # Random UUID that doesn't exist
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(aoi)

    try:
        db_session.commit()
        pytest.fail("Should have raised a foreign key constraint error")
    except Exception:
        db_session.rollback()


def test_monitoring_active_default(db_session: Session) -> None:
    """Test that monitoring active field defaults to True."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitoring without specifying active
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    assert monitoring.active is True


def test_query_monitorings_by_user(db_session: Session) -> None:
    """Test querying monitorings by user."""
    # Create two users
    user_1 = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    user_2 = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user_1)
    db_session.add(user_2)

    # Create monitoring type with unique name
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitorings for each user
    monitoring_1 = Monitoring(
        user_id=user_1.id,
        monitoring_type_id=monitoring_type.id,
        name="User 1 Monitoring",
        active=True,
    )
    monitoring_2 = Monitoring(
        user_id=user_2.id,
        monitoring_type_id=monitoring_type.id,
        name="User 2 Monitoring",
        active=True,
    )
    db_session.add(monitoring_1)
    db_session.add(monitoring_2)
    db_session.commit()

    # Query monitorings for user 1
    statement = select(Monitoring).where(Monitoring.user_id == user_1.id)
    results = db_session.exec(statement).all()

    assert len(results) == 1
    assert results[0].name == "User 1 Monitoring"


def test_query_active_monitorings(db_session: Session) -> None:
    """Test querying active monitorings."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create active and inactive monitorings
    monitoring_active = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Active Monitoring",
        active=True,
    )
    monitoring_inactive = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Inactive Monitoring",
        active=False,
    )
    db_session.add(monitoring_active)
    db_session.add(monitoring_inactive)
    db_session.commit()

    # Query only active monitorings
    statement = select(Monitoring).where(Monitoring.active == True)  # noqa: E712
    results = db_session.exec(statement).all()

    # Should have at least our active monitoring (may have others from other tests)
    assert any(m.name == "Active Monitoring" for m in results)


def test_monitoring_timestamps(db_session: Session) -> None:
    """Test that monitoring timestamps are set correctly."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type with unique name
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    assert monitoring.created_at is not None
    assert monitoring.updated_at is not None
    # Timestamps should be very close
    time_diff = (monitoring.updated_at - monitoring.created_at).total_seconds()
    assert abs(time_diff) < 1


def test_restrict_delete_monitoring_type_with_references(db_session: Session) -> None:
    """Test that deleting a MonitoringType fails when Monitorings reference it."""
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)

    # Create monitoring type
    monitoring_type = MonitoringType(
        name="Protected Type", description="Type with references"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitoring that references this type
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Try to delete the monitoring type (should fail)
    db_session.delete(monitoring_type)
    try:
        db_session.commit()
        pytest.fail("Should have raised a foreign key constraint error")
    except Exception:
        db_session.rollback()

    # Verify the monitoring type still exists
    result = db_session.get(MonitoringType, monitoring_type.id)
    assert result is not None
    assert result.name == "Protected Type"


def test_allow_delete_monitoring_type_without_references(db_session: Session) -> None:
    """Test that deleting a MonitoringType succeeds when no Monitorings reference it."""
    # Create monitoring type
    monitoring_type = MonitoringType(
        name="Unused Type", description="Type without references"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    monitoring_type_id = monitoring_type.id

    # Delete the monitoring type (should succeed)
    db_session.delete(monitoring_type)
    db_session.commit()

    # Verify the monitoring type is deleted
    result = db_session.get(MonitoringType, monitoring_type_id)
    assert result is None
