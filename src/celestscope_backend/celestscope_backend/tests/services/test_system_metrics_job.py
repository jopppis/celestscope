"""Tests for the system metrics job service."""

from unittest.mock import MagicMock

import pytest
from sqlmodel import Session

from celestscope_backend.core.metrics import (
    S3_BUCKET_OBJECTS_TOTAL,
    S3_BUCKET_SIZE_BYTES,
    USERS_TOTAL,
)
from celestscope_backend.services.storage_service import (
    StorageService,
    StorageServiceError,
)
from celestscope_backend.services.system_metrics_job import SystemMetricsJobService


@pytest.fixture
def mock_storage_service() -> MagicMock:
    service = MagicMock(spec=StorageService)
    service.storage_bucket = "test-bucket"
    service.get_storage_metrics.return_value = (600, 3)
    return service


@pytest.fixture
def service(mock_storage_service: MagicMock) -> SystemMetricsJobService:
    return SystemMetricsJobService(storage_service=mock_storage_service)


def test_collect_metrics_success(
    service: SystemMetricsJobService,
    mock_storage_service: MagicMock,
    db_session: Session,
) -> None:
    """Test successful collection of system metrics including S3."""
    service.run(session=db_session)

    # check user count
    assert USERS_TOTAL.collect()[0].samples[0].value >= 0

    # Check S3 metrics
    assert (
        S3_BUCKET_SIZE_BYTES.labels(bucket_name="test-bucket")
        .collect()[0]
        .samples[0]
        .value
        == 600
    )
    assert (
        S3_BUCKET_OBJECTS_TOTAL.labels(bucket_name="test-bucket")
        .collect()[0]
        .samples[0]
        .value
        == 3
    )

    mock_storage_service.get_storage_metrics.assert_called_once()


def test_collect_metrics_storage_error(
    service: SystemMetricsJobService,
    mock_storage_service: MagicMock,
    db_session: Session,
) -> None:
    """Test metrics collection when storage service fails."""
    mock_storage_service.get_storage_metrics.side_effect = StorageServiceError("Error")

    service.run(session=db_session)

    # Should handle error gracefully
    mock_storage_service.get_storage_metrics.assert_called_once()
    # Metrics should probably not be set or updated for this run, but prometheus keeps last value
    # We just ensure it doesn't crash
