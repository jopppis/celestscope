"""Tests for monitoring CRUD operations."""

import time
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


def test_monitoring_updated_at_changes_on_update(db_session: Session) -> None:
    """Test that updated_at is automatically updated when monitoring is modified."""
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
    db_session.commit()

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        description="Original description",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    original_updated_at = monitoring.updated_at
    original_created_at = monitoring.created_at

    # Wait a bit to ensure timestamp difference
    time.sleep(0.1)

    # Update monitoring
    monitoring.description = "Updated description"
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    # updated_at should have changed (trigger fires on commit)
    assert monitoring.updated_at > original_updated_at
    # created_at should remain unchanged
    assert monitoring.created_at == original_created_at


def test_monitoring_aoi_timestamps(db_session: Session) -> None:
    """Test that AOI created_at timestamp is set correctly."""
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

    # Create AOI
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    assert aoi.created_at is not None
    # Verify timestamp exists and is reasonable (not more than 1 minute ago)
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    # Make created_at timezone-aware if it isn't already
    created_at = (
        aoi.created_at.replace(tzinfo=UTC)
        if aoi.created_at.tzinfo is None
        else aoi.created_at
    )
    time_diff = (now - created_at).total_seconds()
    assert 0 <= time_diff < 60  # Should be recent


def test_monitoring_name_max_length(db_session: Session) -> None:
    """Test that monitoring name respects max_length=255."""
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
    db_session.commit()

    # Create monitoring with max length name (255 chars)
    long_name = "A" * 255
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name=long_name,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    assert monitoring.name == long_name
    assert len(monitoring.name) == 255


def test_monitoring_description_max_length(db_session: Session) -> None:
    """Test that description respects max_length=1000."""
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
    db_session.commit()

    # Create monitoring with max length description (1000 chars)
    long_description = "B" * 1000
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        description=long_description,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    assert monitoring.description == long_description
    assert len(monitoring.description) == 1000


def test_monitoring_extra_info_max_length(db_session: Session) -> None:
    """Test that extra_info respects max_length=2000."""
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
    db_session.commit()

    # Create monitoring with max length extra_info (2000 chars)
    long_extra_info = "C" * 2000
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Test Monitoring",
        extra_info=long_extra_info,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    assert monitoring.extra_info == long_extra_info
    assert len(monitoring.extra_info) == 2000


def test_monitoring_type_name_max_length(db_session: Session) -> None:
    """Test that monitoring type name respects max_length=100."""
    # Create monitoring type with max length name (100 chars)
    long_name = "D" * 100
    monitoring_type = MonitoringType(name=long_name, description="Test")
    db_session.add(monitoring_type)
    db_session.commit()
    db_session.refresh(monitoring_type)

    assert monitoring_type.name == long_name
    assert len(monitoring_type.name) == 100


def test_monitoring_type_description_max_length(db_session: Session) -> None:
    """Test that monitoring type description respects max_length=500."""
    # Create monitoring type with max length description (500 chars)
    long_description = "E" * 500
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description=long_description
    )
    db_session.add(monitoring_type)
    db_session.commit()
    db_session.refresh(monitoring_type)

    assert monitoring_type.description == long_description
    assert len(monitoring_type.description) == 500


def test_monitoring_minimal_creation(db_session: Session) -> None:
    """Test creating monitoring with only required fields (description and extra_info null)."""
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
    db_session.commit()

    # Create monitoring with only required fields
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Minimal Monitoring",
        # description and extra_info should default to None
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    assert monitoring.id is not None
    assert monitoring.name == "Minimal Monitoring"
    assert monitoring.description is None
    assert monitoring.extra_info is None
    assert monitoring.active is True  # Default value


def test_monitoring_type_description_required(db_session: Session) -> None:
    """Test that monitoring type description is required (not nullable)."""
    # Try to create monitoring type without description
    monitoring_type = MonitoringType(name=f"Test Type {random_lower_string()}")
    db_session.add(monitoring_type)

    try:
        db_session.commit()
        pytest.fail("Should have raised an error for missing description")
    except Exception:
        db_session.rollback()


