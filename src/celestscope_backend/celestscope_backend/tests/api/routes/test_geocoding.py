"""Tests for geocoding API routes."""

from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from celestscope_backend.core.config import settings
from celestscope_backend.models.geocoding import GeocodingResult
from celestscope_backend.services.geocoding import (
    GeocodingService,
    _GeocodingServiceHolder,
)


@pytest.fixture(autouse=True)
def reset_geocoding_service() -> None:
    """Reset the geocoding service singleton before each test."""
    _GeocodingServiceHolder.instance = None


def test_geocoding_search_success(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test successful geocoding search."""
    mock_response = [
        GeocodingResult(
            place_id=123,
            lat="0.7128",
            lon="-1.0060",
            display_name="London, UK",
            type="city",
            importance=0.9,
        )
    ]

    with patch.object(
        GeocodingService,
        "search",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        r = client.get(
            f"{settings.API_V1_STR}/geocoding/search",
            headers=normal_user_token_headers,
            params={"q": "London"},
        )
        assert r.status_code == 200
        data = r.json()
        assert len(data) == 1
        assert data[0]["place_id"] == 123
        assert data[0]["lat"] == "0.7128"
        assert data[0]["lon"] == "-1.0060"


def test_geocoding_search_unauthenticated(client: TestClient) -> None:
    """Test that unauthenticated users cannot use geocoding."""
    r = client.get(
        f"{settings.API_V1_STR}/geocoding/search",
        params={"q": "Madrid"},
    )
    assert r.status_code == 401
    assert r.json()["detail"] == "Not authenticated"


def test_geocoding_search_empty_query(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test geocoding search with empty query."""
    r = client.get(
        f"{settings.API_V1_STR}/geocoding/search",
        headers=normal_user_token_headers,
        params={"q": ""},
    )
    assert r.status_code == 422  # Validation error


def test_geocoding_search_query_too_long(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test geocoding search with query exceeding max length."""
    r = client.get(
        f"{settings.API_V1_STR}/geocoding/search",
        headers=normal_user_token_headers,
        params={"q": "a" * 201},
    )
    assert r.status_code == 422  # Validation error


def test_geocoding_search_no_results(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test geocoding search with no results."""
    with patch.object(
        GeocodingService,
        "search",
        new_callable=AsyncMock,
        return_value=[],
    ):
        r = client.get(
            f"{settings.API_V1_STR}/geocoding/search",
            headers=normal_user_token_headers,
            params={"q": "xyznonexistent123"},
        )
        assert r.status_code == 200
        assert r.json() == []


def test_geocoding_search_service_error(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test geocoding search when external service fails."""
    with patch.object(
        GeocodingService,
        "search",
        new_callable=AsyncMock,
        side_effect=httpx.RequestError("Connection failed"),
    ):
        r = client.get(
            f"{settings.API_V1_STR}/geocoding/search",
            headers=normal_user_token_headers,
            params={"q": "London"},
        )
        assert r.status_code == 502
        assert "Geocoding service unavailable" in r.json()["detail"]


class TestGeocodingServiceCache:
    """Tests for the GeocodingService caching."""

    def test_cache_hit_returns_cached_results(self) -> None:
        """Test that cached results are returned."""
        service = GeocodingService()
        mock_results = [
            GeocodingResult(place_id=1, lat="0", lon="0", display_name="Test")
        ]

        # Manually set cache
        service._set_cached("test query", mock_results)

        # Get cached should return the results
        cached = service._get_cached("test query")
        assert cached == mock_results

    def test_cache_miss_returns_none(self) -> None:
        """Test that cache miss returns None."""
        service = GeocodingService()
        cached = service._get_cached("nonexistent query")
        assert cached is None

    def test_cache_is_case_insensitive(self) -> None:
        """Test that cache keys are case-insensitive."""
        service = GeocodingService()
        mock_results = [
            GeocodingResult(place_id=1, lat="0", lon="0", display_name="Test")
        ]

        service._set_cached("Stockholm", mock_results)
        cached = service._get_cached("stockholm")
        assert cached == mock_results
