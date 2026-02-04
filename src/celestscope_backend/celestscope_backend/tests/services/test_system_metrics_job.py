"""Tests for the system metrics job service."""

from unittest.mock import MagicMock, patch

import pytest
from sqlmodel import Session

from celestscope_backend.core.metrics import (
    S3_BUCKET_OBJECTS_TOTAL,
    S3_BUCKET_SIZE_BYTES,
    USERS_TOTAL,
)
from celestscope_backend.services.system_metrics_job import SystemMetricsJobService


@pytest.fixture
def service():
    return SystemMetricsJobService()


def test_collect_metrics_success(service, db_session: Session):
    """Test successful collection of system metrics including S3."""
    # Mock settings
    with (
        patch(
            "celestscope_backend.services.system_metrics_job.settings"
        ) as mock_settings,
        patch("celestscope_backend.services.system_metrics_job.boto3") as mock_boto3,
    ):
        # Configure settings
        mock_settings.STORAGE_S3_ACCESS_KEY = "dummy-key"
        mock_settings.STORAGE_S3_SECRET_KEY = "dummy-secret"
        mock_settings.STORAGE_S3_ENDPOINT = "http://localhost:9000"
        mock_settings.STORAGE_S3_BUCKET = "test-bucket"

        # Mock S3 client and paginator
        mock_s3 = MagicMock()
        mock_boto3.client.return_value = mock_s3

        paginator = MagicMock()
        mock_s3.get_paginator.return_value = paginator

        # Mock pages response
        paginator.paginate.return_value = [
            {
                "Contents": [
                    {"Key": "file1.txt", "Size": 100},
                    {"Key": "file2.txt", "Size": 200},
                ]
            },
            {
                "Contents": [
                    {"Key": "file3.txt", "Size": 300},
                ]
            },
        ]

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

        mock_boto3.client.assert_called_once_with(
            "s3",
            endpoint_url="http://localhost:9000",
            aws_access_key_id="dummy-key",
            aws_secret_access_key="dummy-secret",
        )
        mock_s3.get_paginator.assert_called_once_with("list_objects_v2")
        paginator.paginate.assert_called_once_with(Bucket="test-bucket")


def test_collect_metrics_s3_not_configured(service, db_session: Session):
    """Test metrics collection when S3 is not configured."""
    with (
        patch(
            "celestscope_backend.services.system_metrics_job.settings"
        ) as mock_settings,
        patch("celestscope_backend.services.system_metrics_job.boto3") as mock_boto3,
    ):
        # Configure settings to miss credentials
        mock_settings.STORAGE_S3_ACCESS_KEY = None

        service.run(session=db_session)

        # Should NOT call boto3
        mock_boto3.client.assert_not_called()