def test_monitoring_aoi_with_point_geometry(db_session: Session) -> None:
    """Test creating AOI with Point geometry."""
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

    # Create AOI with Point geometry
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="POINT(10.5 20.3)",
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    assert aoi.id is not None
    assert aoi.geometry is not None


def test_monitoring_aoi_with_linestring_geometry(db_session: Session) -> None:
    """Test creating AOI with LineString geometry."""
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

    # Create AOI with LineString geometry
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="LINESTRING(0 0, 1 1, 2 2)",
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    assert aoi.id is not None
    assert aoi.geometry is not None


def test_monitoring_aoi_with_multipolygon_geometry(db_session: Session) -> None:
    """Test creating AOI with MultiPolygon geometry."""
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

    # Create AOI with MultiPolygon geometry
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="MULTIPOLYGON(((0 0, 1 0, 1 1, 0 1, 0 0)), ((2 2, 3 2, 3 3, 2 3, 2 2)))",
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    assert aoi.id is not None
    assert aoi.geometry is not None


def test_monitoring_aoi_invalid_wkt(db_session: Session) -> None:
    """Test that invalid WKT geometry raises an error."""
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

    # Try to create AOI with invalid WKT
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry="INVALID WKT STRING",
    )
    db_session.add(aoi)

    try:
        db_session.commit()
        pytest.fail("Should have raised an error for invalid WKT")
    except Exception:
        db_session.rollback()


def test_user_cannot_access_other_users_monitorings(db_session: Session) -> None:
    """Test that querying by user_id only returns that user's monitorings."""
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

    # Create monitoring type
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # Create monitorings for both users
    monitoring_user1_1 = Monitoring(
        user_id=user_1.id,
        monitoring_type_id=monitoring_type.id,
        name="User 1 Monitoring 1",
        active=True,
    )
    monitoring_user1_2 = Monitoring(
        user_id=user_1.id,
        monitoring_type_id=monitoring_type.id,
        name="User 1 Monitoring 2",
        active=True,
    )
    monitoring_user2_1 = Monitoring(
        user_id=user_2.id,
        monitoring_type_id=monitoring_type.id,
        name="User 2 Monitoring 1",
        active=True,
    )
    db_session.add(monitoring_user1_1)
    db_session.add(monitoring_user1_2)
    db_session.add(monitoring_user2_1)
    db_session.commit()

    # Query monitorings for user 1
    statement = select(Monitoring).where(Monitoring.user_id == user_1.id)
    user1_monitorings = db_session.exec(statement).all()

    # Should only get user 1's monitorings
    assert len(user1_monitorings) == 2
    assert all(m.user_id == user_1.id for m in user1_monitorings)
    assert monitoring_user1_1 in user1_monitorings
    assert monitoring_user1_2 in user1_monitorings
    assert monitoring_user2_1 not in user1_monitorings

    # Query monitorings for user 2
    statement = select(Monitoring).where(Monitoring.user_id == user_2.id)
    user2_monitorings = db_session.exec(statement).all()

    # Should only get user 2's monitorings
    assert len(user2_monitorings) == 1
    assert all(m.user_id == user_2.id for m in user2_monitorings)
    assert monitoring_user2_1 in user2_monitorings
    assert monitoring_user1_1 not in user2_monitorings
    assert monitoring_user1_2 not in user2_monitorings


def test_cascade_delete_user_monitoring_aoi_chain(db_session: Session) -> None:
    """Test that deleting user cascades through monitoring to AOIs."""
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

    # Create AOIs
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

    monitoring_id = monitoring.id
    aoi_1_id = aoi_1.id
    aoi_2_id = aoi_2.id

    # Delete user
    db_session.delete(user)
    db_session.commit()

    # Verify monitoring is deleted
    result = db_session.get(Monitoring, monitoring_id)
    assert result is None

    # Verify AOIs are deleted (cascade through monitoring)
    result_aoi_1 = db_session.get(MonitoringAOI, aoi_1_id)
    result_aoi_2 = db_session.get(MonitoringAOI, aoi_2_id)
    assert result_aoi_1 is None
    assert result_aoi_2 is None
