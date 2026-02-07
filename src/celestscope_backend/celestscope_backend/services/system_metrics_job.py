"""Background job for collecting system-wide metrics."""

import time

import boto3
from sqlmodel import Session, col, func, select

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.core.metrics import (
    LLM_BUDGET_LIMIT_CENTS,
    LLM_BUDGET_USED_CENTS,
    S3_BUCKET_OBJECTS_TOTAL,
    S3_BUCKET_SIZE_BYTES,
    SCHEDULER_JOB_DURATION_SECONDS,
    SCHEDULER_JOB_EXECUTIONS_TOTAL,
    USERS_TOTAL,
)
from celestscope_backend.db.engine import get_engine
from celestscope_backend.models import User
from celestscope_backend.services.llm_usage_service import (
    get_monthly_system_usage,
)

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
                    # rollback to clear any stale transaction state from pooled connection
                    context_session.rollback()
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
        # User stats
        user_count = session.exec(select(func.count(col(User.id)))).one()
        USERS_TOTAL.set(user_count)

        # LLM budget stats
        self._collect_llm_budget_metrics(session)

        # S3 storage stats
        self._collect_s3_metrics()

        logger.info("system metrics collected", user_count=user_count)

    def _collect_llm_budget_metrics(self, session: Session) -> None:
        """Collect LLM budget usage metrics."""
        try:
            usage = get_monthly_system_usage(session)
            LLM_BUDGET_USED_CENTS.set(usage.estimated_cost_cents)
            LLM_BUDGET_LIMIT_CENTS.set(usage.budget_limit_cents)

            logger.info(
                "llm budget metrics collected",
                used_cents=usage.estimated_cost_cents,
                limit_cents=usage.budget_limit_cents,
            )
        except Exception:
            logger.exception("Failed to collect LLM budget metrics")

    def _collect_s3_metrics(self) -> None:
        """Collect S3 bucket usage metrics."""
        if (
            not settings.STORAGE_S3_ACCESS_KEY
            or not settings.STORAGE_S3_SECRET_KEY
            or not settings.STORAGE_S3_ENDPOINT
        ):
            logger.warning("S3 credentials not configured, skipping S3 metrics")
            return

        try:
            s3 = boto3.client(
                "s3",
                endpoint_url=settings.STORAGE_S3_ENDPOINT,
                aws_access_key_id=settings.STORAGE_S3_ACCESS_KEY,
                aws_secret_access_key=settings.STORAGE_S3_SECRET_KEY,
            )

            total_size = 0
            total_objects = 0

            # Use paginator to handle buckets with many objects
            paginator = s3.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=settings.STORAGE_S3_BUCKET):
                if "Contents" in page:
                    for obj in page["Contents"]:
                        total_size += obj["Size"]
                        total_objects += 1

            S3_BUCKET_SIZE_BYTES.labels(bucket_name=settings.STORAGE_S3_BUCKET).set(
                total_size
            )
            S3_BUCKET_OBJECTS_TOTAL.labels(bucket_name=settings.STORAGE_S3_BUCKET).set(
                total_objects
            )

            logger.info(
                "s3 metrics collected",
                bucket=settings.STORAGE_S3_BUCKET,
                size_bytes=total_size,
                object_count=total_objects,
            )

        except Exception:
            logger.exception("Failed to collect S3 metrics")
