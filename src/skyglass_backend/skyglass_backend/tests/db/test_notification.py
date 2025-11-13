"""Tests for notification CRUD operations."""

import time
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from skyglass_backend.models.interpretation import Interpretation
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI
from skyglass_backend.models.notification import DeliveryStatus, Notification
from skyglass_backend.models.scene import Scene
from skyglass_backend.models.user import User


def test_create_notification(
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    test_scene: Scene,
    test_interpretation: Interpretation,
) -> None:
    """Test creating a notification."""
    notification = Notification(
        interpretation_id=test_interpretation.id,
        email_subject="Alert: Changes Detected",
        email_body="Your monitoring detected changes in the area.",
        delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.id is not None
    assert notification.interpretation_id == test_interpretation.id
    assert notification.email_subject == "Alert: Changes Detected"
    assert notification.delivery_status == DeliveryStatus.PENDING
    assert notification.created_at is not None
    assert notification.updated_at is not None
    assert notification.sent_at is None
    assert notification.failed_at is None

    assert notification.interpretation.id == test_interpretation.id
    assert notification.interpretation.scene.id == test_scene.id
    assert notification.interpretation.scene.monitoring_aoi.id == test_monitoring_aoi.id
    assert (
        notification.interpretation.scene.monitoring_aoi.monitoring.id
        == test_monitoring.id
    )
    assert (
        notification.interpretation.scene.monitoring_aoi.monitoring.user.id
        == test_user.id
    )


def test_notification_minimal_creation(
    db_session: Session,
    test_interpretation: Interpretation,
) -> None:
    """Test creating notification with only required fields."""
    notification = Notification(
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
    assert notification_sent.sent_at is not None
    assert notification_sent.failed_at is None


def test_notification_user_relationship(
    db_session: Session,
    test_user: User,
    test_interpretation: Interpretation,
) -> None:
    """Test the relationship between Notification and User."""
    notification = Notification(
        interpretation_id=test_interpretation.id,
        email_subject="Relationship Test",
        email_body="Body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(test_user)

    # Check relationship
    user_notification = (
        test_user.monitorings[0].aois[0].scenes[0].interpretation.notification
    )
    assert user_notification == notification


def test_notification_interpretation_relationship(
    db_session: Session,
    test_interpretation: Interpretation,
) -> None:
    """Test the relationship between Notification and Interpretation."""
    notification = Notification(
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
    test_interpretation: Interpretation,
) -> None:
    """Test that deleting a user cascades to delete notifications."""
    notification = Notification(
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


def test_cascade_delete_interpretation_notification(
    db_session: Session,
    test_interpretation: Interpretation,
) -> None:
    """Test that deleting an interpretation cascades to delete its notification."""
    notification = Notification(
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
        interpretation_id=uuid.uuid4(),  # Random UUID that doesn't exist
        email_subject="Invalid Test",
        email_body="Body",
    )
    db_session.add(notification)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_notification_update_delivery_status(
    db_session: Session, test_interpretation: Interpretation
) -> None:
    """Test updating notification delivery status."""
    notification = Notification(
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
    db_session: Session, test_interpretation: Interpretation
) -> None:
    """Test updating notification to failed status."""
    notification = Notification(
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


def test_query_notifications_by_delivery_status(
    db_session: Session,
    test_interpretation: Interpretation,
    test_interpretation_alt: Interpretation,
) -> None:
    """Test querying notifications by delivery_status."""
    notification = Notification(
        interpretation_id=test_interpretation.id,
        email_subject="Query Test",
        email_body="Body",
        delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()

    notification_alt = Notification(
        interpretation_id=test_interpretation_alt.id,
        email_subject="Query Test Alt",
        email_body="Body",
        delivery_status=DeliveryStatus.SENT,
    )
    db_session.add(notification_alt)
    db_session.commit()

    # Query only pending notifications
    statement = select(Notification).where(
        Notification.delivery_status == DeliveryStatus.PENDING
    )
    results = db_session.exec(statement).all()

    assert len(results) == 1
    assert results[0] == notification


def test_notification_timestamps(
    db_session: Session, test_interpretation: Interpretation
) -> None:
    """Test that notification timestamps are set correctly."""
    notification = Notification(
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


def test_notification_updated_at_changes_on_update(
    db_session: Session, test_notification: Notification
) -> None:
    """Test that updated_at is automatically updated when monitoring is modified."""
    original_updated_at = test_notification.updated_at
    original_created_at = test_notification.created_at

    # Wait a bit to ensure timestamp difference
    time.sleep(0.1)

    # Update monitoring
    test_notification.delivery_status = DeliveryStatus.SENT
    db_session.add(test_notification)
    db_session.commit()
    db_session.refresh(test_notification)

    # updated_at should have changed (trigger fires on commit)
    assert test_notification.updated_at > original_updated_at
    # created_at should remain unchanged
    assert test_notification.created_at == original_created_at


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
