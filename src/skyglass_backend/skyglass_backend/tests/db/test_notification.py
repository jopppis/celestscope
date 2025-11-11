"""Tests for notification CRUD operations."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import exc as sa_exc
from sqlmodel import Session, select

from skyglass_backend.models.monitoring import Monitoring, MonitoringType
from skyglass_backend.models.notification import DeliveryStatus, Notification
from skyglass_backend.models.user import User, UserRole
from skyglass_backend.tests.testing_utils.utils import random_email, random_lower_string


def test_create_notification(db_session: Session) -> None:
    """Test creating a notification."""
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

    # Create notification
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Alert: Change detected",
        email_body="We detected a change in your monitoring area.",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.id is not None
    assert notification.user_id == user.id
    assert notification.monitoring_id == monitoring.id
    assert notification.email_subject == "Alert: Change detected"
    assert notification.email_body == "We detected a change in your monitoring area."
    assert notification.delivery_status == DeliveryStatus.PENDING
    assert notification.sent_at is None
    assert notification.interpretation_id is None
    assert notification.error_message is None
    assert notification.created_at is not None
    assert notification.updated_at is not None


def test_notification_delivery_status_default(db_session: Session) -> None:
    """Test that notification delivery_status defaults to PENDING."""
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

    # Create notification without specifying delivery_status
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.delivery_status == DeliveryStatus.PENDING


def test_notification_update_delivery_status(db_session: Session) -> None:
    """Test updating notification delivery status."""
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

    # Create notification
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.delivery_status == DeliveryStatus.PENDING
    assert notification.sent_at is None

    # Update to SENT
    notification.delivery_status = DeliveryStatus.SENT
    notification.sent_at = datetime.now(UTC)
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.delivery_status == DeliveryStatus.SENT
    assert notification.sent_at is not None


def test_notification_user_relationship(db_session: Session) -> None:
    """Test the relationship between User and Notification."""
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

    # Create notifications
    notification_1 = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Alert 1",
        email_body="Body 1",
    )
    notification_2 = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Alert 2",
        email_body="Body 2",
    )
    db_session.add(notification_1)
    db_session.add(notification_2)
    db_session.commit()
    db_session.refresh(user)

    # Check relationship
    assert len(user.notifications) >= 2
    assert notification_1 in user.notifications
    assert notification_2 in user.notifications


def test_notification_monitoring_relationship(db_session: Session) -> None:
    """Test the relationship between Monitoring and Notification."""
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

    # Create notifications
    notification_1 = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Alert 1",
        email_body="Body 1",
    )
    notification_2 = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Alert 2",
        email_body="Body 2",
    )
    db_session.add(notification_1)
    db_session.add(notification_2)
    db_session.commit()
    db_session.refresh(monitoring)

    # Check relationship
    assert len(monitoring.notifications) == 2
    assert notification_1 in monitoring.notifications
    assert notification_2 in monitoring.notifications


def test_cascade_delete_user_notification(db_session: Session) -> None:
    """Test that deleting a user cascades to delete their notifications."""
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

    # Create notification
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
    )
    db_session.add(notification)
    db_session.commit()

    notification_id = notification.id

    # Delete user
    db_session.delete(user)
    db_session.commit()

    # Verify notification is deleted
    result = db_session.get(Notification, notification_id)
    assert result is None


def test_cascade_delete_monitoring_notification(db_session: Session) -> None:
    """Test that deleting a monitoring cascades to delete its notifications."""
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

    # Create notification
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
    )
    db_session.add(notification)
    db_session.commit()

    notification_id = notification.id

    # Delete monitoring
    db_session.delete(monitoring)
    db_session.commit()

    # Verify notification is deleted
    result = db_session.get(Notification, notification_id)
    assert result is None


def test_notification_foreign_key_constraints(db_session: Session) -> None:
    """Test that foreign key constraints are enforced."""
    import uuid

    # Try to create notification with non-existent user_id and monitoring_id
    notification = Notification(
        user_id=uuid.uuid4(),  # Random UUID that doesn't exist
        monitoring_id=uuid.uuid4(),  # Random UUID that doesn't exist
        email_subject="Test",
        email_body="Test body",
    )
    db_session.add(notification)

    with pytest.raises(sa_exc.IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_query_notifications_by_user(db_session: Session) -> None:
    """Test querying notifications by user."""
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

    # Create monitoring types
    monitoring_type = MonitoringType(
        name=f"Test Type {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)

    # Create monitorings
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

    # Create notifications
    notification_1 = Notification(
        user_id=user_1.id,
        monitoring_id=monitoring_1.id,
        email_subject="User 1 Alert",
        email_body="Body 1",
    )
    notification_2 = Notification(
        user_id=user_2.id,
        monitoring_id=monitoring_2.id,
        email_subject="User 2 Alert",
        email_body="Body 2",
    )
    db_session.add(notification_1)
    db_session.add(notification_2)
    db_session.commit()

    # Query notifications for user 1
    statement = select(Notification).where(Notification.user_id == user_1.id)
    results = db_session.exec(statement).all()

    assert len(results) >= 1
    assert any(n.email_subject == "User 1 Alert" for n in results)
    assert all(n.user_id == user_1.id for n in results)


def test_query_notifications_by_monitoring(db_session: Session) -> None:
    """Test querying notifications by monitoring."""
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

    # Create notifications for monitoring 1
    notification_1 = Notification(
        user_id=user.id,
        monitoring_id=monitoring_1.id,
        email_subject="Alert 1",
        email_body="Body 1",
    )
    notification_2 = Notification(
        user_id=user.id,
        monitoring_id=monitoring_1.id,
        email_subject="Alert 2",
        email_body="Body 2",
    )
    notification_3 = Notification(
        user_id=user.id,
        monitoring_id=monitoring_2.id,
        email_subject="Alert 3",
        email_body="Body 3",
    )
    db_session.add(notification_1)
    db_session.add(notification_2)
    db_session.add(notification_3)
    db_session.commit()

    # Query notifications for monitoring 1
    statement = select(Notification).where(
        Notification.monitoring_id == monitoring_1.id
    )
    results = db_session.exec(statement).all()

    assert len(results) == 2
    assert all(n.monitoring_id == monitoring_1.id for n in results)


def test_query_notifications_by_delivery_status(db_session: Session) -> None:
    """Test querying notifications by delivery status."""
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

    # Create notifications with different statuses
    notification_pending = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Pending",
        email_body="Body",
        delivery_status=DeliveryStatus.PENDING,
    )
    notification_sent = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Sent",
        email_body="Body",
        delivery_status=DeliveryStatus.SENT,
        sent_at=datetime.now(UTC),
    )
    notification_failed = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Failed",
        email_body="Body",
        delivery_status=DeliveryStatus.FAILED,
        error_message="SMTP error",
    )
    db_session.add(notification_pending)
    db_session.add(notification_sent)
    db_session.add(notification_failed)
    db_session.commit()

    # Query pending notifications
    statement = select(Notification).where(
        Notification.delivery_status == DeliveryStatus.PENDING
    )
    results = db_session.exec(statement).all()

    assert any(n.email_subject == "Pending" for n in results)
    assert all(n.delivery_status == DeliveryStatus.PENDING for n in results)


def test_query_notifications_by_sent_at(db_session: Session) -> None:
    """Test querying notifications by sent_at timestamp."""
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

    # Create notifications
    old_date = datetime(2023, 1, 1, tzinfo=UTC)
    recent_date = datetime.now(UTC)

    notification_old = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Old",
        email_body="Body",
        delivery_status=DeliveryStatus.SENT,
        sent_at=old_date,
    )
    notification_recent = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Recent",
        email_body="Body",
        delivery_status=DeliveryStatus.SENT,
        sent_at=recent_date,
    )
    db_session.add(notification_old)
    db_session.add(notification_recent)
    db_session.commit()

    # Query notifications sent after a certain date
    cutoff_date = datetime(2023, 6, 1, tzinfo=UTC)
    statement = select(Notification).where(Notification.sent_at >= cutoff_date)
    results = db_session.exec(statement).all()

    # Should include recent but not old
    assert any(n.email_subject == "Recent" for n in results)
    assert all(
        n.sent_at is None or n.sent_at >= cutoff_date for n in results if n.sent_at
    )


def test_notification_error_message(db_session: Session) -> None:
    """Test that error messages are stored for failed notifications."""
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

    # Create failed notification with error message
    error_msg = "SMTP connection failed: Connection timeout"
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
        delivery_status=DeliveryStatus.FAILED,
        error_message=error_msg,
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.delivery_status == DeliveryStatus.FAILED
    assert notification.error_message == error_msg


def test_notification_timestamps(db_session: Session) -> None:
    """Test that notification timestamps are set correctly."""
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

    # Create notification
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.created_at is not None
    assert notification.updated_at is not None
    # Timestamps should be very close
    time_diff = (notification.updated_at - notification.created_at).total_seconds()
    assert abs(time_diff) < 1


def test_notification_field_max_lengths(db_session: Session) -> None:
    """Test that string fields respect max lengths."""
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

    # Test email_subject max length (255)
    long_subject = "A" * 255
    long_body = "B" * 10000
    long_error = "C" * 1000

    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject=long_subject,
        email_body=long_body,
        error_message=long_error,
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert len(notification.email_subject) == 255
    assert len(notification.email_body) == 10000
    assert len(notification.error_message) == 1000


def test_delete_notification(db_session: Session) -> None:
    """Test deleting a notification."""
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

    # Create notification
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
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


def test_notification_interpretation_id_nullable(db_session: Session) -> None:
    """Test that interpretation_id can be null (until interpretation model exists)."""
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

    # Create notification without interpretation_id
    notification = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Test",
        email_body="Test body",
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.interpretation_id is None


def test_notification_all_delivery_statuses(db_session: Session) -> None:
    """Test creating notifications with all possible delivery statuses."""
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

    # Test all delivery statuses
    for status in DeliveryStatus:
        notification = Notification(
            user_id=user.id,
            monitoring_id=monitoring.id,
            email_subject=f"Test {status.value}",
            email_body="Test body",
            delivery_status=status,
        )
        db_session.add(notification)
        db_session.commit()
        db_session.refresh(notification)

        assert notification.delivery_status == status


def test_cascade_delete_user_monitoring_notification_chain(db_session: Session) -> None:
    """Test that deleting user cascades through monitoring to notifications."""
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

    # Create notifications
    notification_1 = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Alert 1",
        email_body="Body 1",
    )
    notification_2 = Notification(
        user_id=user.id,
        monitoring_id=monitoring.id,
        email_subject="Alert 2",
        email_body="Body 2",
    )
    db_session.add(notification_1)
    db_session.add(notification_2)
    db_session.commit()

    notification_1_id = notification_1.id
    notification_2_id = notification_2.id
    monitoring_id = monitoring.id

    # Delete user
    db_session.delete(user)
    db_session.commit()

    # Verify monitoring is deleted
    result = db_session.get(Monitoring, monitoring_id)
    assert result is None

    # Verify notifications are deleted (cascade through monitoring)
    result_notification_1 = db_session.get(Notification, notification_1_id)
    result_notification_2 = db_session.get(Notification, notification_2_id)
    assert result_notification_1 is None
    assert result_notification_2 is None
