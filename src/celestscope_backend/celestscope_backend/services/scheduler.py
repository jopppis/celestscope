"""Background task scheduler for periodic image fetching and processing.

This module provides a scheduler service that orchestrates periodic background jobs
for monitoring processing, scene interpretation, and notification digests.
"""

from datetime import UTC, datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlmodel import Session

from celestscope_backend.constants import IMAGERY_FETCHING_INTERVAL_MINUTES
from celestscope_backend.core.logging import get_logger
from celestscope_backend.services.audit_log_cleanup_job import AuditLogCleanupJobService
from celestscope_backend.services.digest_job import DigestJobService
from celestscope_backend.services.interpretation_job import InterpretationJobService
from celestscope_backend.services.monitoring_job import MonitoringJobService
from celestscope_backend.services.scheduled_notification_job import (
    ScheduledNotificationJobService,
)
from celestscope_backend.services.system_metrics_job import SystemMetricsJobService

logger = get_logger(__name__)


class SchedulerService:
    """Background scheduler service for periodic actions.

    Orchestrates scheduling of background jobs. The actual job logic is
    delegated to specialized job services.
    """

    def __init__(
        self,
        monitoring_job_service: MonitoringJobService | None = None,
        interpretation_job_service: InterpretationJobService | None = None,
        digest_job_service: DigestJobService | None = None,
        scheduled_notification_job_service: ScheduledNotificationJobService
        | None = None,
        audit_log_cleanup_job_service: AuditLogCleanupJobService | None = None,
        system_metrics_job_service: SystemMetricsJobService | None = None,
    ) -> None:
        """Initialize the scheduler service.

        Args:
            monitoring_job_service: Service for processing active monitorings.
            interpretation_job_service: Service for interpreting unprocessed scenes.
            digest_job_service: Service for sending notification digests.
            scheduled_notification_job_service: Service for processing scheduled notifications.
            audit_log_cleanup_job_service: Service for cleaning up old audit logs.
            system_metrics_job_service: Service for collecting system metrics.
        """
        self.scheduler = BackgroundScheduler()
        self.monitoring_job_service = monitoring_job_service or MonitoringJobService()
        self.interpretation_job_service = (
            interpretation_job_service or InterpretationJobService()
        )
        self.digest_job_service = digest_job_service or DigestJobService()
        self.scheduled_notification_job_service = (
            scheduled_notification_job_service or ScheduledNotificationJobService()
        )
        self.audit_log_cleanup_job_service = (
            audit_log_cleanup_job_service or AuditLogCleanupJobService()
        )
        self.system_metrics_job_service = (
            system_metrics_job_service or SystemMetricsJobService()
        )

    def start(self) -> None:
        """Start the scheduler."""
        self.scheduler.add_job(
            self.monitoring_job_service.run,
            trigger=IntervalTrigger(
                minutes=IMAGERY_FETCHING_INTERVAL_MINUTES,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="process_active_monitorings",
        )
        self.scheduler.add_job(
            self.interpretation_job_service.run,
            trigger=IntervalTrigger(
                hours=12,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="process_uninterpreted_scenes",
        )
        self.scheduler.add_job(
            self.digest_job_service.run,
            trigger=IntervalTrigger(
                hours=1,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="send_pending_notification_digests",
        )
        self.scheduler.add_job(
            self.scheduled_notification_job_service.run,
            trigger=IntervalTrigger(
                seconds=60,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="process_scheduled_notifications",
        )
        self.scheduler.add_job(
            self.audit_log_cleanup_job_service.run,
            trigger=IntervalTrigger(
                hours=24,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="cleanup_old_audit_logs",
        )
        self.scheduler.add_job(
            self.system_metrics_job_service.run,
            trigger=IntervalTrigger(
                seconds=600,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="collect_system_metrics",
        )
        self.scheduler.start()
        logger.info("scheduler started")

    def shutdown(self) -> None:
        """Shutdown the scheduler."""
        self.scheduler.shutdown()
        logger.info("scheduler shut down")

    def process_active_monitorings(self, session: Session | None = None) -> None:
        """Process all active monitorings by fetching new images and creating scenes.

        Delegates to MonitoringJobService.run().
        """
        self.monitoring_job_service.run(session)

    def process_uninterpreted_scenes(self, session: Session | None = None) -> None:
        """Process uninterpreted scenes by running interpretation analysis.

        Delegates to InterpretationJobService.run().
        """
        self.interpretation_job_service.run(session)

    def send_pending_notification_digests(self, session: Session | None = None) -> None:
        """Send pending notification digests based on user preferences.

        Delegates to DigestJobService.run().
        """
        self.digest_job_service.run(session)

    def process_scheduled_notifications(self, session: Session | None = None) -> None:
        """Process scheduled notifications ready for delivery.

        Delegates to ScheduledNotificationJobService.run().
        """
        self.scheduled_notification_job_service.run(session)

    def collect_system_metrics(self, session: Session | None = None) -> None:
        """Collect system metrics.

        Delegates to SystemMetricsJobService.run().
        """
        self.system_metrics_job_service.run(session)
