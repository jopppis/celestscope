"""Tests for STAC API client."""

from datetime import UTC, datetime
from unittest.mock import Mock, patch

import pytest
from shapely.geometry import Polygon

from skyglass_backend.constants import (
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.services.stac_client import STACClient, STACClientError


@pytest.fixture
def stac_client():
    """Create a STAC client instance for testing."""
    return STACClient(
        api_url=PLANETARY_COMPUTER_STAC_API_URL,
        collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
    )


@pytest.fixture
def mock_stac_item():
    """Create a mock STAC item based on real Planetary Computer response."""
    item = Mock()
    item.id = "S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316"
    item.datetime = datetime(2025, 6, 20, 10, 0, 41, tzinfo=UTC)
    item.collection_id = "sentinel-2-l2a"
    item.properties = {
        "datetime": "2025-06-20T10:00:41.024000Z",
        "platform": "sentinel-2a",
        "instruments": ["msi"],
        "constellation": "Sentinel 2",
        "sat:relative_orbit": 122,
        "s2:mgrs_tile": "35VLG",
        "eo:cloud_cover": 5.2,
        "s2:snow_ice_percentage": 0.1,
        "s2:processing_baseline": "05.11",
    }
    item.geometry = {
        "type": "Polygon",
        "coordinates": [
            [
                [23.3706384, 60.386986],
                [25.3616245, 60.426385],
                [25.4095273, 59.4408433],
                [23.4765375, 59.4029675],
                [23.3706384, 60.386986],
            ]
        ],
    }

    # Mock asset with href attribute
    visual_asset = Mock()
    visual_asset.href = "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/06/20/S2A_MSIL2A_20250620T100041_N0511_R122_T35VLG_20250620T114316.SAFE/GRANULE/L2A_T35VLG_A052200_20250620T100041/IMG_DATA/R10m/T35VLG_20250620T100041_TCI_10m.tif"

    item.assets = {
        "visual": visual_asset,
    }

    return item


@pytest.fixture
def test_geometry():
    """Create a test geometry (polygon around Helsinki)."""
    return Polygon(
        [
            [24.0, 60.0],
            [25.0, 60.0],
            [25.0, 61.0],
            [24.0, 61.0],
            [24.0, 60.0],
        ]
    )


def test_init_default_settings(stac_client):
    """Test client initialization with default settings."""
    assert stac_client.api_url == PLANETARY_COMPUTER_STAC_API_URL
    assert stac_client.collection_id == PLANETARY_COMPUTER_S2_COLLECTION
    assert stac_client._client is None


def test_init_custom_settings():
    """Test client initialization with custom settings."""
    client = STACClient(
        api_url="https://custom.api/stac",
        collection_id="custom-collection",
    )
    assert client.api_url == "https://custom.api/stac"
    assert client.collection_id == "custom-collection"


@patch("skyglass_backend.services.stac_client.Client")
def test_client_property_lazy_initialization(mock_client_class, stac_client):
    """Test that the client property lazily initializes the STAC client."""
    mock_client_instance = Mock()
    mock_client_class.open.return_value = mock_client_instance

    assert stac_client._client is None

    client = stac_client.client
    assert client is mock_client_instance
    mock_client_class.open.assert_called_once()

    # Second access should return same instance without reopening
    client_again = stac_client.client
    assert client_again is mock_client_instance
    mock_client_class.open.assert_called_once()


@patch("skyglass_backend.services.stac_client.Client")
def test_search_images_with_polygon(
    mock_client_class, stac_client, test_geometry, mock_stac_item
):
    """Test searching images with a Shapely Polygon geometry."""
    mock_search = Mock()
    mock_search.items.return_value = [mock_stac_item]

    mock_client_instance = Mock()
    mock_client_instance.search.return_value = mock_search
    mock_client_class.open.return_value = mock_client_instance

    start_datetime = datetime(2025, 6, 1, tzinfo=UTC)
    end_datetime = datetime(2025, 6, 30, tzinfo=UTC)

    results = stac_client.search_images(
        geometry=test_geometry,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        max_cloud_cover=10.0,
    )

    assert len(results) == 1
    result = results[0]

    assert result.product_id == mock_stac_item.id
    assert result.cloud_cover == 5.2
    assert result.satellite_platform == "sentinel-2a"
    assert result.instrument == "msi"
    assert result.relative_orbit_number == 122
    assert result.tile_id == "35VLG"
    assert result.snow_cover == 0.1

    mock_client_instance.search.assert_called_once()
    call_kwargs = mock_client_instance.search.call_args[1]
    assert call_kwargs["collections"] == [PLANETARY_COMPUTER_S2_COLLECTION]
    assert call_kwargs["query"]["eo:cloud_cover"]["lt"] == 10.0


@patch("skyglass_backend.services.stac_client.Client")
def test_search_images_default_parameters(
    mock_client_class, stac_client, test_geometry, mock_stac_item
):
    """Test searching images with default cloud cover parameter."""
    mock_search = Mock()
    mock_search.items.return_value = [mock_stac_item]

    mock_client_instance = Mock()
    mock_client_instance.search.return_value = mock_search
    mock_client_class.open.return_value = mock_client_instance

    start_datetime = datetime(2025, 6, 1, tzinfo=UTC)
    end_datetime = datetime(2025, 6, 30, tzinfo=UTC)

    results = stac_client.search_images(
        geometry=test_geometry,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
    )

    assert len(results) == 1

    call_kwargs = mock_client_instance.search.call_args[1]
    # When max_cloud_cover is None, query should be empty
    assert call_kwargs["query"] == {}


@patch("skyglass_backend.services.stac_client.Client")
def test_search_images_error_handling(mock_client_class, stac_client, test_geometry):
    """Test error handling in search_images."""
    mock_client_instance = Mock()
    mock_client_instance.search.side_effect = Exception("API Error")
    mock_client_class.open.return_value = mock_client_instance

    start_datetime = datetime(2025, 6, 1, tzinfo=UTC)
    end_datetime = datetime(2025, 6, 30, tzinfo=UTC)

    with pytest.raises(STACClientError, match="Failed to search STAC catalog"):
        stac_client.search_images(
            geometry=test_geometry,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
        )


def test_parse_stac_item(stac_client, mock_stac_item):
    """Test metadata extraction from STAC item."""
    result = stac_client._parse_stac_item(mock_stac_item)

    assert result.product_id == mock_stac_item.id
    assert result.acquisition_datetime == mock_stac_item.datetime
    assert result.url == mock_stac_item.assets["visual"].href
    assert result.relative_orbit_number == 122
    assert result.satellite_platform == "sentinel-2a"
    assert result.instrument == "msi"
    assert result.tile_id == "35VLG"
    assert result.cloud_cover == 5.2
    assert result.snow_cover == 0.1
    assert isinstance(result.geometry, str)
    assert "POLYGON" in result.geometry


def test_parse_stac_item_missing_visual_asset(stac_client):
    """Test metadata extraction when visual asset is missing."""
    item = Mock()
    item.id = "test-item"
    item.datetime = datetime(2025, 6, 20, 10, 0, 41, tzinfo=UTC)
    item.properties = {
        "datetime": "2025-06-20T10:00:41Z",
    }
    item.geometry = {
        "type": "Point",
        "coordinates": [24.0, 60.0],
    }
    item.assets = {}

    with pytest.raises(AttributeError):
        stac_client._parse_stac_item(item)


def test_parse_stac_item_missing_instruments(stac_client):
    """Test metadata extraction when instruments list is missing."""
    item = Mock()
    item.id = "test-item"
    item.datetime = datetime(2025, 6, 20, 10, 0, 41, tzinfo=UTC)
    item.properties = {
        "datetime": "2025-06-20T10:00:41Z",
        "platform": "sentinel-2a",
    }
    item.geometry = {
        "type": "Point",
        "coordinates": [24.0, 60.0],
    }

    visual_asset = Mock()
    visual_asset.href = "https://example.com/visual.tif"
    item.assets = {"visual": visual_asset}

    result = stac_client._parse_stac_item(item)
    assert result.instrument is None


@patch("skyglass_backend.services.stac_client.Client")
def test_get_item_by_id_success(mock_client_class, stac_client, mock_stac_item):
    """Test retrieving a STAC item by ID."""
    mock_collection = Mock()
    mock_collection.get_item.return_value = mock_stac_item

    mock_client_instance = Mock()
    mock_client_instance.get_collection.return_value = mock_collection
    mock_client_class.open.return_value = mock_client_instance

    result = stac_client.get_item_by_id(mock_stac_item.id)

    assert result.product_id == mock_stac_item.id
    mock_client_instance.get_collection.assert_called_once_with(PLANETARY_COMPUTER_S2_COLLECTION)
    mock_collection.get_item.assert_called_once_with(mock_stac_item.id)


@patch("skyglass_backend.services.stac_client.Client")
def test_get_item_by_id_not_found(mock_client_class, stac_client):
    """Test error when item is not found."""
    mock_collection = Mock()
    mock_collection.get_item.return_value = None

    mock_client_instance = Mock()
    mock_client_instance.get_collection.return_value = mock_collection
    mock_client_class.open.return_value = mock_client_instance

    result = stac_client.get_item_by_id("nonexistent-item")
    assert result is None


@patch("skyglass_backend.services.stac_client.Client")
def test_get_item_by_id_error(mock_client_class, stac_client):
    """Test error handling in get_item_by_id."""
    mock_client_instance = Mock()
    mock_client_instance.get_collection.side_effect = Exception("API Error")
    mock_client_class.open.return_value = mock_client_instance

    with pytest.raises(STACClientError, match="Failed to retrieve STAC item"):
        stac_client.get_item_by_id("test-item")


@patch("skyglass_backend.services.stac_client.Client")
def test_search_images_multiple_items(mock_client_class, stac_client, test_geometry):
    """Test searching images returns multiple items."""
    # Create two mock items
    item1 = Mock()
    item1.id = "item-1"
    item1.datetime = datetime(2025, 6, 15, 10, 0, 0, tzinfo=UTC)
    item1.properties = {
        "datetime": "2025-06-15T10:00:00Z",
        "platform": "sentinel-2a",
        "instruments": ["msi"],
    }
    item1.geometry = {"type": "Point", "coordinates": [24.0, 60.0]}
    visual1 = Mock()
    visual1.href = "https://example.com/1.tif"
    item1.assets = {"visual": visual1}

    item2 = Mock()
    item2.id = "item-2"
    item2.datetime = datetime(2025, 6, 20, 10, 0, 0, tzinfo=UTC)
    item2.properties = {
        "datetime": "2025-06-20T10:00:00Z",
        "platform": "sentinel-2b",
        "instruments": ["msi"],
    }
    item2.geometry = {"type": "Point", "coordinates": [24.0, 60.0]}
    visual2 = Mock()
    visual2.href = "https://example.com/2.tif"
    item2.assets = {"visual": visual2}

    mock_search = Mock()
    mock_search.items.return_value = [item1, item2]

    mock_client_instance = Mock()
    mock_client_instance.search.return_value = mock_search
    mock_client_class.open.return_value = mock_client_instance

    start_datetime = datetime(2025, 6, 1, tzinfo=UTC)
    end_datetime = datetime(2025, 6, 30, tzinfo=UTC)

    results = stac_client.search_images(
        geometry=test_geometry,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
    )

    assert len(results) == 2
    assert results[0].product_id == "item-1"
    assert results[1].product_id == "item-2"
