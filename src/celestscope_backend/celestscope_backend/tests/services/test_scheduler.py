"""Tests for the scheduler service."""

from unittest.mock import Mock

import pytest

from celestscope_backend.services import SchedulerService


@pytest.fixture
def scheduler_service() -> SchedulerService:
    """Create a scheduler service with mocked job services."""
    return SchedulerService(
        monitoring_job_service=Mock(),
        interpretation_job_service=Mock(),
        digest_job_service=Mock(),
        scheduled_notification_job_service=Mock(),
        audit_log_cleanup_job_service=Mock(),
        system_metrics_job_service=Mock(),
    )


def test_scheduler_service_initialization():
    """Test scheduler service initialization."""
    service = SchedulerService()
    assert service.scheduler is not None
    assert service.monitoring_job_service is not None
    assert service.interpretation_job_service is not None
    assert service.digest_job_service is not None
    assert service.scheduled_notification_job_service is not None
    assert service.audit_log_cleanup_job_service is not None
    assert service.system_metrics_job_service is not None


def test_scheduler_start_and_shutdown(scheduler_service: SchedulerService):
    """Test starting and shutting down the scheduler."""
    scheduler_service.start()
    assert scheduler_service.scheduler.running

    jobs = scheduler_service.scheduler.get_jobs()
    assert len(jobs) == 6
    job_ids = {job.id for job in jobs}
    assert "process_active_monitorings" in job_ids
    assert "process_uninterpreted_scenes" in job_ids
    assert "send_pending_notification_digests" in job_ids
    assert "process_scheduled_notifications" in job_ids
    assert "cleanup_old_audit_logs" in job_ids
    assert "collect_system_metrics" in job_ids

    scheduler_service.shutdown()
    assert not scheduler_service.scheduler.running


def test_process_active_monitorings_delegates_to_job_service(
    scheduler_service: SchedulerService,
):
    """Test that process_active_monitorings delegates to MonitoringJobService."""
    scheduler_service.process_active_monitorings()
    scheduler_service.monitoring_job_service.run.assert_called_once_with(None)


def test_process_uninterpreted_scenes_delegates_to_job_service(
    scheduler_service: SchedulerService,
):
    """Test that process_uninterpreted_scenes delegates to InterpretationJobService."""
    scheduler_service.process_uninterpreted_scenes()
    scheduler_service.interpretation_job_service.run.assert_called_once_with(None)


def test_send_pending_notification_digests_delegates_to_job_service(
    scheduler_service: SchedulerService,
):
    """Test that send_pending_notification_digests delegates to DigestJobService."""
    scheduler_service.send_pending_notification_digests()
    scheduler_service.digest_job_service.run.assert_called_once_with(None)


def test_process_scheduled_notifications_delegates_to_job_service(
    scheduler_service: SchedulerService,
):
    """Test that process_scheduled_notifications delegates to ScheduledNotificationJobService."""
    scheduler_service.process_scheduled_notifications()
    scheduler_service.scheduled_notification_job_service.run.assert_called_once_with(
        None
    )


def test_collect_system_metrics_delegates_to_job_service(
    scheduler_service: SchedulerService,
):
    """Test that collect_system_metrics delegates to SystemMetricsJobService."""
    scheduler_service.collect_system_metrics()
    scheduler_service.system_metrics_job_service.run.assert_called_once_with(None)
