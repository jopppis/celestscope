"""Tests for notification CRUD operations."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from skyglass_backend.models.image import Image
from skyglass_backend.models.interpretation import Interpretation
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI, MonitoringType
from skyglass_backend.models.notification import DeliveryStatus, Notification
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


@pytest.fixture
def test_interpretation(
    db_session: Session, test_scene: Scene, test_monitoring_aoi: MonitoringAOI
) -> Interpretation:
    """Create a test interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        monitoring_aoi_id=test_monitoring_aoi.id,
        interpretation_text="Significant changes detected.",
        alert_triggered=True,
        confidence=0.95,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)
    return interpretation


def test_create_notification(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test creating a notification."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Alert: Changes Detected",
        email_body="Your monitoring detected changes in the area.",
        delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.id is not None
    assert notification.user_id == test_user.id
    assert notification.monitoring_id == test_monitoring.id
    assert notification.interpretation_id == test_interpretation.id
    assert notification.email_subject == "Alert: Changes Detected"
    assert notification.delivery_status == DeliveryStatus.PENDING
    assert notification.created_at is not None
    assert notification.updated_at is not None
    assert notification.sent_at is None
    assert notification.failed_at is None


def test_notification_minimal_creation(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test creating notification with only required fields."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Test Subject",
        email_body="Test Body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.id is not None
    assert notification.delivery_status == DeliveryStatus.PENDING  # Default value


def test_notification_delivery_status_enum(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test all delivery status enum values."""
    # Test SENT status
    notification_sent = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Sent Test",
        email_body="Body",
        delivery_status=DeliveryStatus.SENT,
        sent_at=datetime.now(UTC),
    )
    db_session.add(notification_sent)
    db_session.commit()
    db_session.refresh(notification_sent)
    assert notification_sent.delivery_status == DeliveryStatus.SENT


def test_notification_user_relationship(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test the relationship between Notification and User."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Relationship Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(test_user)

    # Check relationship
    assert len(test_user.notifications) >= 1
    assert notification in test_user.notifications


def test_notification_monitoring_relationship(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test the relationship between Notification and Monitoring."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Monitoring Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(test_monitoring)

    # Check relationship
    assert len(test_monitoring.notifications) >= 1
    assert notification in test_monitoring.notifications


def test_notification_interpretation_relationship(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test the relationship between Notification and Interpretation."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Interpretation Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(test_interpretation)

    # Check relationship
    assert test_interpretation.notification is not None
    assert test_interpretation.notification.id == notification.id


def test_cascade_delete_user_notification(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that deleting a user cascades to delete notifications."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Cascade Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()

    notification_id = notification.id

    # Delete user
    db_session.delete(test_user)
    db_session.commit()

    # Verify notification is deleted
    result = db_session.get(Notification, notification_id)
    assert result is None


def test_cascade_delete_monitoring_notification(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that deleting a monitoring cascades to delete notifications."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Cascade Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()

    notification_id = notification.id

    # Delete monitoring
    db_session.delete(test_monitoring)
    db_session.commit()

    # Verify notification is deleted
    result = db_session.get(Notification, notification_id)
    assert result is None


def test_cascade_delete_interpretation_notification(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that deleting an interpretation cascades to delete its notification."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Cascade Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()

    notification_id = notification.id

    # Delete interpretation
    db_session.delete(test_interpretation)
    db_session.commit()

    # Verify notification is deleted
    result = db_session.get(Notification, notification_id)
    assert result is None


def test_notification_foreign_key_constraints(db_session: Session) -> None:
    """Test that foreign key constraints are enforced."""
    notification = Notification(
        user_id=uuid.uuid4(),  # Random UUID that doesn't exist
        monitoring_id=uuid.uuid4(),  # Random UUID that doesn't exist
        interpretation_id=uuid.uuid4(),  # Random UUID that doesn't exist
        email_subject="Invalid Test",
        email_body="Body",
    )
    db_session.add(notification)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_notification_update_delivery_status(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test updating notification delivery status."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Update Test",
        email_body="Body",
        delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.delivery_status == DeliveryStatus.PENDING

    # Update status to SENT
    notification.delivery_status = DeliveryStatus.SENT
    notification.sent_at = datetime.now(UTC)
    notification.external_id = "resend_123"
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.delivery_status == DeliveryStatus.SENT
    assert notification.sent_at is not None
    assert notification.external_id == "resend_123"


def test_notification_update_failed_status(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test updating notification to failed status."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Failed Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    # Update status to FAILED
    notification.delivery_status = DeliveryStatus.FAILED
    notification.failed_at = datetime.now(UTC)
    notification.failure_reason = "Invalid email address"
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.delivery_status == DeliveryStatus.FAILED
    assert notification.failed_at is not None
    assert notification.failure_reason == "Invalid email address"


def test_unique_interpretation_constraint(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that the unique constraint on interpretation_id is enforced."""
    # Create first notification
    notification_1 = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="First Notification",
        email_body="Body",
    )
    db_session.add(notification_1)
    db_session.commit()
    db_session.refresh(notification_1)

    # Try to create duplicate notification for same interpretation
    notification_2 = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Second Notification",
        email_body="Body",
    )
    db_session.add(notification_2)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_query_notifications_by_delivery_status(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test querying notifications by delivery_status."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Query Test",
        email_body="Body",
        delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()

    # Query only pending notifications
    statement = select(Notification).where(
        Notification.delivery_status == DeliveryStatus.PENDING
    )
    results = db_session.exec(statement).all()

    assert len(results) >= 1
    assert all(n.delivery_status == DeliveryStatus.PENDING for n in results)


def test_notification_timestamps(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that notification timestamps are set correctly."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Timestamp Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.created_at is not None
    assert notification.updated_at is not None

    # Verify timestamps are recent (within last minute)
    now = datetime.now(UTC)
    created_at = (
        notification.created_at.replace(tzinfo=UTC)
        if notification.created_at.tzinfo is None
        else notification.created_at
    )
    time_diff = (now - created_at).total_seconds()
    assert 0 <= time_diff < 60


def test_delete_notification(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test deleting a notification."""
    notification = Notification(
        user_id=test_user.id,
        monitoring_id=test_monitoring.id,
        interpretation_id=test_interpretation.id,
        email_subject="Delete Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()

    notification_id = notification.id

    # Delete the notification
    db_session.delete(notification)
    db_session.commit()

    # Verify notification is deleted
    result = db_session.get(Notification, notification_id)
    assert result is None
