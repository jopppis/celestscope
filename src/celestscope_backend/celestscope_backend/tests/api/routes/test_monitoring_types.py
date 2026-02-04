"""Tests for monitoring types API routes."""

from fastapi.testclient import TestClient

from celestscope_backend.core.config import settings
from celestscope_backend.models import MonitoringType


def test_list_monitoring_types(client: TestClient) -> None:
    """Test listing all available monitoring types."""
    r = client.get(f"{settings.API_V1_STR}/monitoring-types/")
    assert r.status_code == 200
    data = r.json()
    assert "data" in data
    assert "count" in data
    assert data["count"] == len(MonitoringType)
    assert len(data["data"]) == len(MonitoringType)

    type_values = {mt["type"] for mt in data["data"]}
    expected_types = {mt.value for mt in MonitoringType}
    assert type_values == expected_types

    for mt in data["data"]:
        assert "type" in mt
        assert "name" in mt
        assert "description" in mt
        assert "requires_definition" in mt
        assert "is_ai" in mt
        assert isinstance(mt["type"], str)
        assert isinstance(mt["name"], str)
        assert isinstance(mt["description"], str)
        assert isinstance(mt["requires_definition"], bool)
        assert isinstance(mt["is_ai"], bool)


def test_get_monitoring_type_natural_language(client: TestClient) -> None:
    """Test getting natural language monitoring type details."""
    r = client.get(
        f"{settings.API_V1_STR}/monitoring-types/{MonitoringType.NATURAL_LANGUAGE.value}"
    )
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == MonitoringType.NATURAL_LANGUAGE.value
    assert data["name"] == "Natural Language"
    assert "natural language" in data["description"].lower()
    assert data["requires_definition"] is True
    assert data["is_ai"] is True


def test_get_monitoring_type_snow_detection(client: TestClient) -> None:
    """Test getting snow detection monitoring type details."""
    r = client.get(
        f"{settings.API_V1_STR}/monitoring-types/{MonitoringType.SNOW_DETECTION.value}"
    )
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == MonitoringType.SNOW_DETECTION.value
    assert data["name"] == "Snow Detection"
    assert "snow" in data["description"].lower()
    assert data["requires_definition"] is False
    assert data["is_ai"] is True


def test_get_monitoring_type_wildfire_detection(client: TestClient) -> None:
    """Test getting wildfire detection monitoring type details."""
    r = client.get(
        f"{settings.API_V1_STR}/monitoring-types/{MonitoringType.WILDFIRE_DETECTION.value}"
    )
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == MonitoringType.WILDFIRE_DETECTION.value
    assert data["name"] == "Wildfire Detection"
    assert (
        "wildfire" in data["description"].lower()
        or "fire" in data["description"].lower()
    )
    assert data["requires_definition"] is False
    assert data["is_ai"] is True


def test_get_monitoring_type_deforestation_detection(client: TestClient) -> None:
    """Test getting deforestation detection monitoring type details."""
    r = client.get(
        f"{settings.API_V1_STR}/monitoring-types/{MonitoringType.DEFORESTATION_DETECTION.value}"
    )
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == MonitoringType.DEFORESTATION_DETECTION.value
    assert data["name"] == "Deforestation Detection"
    assert (
        "forest" in data["description"].lower()
        or "deforestation" in data["description"].lower()
    )
    assert data["requires_definition"] is False
    assert data["is_ai"] is True


def test_get_monitoring_type_military_buildup_detection(client: TestClient) -> None:
    """Test getting military buildup detection monitoring type details."""
    r = client.get(
        f"{settings.API_V1_STR}/monitoring-types/{MonitoringType.MILITARY_BUILDUP_DETECTION.value}"
    )
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == MonitoringType.MILITARY_BUILDUP_DETECTION.value
    assert data["name"] == "Military Buildup Detection"
    assert "military" in data["description"].lower()
    assert data["requires_definition"] is False
    assert data["is_ai"] is True


def test_get_monitoring_type_image_only(client: TestClient) -> None:
    """Test getting image only monitoring type details."""
    r = client.get(
        f"{settings.API_V1_STR}/monitoring-types/{MonitoringType.IMAGE_ONLY.value}"
    )
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == MonitoringType.IMAGE_ONLY.value
    assert data["name"] == "Image Only"
    assert "image" in data["description"].lower()
    assert data["requires_definition"] is False
    assert data["is_ai"] is False


def test_get_monitoring_type_not_found(client: TestClient) -> None:
    """Test getting a non-existent monitoring type returns 404."""
    r = client.get(f"{settings.API_V1_STR}/monitoring-types/invalid_type")
    assert r.status_code == 404
    assert "not found" in r.json()["detail"].lower()
