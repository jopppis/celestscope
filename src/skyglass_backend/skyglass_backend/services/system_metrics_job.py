"""Background job for collecting system-wide metrics."""

import time

from sqlmodel import Session, col, func, select

from skyglass_backend.core.logging import get_logger
from skyglass_backend.core.metrics import (
    SCHEDULER_JOB_DURATION_SECONDS,
    SCHEDULER_JOB_EXECUTIONS_TOTAL,
    USERS_TOTAL,
)
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import User

logger = get_logger(__name__)


class SystemMetricsJobService:
    """Service for collecting system-wide metrics periodically."""

    def run(self, session: Session | None = None) -> None:
        """Run the system metrics collection job.

        Args:
            session: Database session. If None, creates a new session.
        """
        start_time = time.time()
        job_name = "collect_system_metrics"
        status = "success"

        try:
            if session is None:
                with Session(get_engine()) as context_session:
                    self._collect_metrics(context_session)
            else:
                self._collect_metrics(session)
        except Exception:
            status = "failure"
            raise
        finally:
            duration = time.time() - start_time
            SCHEDULER_JOB_DURATION_SECONDS.labels(job_name=job_name).observe(duration)
            SCHEDULER_JOB_EXECUTIONS_TOTAL.labels(
                job_name=job_name, status=status
            ).inc()

    def _collect_metrics(self, session: Session) -> None:
        """Collect and update metrics."""
        logger.info("starting collect_system_metrics job")

        # Count total users
        user_count = session.exec(select(func.count(col(User.id)))).one()
        USERS_TOTAL.set(user_count)

        logger.info("collected system metrics", user_count=user_count)
