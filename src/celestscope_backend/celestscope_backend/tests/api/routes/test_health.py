"""Tests for health check API routes."""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from celestscope_backend.core.config import settings


def test_health_check_all_healthy(client: TestClient) -> None:
    """Test comprehensive health check when all components are healthy."""
    with (
        patch(
            "celestscope_backend.core.config.settings.STORAGE_S3_ACCESS_KEY", "test_key"
        ),
        patch(
            "celestscope_backend.core.config.settings.STORAGE_S3_SECRET_KEY",
            "test_secret",
        ),
        patch("celestscope_backend.api.routes.health.boto3.client") as mock_boto_client,
    ):
        mock_s3 = MagicMock()
        mock_s3.head_bucket.return_value = {}
        mock_boto_client.return_value = mock_s3

        with patch(
            "celestscope_backend.api.routes.health.httpx.AsyncClient"
        ) as mock_client:
            mock_instance = mock_client.return_value.__aenter__.return_value
            mock_instance.get.return_value = MagicMock(
                status_code=200,
                json=lambda: {"status": "healthy", "running": True, "jobs_count": 4},
            )
            mock_instance.get.return_value.raise_for_status = MagicMock()

            r = client.get(f"{settings.API_V1_STR}/health/")
            assert r.status_code == 200

            data = r.json()
            assert data["status"] == "healthy"
            assert data["database"] == "healthy"
            assert data["storage"] == "healthy"
            assert data["scheduler"] == "healthy"


def test_health_check_db_healthy(client: TestClient) -> None:
    """Test database health check."""
    r = client.get(f"{settings.API_V1_STR}/health/db")
    assert r.status_code == 200

    data = r.json()
    assert data["status"] == "healthy"
    assert data["connection"] == "connected"
    assert "postgis_version" in data


def test_health_check_db_unhealthy(client: TestClient) -> None:
    """Test database health check when database is unavailable."""
    with patch(
        "celestscope_backend.api.routes.health._check_database",
        side_effect=Exception("Database connection failed"),
    ):
        r = client.get(f"{settings.API_V1_STR}/health/db")
        assert r.status_code == 503
        assert "Database unhealthy" in r.json()["detail"]


def test_health_check_storage_healthy(client: TestClient) -> None:
    """Test storage health check when storage is healthy."""
    with (
        patch(
            "celestscope_backend.core.config.settings.STORAGE_S3_ACCESS_KEY", "test_key"
        ),
        patch(
            "celestscope_backend.core.config.settings.STORAGE_S3_SECRET_KEY",
            "test_secret",
        ),
        patch("celestscope_backend.api.routes.health.boto3.client") as mock_boto_client,
    ):
        mock_s3 = MagicMock()
        mock_s3.head_bucket.return_value = {}
        mock_boto_client.return_value = mock_s3

        r = client.get(f"{settings.API_V1_STR}/health/storage")
        assert r.status_code == 200

        data = r.json()
        assert data["status"] == "healthy"
        assert data["connection"] == "connected"
        assert data["bucket_accessible"] == True


def test_health_check_storage_unhealthy(client: TestClient) -> None:
    """Test storage health check when storage is unavailable."""
    with patch(
        "celestscope_backend.api.routes.health._check_storage",
        side_effect=Exception("Storage connection failed"),
    ):
        r = client.get(f"{settings.API_V1_STR}/health/storage")
        assert r.status_code == 503
        assert "Storage unhealthy" in r.json()["detail"]


def test_health_check_storage_no_credentials(client: TestClient) -> None:
    """Test storage health check when credentials are not configured."""
    with (
        patch("celestscope_backend.core.config.settings.STORAGE_S3_ACCESS_KEY", None),
        patch("celestscope_backend.core.config.settings.STORAGE_S3_SECRET_KEY", None),
    ):
        r = client.get(f"{settings.API_V1_STR}/health/storage")
        assert r.status_code == 503
        assert "Storage unhealthy" in r.json()["detail"]


def test_health_check_scheduler_healthy(client: TestClient) -> None:
    """Test scheduler health check when scheduler is running."""
    with patch(
        "celestscope_backend.api.routes.health.httpx.AsyncClient"
    ) as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"status": "healthy", "running": True, "jobs_count": 4},
        )
        mock_instance.get.return_value.raise_for_status = MagicMock()

        r = client.get(f"{settings.API_V1_STR}/health/scheduler")
        assert r.status_code == 200

        data = r.json()
        assert data["status"] == "healthy"
        assert data["running"] == True
        assert isinstance(data["jobs_count"], int)
        assert data["jobs_count"] >= 0


def test_health_check_scheduler_unhealthy(client: TestClient) -> None:
    """Test scheduler health check when scheduler is not available."""
    with patch(
        "celestscope_backend.api.routes.health.httpx.AsyncClient"
    ) as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.get.side_effect = Exception("Scheduler not available")

        r = client.get(f"{settings.API_V1_STR}/health/scheduler")
        assert r.status_code == 503
        assert "Scheduler unhealthy" in r.json()["detail"]


def test_system_status(client: TestClient) -> None:
    """Test system status endpoint."""
    r = client.get(f"{settings.API_V1_STR}/health/status")
    assert r.status_code == 200

    data = r.json()
    assert data["version"] is not None
    assert data["environment"] == settings.ENVIRONMENT
    assert isinstance(data["uptime_seconds"], int | float)
    assert data["uptime_seconds"] >= 0
    assert data["api_prefix"] == settings.API_V1_STR


def test_health_check_degraded_when_scheduler_down(client: TestClient) -> None:
    """Test that overall status is degraded when only scheduler is unhealthy."""
    with (
        patch(
            "celestscope_backend.core.config.settings.STORAGE_S3_ACCESS_KEY", "test_key"
        ),
        patch(
            "celestscope_backend.core.config.settings.STORAGE_S3_SECRET_KEY",
            "test_secret",
        ),
        patch("celestscope_backend.api.routes.health.boto3.client") as mock_boto_client,
        patch("celestscope_backend.api.routes.health.httpx.AsyncClient") as mock_client,
    ):
        mock_s3 = MagicMock()
        mock_s3.head_bucket.return_value = {}
        mock_boto_client.return_value = mock_s3

        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.get.side_effect = Exception("Scheduler down")

        r = client.get(f"{settings.API_V1_STR}/health/")
        assert r.status_code == 200

        data = r.json()
        assert data["status"] == "degraded"
        assert data["database"] == "healthy"
        assert data["storage"] == "healthy"
        assert data["scheduler"] == "unhealthy"


def test_health_check_unhealthy_when_db_down(client: TestClient) -> None:
    """Test that overall status is unhealthy when database is down."""
    with patch(
        "celestscope_backend.api.routes.health._check_database",
        side_effect=Exception("Database down"),
    ):
        r = client.get(f"{settings.API_V1_STR}/health/")
        assert r.status_code == 200

        data = r.json()
        assert data["status"] == "unhealthy"
        assert data["database"] == "unhealthy"
