"""Tests for audit log cleanup job service."""

from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from celestscope_backend.models.audit_log import AuditEventType, AuditLog, AuditOutcome
from celestscope_backend.services.audit_log_cleanup_job import (
    AUDIT_LOG_RETENTION_DAYS,
    AuditLogCleanupJobService,
)


def test_cleanup_deletes_old_audit_logs(db_session: Session) -> None:
    """Test that cleanup job deletes audit logs older than retention period."""
    # Create an old audit log (older than 2 years)
    old_log = AuditLog(
        event_type=AuditEventType.LOGIN_SUCCESS,
        outcome=AuditOutcome.SUCCESS,
        created_at=datetime.now(UTC) - timedelta(days=AUDIT_LOG_RETENTION_DAYS + 1),
    )
    db_session.add(old_log)
    db_session.commit()
    old_log_id = old_log.id

    # Run cleanup
    cleanup_service = AuditLogCleanupJobService()
    cleanup_service.run(db_session)

    # Verify old log was deleted
    deleted_log = db_session.get(AuditLog, old_log_id)
    assert deleted_log is None


def test_cleanup_preserves_recent_audit_logs(db_session: Session) -> None:
    """Test that cleanup job preserves audit logs within retention period."""
    # Create a recent audit log (within 2 years)
    recent_log = AuditLog(
        event_type=AuditEventType.LOGIN_SUCCESS,
        outcome=AuditOutcome.SUCCESS,
        created_at=datetime.now(UTC) - timedelta(days=AUDIT_LOG_RETENTION_DAYS - 1),
    )
    db_session.add(recent_log)
    db_session.commit()
    recent_log_id = recent_log.id

    # Run cleanup
    cleanup_service = AuditLogCleanupJobService()
    cleanup_service.run(db_session)

    # Verify recent log was NOT deleted
    preserved_log = db_session.get(AuditLog, recent_log_id)
    assert preserved_log is not None
    assert preserved_log.id == recent_log_id


def test_cleanup_handles_mixed_logs(db_session: Session) -> None:
    """Test that cleanup correctly handles a mix of old and recent logs."""
    # Create old log
    old_log = AuditLog(
        event_type=AuditEventType.LOGIN_FAILED,
        outcome=AuditOutcome.FAILURE,
        created_at=datetime.now(UTC) - timedelta(days=AUDIT_LOG_RETENTION_DAYS + 100),
    )
    db_session.add(old_log)

    # Create recent log
    recent_log = AuditLog(
        event_type=AuditEventType.PASSWORD_CHANGED,
        outcome=AuditOutcome.SUCCESS,
        created_at=datetime.now(UTC) - timedelta(days=30),
    )
    db_session.add(recent_log)
    db_session.commit()

    old_log_id = old_log.id
    recent_log_id = recent_log.id

    # Run cleanup
    cleanup_service = AuditLogCleanupJobService()
    cleanup_service.run(db_session)

    # Verify old log was deleted, recent was preserved
    assert db_session.get(AuditLog, old_log_id) is None
    assert db_session.get(AuditLog, recent_log_id) is not None


def test_cleanup_handles_no_old_logs(db_session: Session) -> None:
    """Test that cleanup handles case when there are no old logs to delete."""
    # Create only recent logs
    recent_log = AuditLog(
        event_type=AuditEventType.USER_REGISTERED,
        outcome=AuditOutcome.SUCCESS,
        created_at=datetime.now(UTC),
    )
    db_session.add(recent_log)
    db_session.commit()

    # Run cleanup - should not raise
    cleanup_service = AuditLogCleanupJobService()
    cleanup_service.run(db_session)

    # Verify log still exists
    all_logs = db_session.exec(select(AuditLog)).all()
    assert len(all_logs) == 1


def test_cleanup_handles_empty_table(db_session: Session) -> None:
    """Test that cleanup handles empty audit_logs table."""
    # Run cleanup on empty table - should not raise
    cleanup_service = AuditLogCleanupJobService()
    cleanup_service.run(db_session)

    # Verify no errors and table is still empty
    all_logs = db_session.exec(select(AuditLog)).all()
    assert len(all_logs) == 0
