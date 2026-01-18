"""Audit log cleanup job for data retention."""

import time
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, col, delete

from skyglass_backend.core.logging import get_logger
from skyglass_backend.core.metrics import (
    SCHEDULER_JOB_DURATION_SECONDS,
    SCHEDULER_JOB_EXECUTIONS_TOTAL,
)
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models.audit_log import AuditLog

logger = get_logger(__name__)

# Audit logs older than this will be deleted
AUDIT_LOG_RETENTION_DAYS = 730  # 2 years


class AuditLogCleanupJobService:
    """Service for cleaning up old audit logs based on retention policy."""

    def run(self, session: Session | None = None) -> None:
        """Delete audit logs older than the retention period.

        Args:
            session: Optional database session. If not provided, creates one.
        """
        start_time = time.time()
        job_name = "cleanup_old_audit_logs"
        status = "success"

        try:
            logger.info("starting audit log cleanup job")

            if session is None:
                with Session(get_engine()) as new_session:
                    self._cleanup_old_logs(new_session)
            else:
                self._cleanup_old_logs(session)

            logger.info("audit log cleanup job completed")
        except Exception:
            status = "failure"
            raise
        finally:
            duration = time.time() - start_time
            SCHEDULER_JOB_DURATION_SECONDS.labels(job_name=job_name).observe(duration)
            SCHEDULER_JOB_EXECUTIONS_TOTAL.labels(
                job_name=job_name, status=status
            ).inc()

    def _cleanup_old_logs(self, session: Session) -> None:
        """Delete audit logs older than the retention period.

        Args:
            session: Database session.
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=AUDIT_LOG_RETENTION_DAYS)

        # Delete old logs
        result = session.exec(
            delete(AuditLog).where(col(AuditLog.created_at) < cutoff_date)
        )
        deleted_count = result.rowcount
        session.commit()

        if deleted_count > 0:
            logger.info(
                "deleted old audit logs",
                deleted_count=deleted_count,
                cutoff_date=str(cutoff_date.date()),
            )
        else:
            logger.info("no audit logs to delete")
