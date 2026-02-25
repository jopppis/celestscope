"""Tests for Prometheus metrics endpoint."""

from fastapi.testclient import TestClient

from celestscope_backend.core.config import settings


def test_metrics_endpoint_returns_prometheus_format(client: TestClient) -> None:
    """Test that /health/metrics returns valid Prometheus text format."""
    r = client.get(f"{settings.API_V1_STR}/health/metrics")
    assert r.status_code == 200
    assert "text/plain" in r.headers["content-type"]


def test_metrics_endpoint_contains_request_count(client: TestClient) -> None:
    """Test that http_requests_total metric is present."""
    # Make a request to generate some metrics
    client.get(f"{settings.API_V1_STR}/health/status")

    r = client.get(f"{settings.API_V1_STR}/health/metrics")
    assert r.status_code == 200

    content = r.text
    assert "http_requests_total" in content


def test_metrics_endpoint_contains_request_duration(client: TestClient) -> None:
    """Test that http_request_duration_seconds histogram is present."""
    # Make a request to generate some metrics
    client.get(f"{settings.API_V1_STR}/health/status")

    r = client.get(f"{settings.API_V1_STR}/health/metrics")
    assert r.status_code == 200

    content = r.text
    assert "http_request_duration_seconds" in content


def test_metrics_endpoint_contains_in_progress_gauge(client: TestClient) -> None:
    """Test that http_requests_in_progress gauge is present."""
    r = client.get(f"{settings.API_V1_STR}/health/metrics")
    assert r.status_code == 200

    content = r.text
    assert "http_requests_in_progress" in content


def test_metrics_endpoint_contains_notification_counters(client: TestClient) -> None:
    """Test that notification metrics are defined."""
    r = client.get(f"{settings.API_V1_STR}/health/metrics")
    assert r.status_code == 200

    content = r.text
    assert "notifications_sent_total" in content


def test_metrics_path_normalization(client: TestClient) -> None:
    """Test that UUID paths are normalized to prevent high cardinality."""
    from celestscope_backend.middleware.timing import _normalize_path

    # Test the normalization function directly
    uuid_path = f"{settings.API_V1_STR}/scenes/550e8400-e29b-41d4-a716-446655440000"
    normalized = _normalize_path(uuid_path)

    assert "{id}" in normalized
    assert "550e8400-e29b-41d4-a716-446655440000" not in normalized
    assert normalized == f"{settings.API_V1_STR}/scenes/{{id}}"


def test_metrics_path_normalization_multiple_uuids() -> None:
    """Test that multiple UUIDs in a path are all normalized."""
    from celestscope_backend.middleware.timing import _normalize_path

    path = "/api/v1/monitorings/550e8400-e29b-41d4-a716-446655440000/aois/6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    normalized = _normalize_path(path)

    assert normalized == "/api/v1/monitorings/{id}/aois/{id}"


def test_metrics_path_normalization_tile_coordinates() -> None:
    """Test that tile coordinates are normalized to prevent high cardinality."""
    from celestscope_backend.middleware.timing import _normalize_path

    path = "/api/v1/scenes/550e8400-e29b-41d4-a716-446655440000/tiles/12/2387/1676.png"
    normalized = _normalize_path(path)

    assert normalized == "/api/v1/scenes/{id}/tiles/{z}/{x}/{y}.png"


def test_metrics_path_normalization_sentinel2_mosaic_tile_coordinates() -> None:
    """Test that sentinel2 mosaic tile coordinates are normalized."""
    from celestscope_backend.middleware.timing import _normalize_path

    path = "/api/v1/tiles/sentinel2-mosaic/12/2387/1676.png"
    normalized = _normalize_path(path)

    assert normalized == "/api/v1/tiles/sentinel2-mosaic/{z}/{x}/{y}.png"


def test_metrics_endpoint_contains_app_info(client: TestClient) -> None:
    """Test that application_info metric is present with correct labels."""
    r = client.get(f"{settings.API_V1_STR}/health/metrics")
    assert r.status_code == 200

    content = r.text
    assert "application_info" in content
    assert f'env="{settings.ENVIRONMENT}"' in content


def test_metrics_endpoint_contains_users_total(client: TestClient) -> None:
    """Test that users_total metric is present."""
    r = client.get(f"{settings.API_V1_STR}/health/metrics")
    assert r.status_code == 200

    content = r.text
    assert "users_total" in content
