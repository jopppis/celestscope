"""Tests for STAC API client."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, Mock, patch

import pytest
from shapely.geometry import Polygon

from skyglass_backend.services.stac_client import STACClient, STACClientError


@pytest.fixture
def stac_client():
    """Create a STAC client instance for testing."""
    return STACClient()


@pytest.fixture
def mock_stac_item():
    """Create a mock STAC item."""
    item = Mock()
    item.id = "S2A_MSIL2A_20231215T103431_N0509_R108_T32UPC_20231215T143328"
    item.properties = {
        "datetime": "2023-12-15T10:34:31Z",
        "s2:processing_baseline": "05.09",
        "sat:relative_orbit": 108,
        "platform": "sentinel-2a",
        "instruments": ["msi"],
        "s2:mgrs_tile": "32UPC",
        "s2:data_coverage_percentage": 98.5,
        "eo:cloud_cover": 5.2,
        "s2:snow_ice_percentage": 0.1,
    }
    item.geometry = {
        "type": "Polygon",
        "coordinates": [
            [
                [24.0, 60.0],
                [25.0, 60.0],
                [25.0, 61.0],
                [24.0, 61.0],
                [24.0, 60.0],
            ]
        ],
    }
    item.assets = {
        "visual": Mock(href="https://example.com/visual.tif"),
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


@pytest.fixture
def test_geometry_geojson():
    """Create a test geometry as GeoJSON."""
    return {
        "type": "Polygon",
        "coordinates": [
            [
                [24.0, 60.0],
                [25.0, 60.0],
                [25.0, 61.0],
                [24.0, 61.0],
                [24.0, 60.0],
            ]
        ],
    }


class TestSTACClient:
    """Tests for STACClient class."""

    def test_init_default_settings(self, stac_client):
        """Test client initialization with default settings."""
        assert stac_client.api_url == "https://planetarycomputer.microsoft.com/api/stac/v1"
        assert stac_client.collection_id == "sentinel-2-l2a"
        assert stac_client._client is None

    def test_init_custom_settings(self):
        """Test client initialization with custom settings."""
        client = STACClient(
            api_url="https://custom.api/stac",
            collection_id="custom-collection",
        )
        assert client.api_url == "https://custom.api/stac"
        assert client.collection_id == "custom-collection"

    @patch("skyglass_backend.services.stac_client.Client")
    def test_client_property_lazy_initialization(self, mock_client_class, stac_client):
        """Test that the client property lazily initializes the STAC client."""
        mock_client_instance = Mock()
        mock_client_class.open.return_value = mock_client_instance

        assert stac_client._client is None

        client = stac_client.client
        assert client is mock_client_instance
        mock_client_class.open.assert_called_once_with(stac_client.api_url)

        client_again = stac_client.client
        assert client_again is mock_client_instance
        mock_client_class.open.assert_called_once()

    @patch("skyglass_backend.services.stac_client.Client")
    @patch("skyglass_backend.services.stac_client.planetary_computer")
    def test_search_images_with_polygon(
        self, mock_pc, mock_client_class, stac_client, test_geometry, mock_stac_item
    ):
        """Test searching images with a Shapely Polygon geometry."""
        mock_search = Mock()
        mock_search.items.return_value = [mock_stac_item]

        mock_client_instance = Mock()
        mock_client_instance.search.return_value = mock_search
        mock_client_class.open.return_value = mock_client_instance

        mock_pc.sign.return_value = mock_stac_item

        start_date = datetime(2023, 12, 1, tzinfo=UTC)
        end_date = datetime(2023, 12, 31, tzinfo=UTC)

        results = stac_client.search_images(
            geometry=test_geometry,
            start_date=start_date,
            end_date=end_date,
            max_cloud_cover=10.0,
            limit=50,
        )

        assert len(results) == 1
        assert results[0]["product_id"] == mock_stac_item.id
        assert results[0]["cloud_cover"] == 5.2
        assert results[0]["satellite_platform"] == "sentinel-2a"

        mock_client_instance.search.assert_called_once()
        call_kwargs = mock_client_instance.search.call_args[1]
        assert call_kwargs["collections"] == ["sentinel-2-l2a"]
        assert call_kwargs["limit"] == 50
        assert call_kwargs["query"]["eo:cloud_cover"]["lt"] == 10.0

    @patch("skyglass_backend.services.stac_client.Client")
    @patch("skyglass_backend.services.stac_client.planetary_computer")
    def test_search_images_with_geojson(
        self, mock_pc, mock_client_class, stac_client, test_geometry_geojson, mock_stac_item
    ):
        """Test searching images with a GeoJSON geometry dict."""
        mock_search = Mock()
        mock_search.items.return_value = [mock_stac_item]

        mock_client_instance = Mock()
        mock_client_instance.search.return_value = mock_search
        mock_client_class.open.return_value = mock_client_instance

        mock_pc.sign.return_value = mock_stac_item

        start_date = datetime(2023, 12, 1, tzinfo=UTC)
        end_date = datetime(2023, 12, 31, tzinfo=UTC)

        results = stac_client.search_images(
            geometry=test_geometry_geojson,
            start_date=start_date,
            end_date=end_date,
        )

        assert len(results) == 1
        mock_client_instance.search.assert_called_once()
        call_kwargs = mock_client_instance.search.call_args[1]
        assert call_kwargs["intersects"] == test_geometry_geojson

    @patch("skyglass_backend.services.stac_client.Client")
    @patch("skyglass_backend.services.stac_client.planetary_computer")
    def test_search_images_default_parameters(
        self, mock_pc, mock_client_class, stac_client, test_geometry, mock_stac_item
    ):
        """Test searching images with default cloud cover and limit parameters."""
        mock_search = Mock()
        mock_search.items.return_value = [mock_stac_item]

        mock_client_instance = Mock()
        mock_client_instance.search.return_value = mock_search
        mock_client_class.open.return_value = mock_client_instance

        mock_pc.sign.return_value = mock_stac_item

        start_date = datetime(2023, 12, 1, tzinfo=UTC)
        end_date = datetime(2023, 12, 31, tzinfo=UTC)

        results = stac_client.search_images(
            geometry=test_geometry,
            start_date=start_date,
            end_date=end_date,
        )

        assert len(results) == 1

        call_kwargs = mock_client_instance.search.call_args[1]
        assert call_kwargs["query"]["eo:cloud_cover"]["lt"] == 20.0
        assert call_kwargs["limit"] == 100

    @patch("skyglass_backend.services.stac_client.Client")
    def test_search_images_error_handling(self, mock_client_class, stac_client, test_geometry):
        """Test error handling in search_images."""
        mock_client_instance = Mock()
        mock_client_instance.search.side_effect = Exception("API Error")
        mock_client_class.open.return_value = mock_client_instance

        start_date = datetime(2023, 12, 1, tzinfo=UTC)
        end_date = datetime(2023, 12, 31, tzinfo=UTC)

        with pytest.raises(STACClientError, match="Failed to search STAC catalog"):
            stac_client.search_images(
                geometry=test_geometry,
                start_date=start_date,
                end_date=end_date,
            )

    def test_extract_metadata(self, stac_client, mock_stac_item):
        """Test metadata extraction from STAC item."""
        metadata = stac_client._extract_metadata(mock_stac_item)

        assert metadata["product_id"] == mock_stac_item.id
        assert isinstance(metadata["acquisition_datetime"], datetime)
        assert metadata["acquisition_datetime"].year == 2023
        assert metadata["acquisition_datetime"].month == 12
        assert metadata["acquisition_datetime"].day == 15
        assert metadata["url"] == "https://example.com/visual.tif"
        assert metadata["processing_version"] == "05.09"
        assert metadata["relative_orbit_number"] == 108
        assert metadata["satellite_platform"] == "sentinel-2a"
        assert metadata["instrument"] == "msi"
        assert metadata["tile_id"] == "32UPC"
        assert metadata["data_coverage"] == 98.5
        assert metadata["cloud_cover"] == 5.2
        assert metadata["snow_cover"] == 0.1
        assert isinstance(metadata["geometry"], str)

    def test_extract_metadata_missing_visual_asset(self, stac_client):
        """Test metadata extraction when visual asset is missing."""
        item = Mock()
        item.id = "test-item"
        item.properties = {
            "datetime": "2023-12-15T10:34:31Z",
        }
        item.geometry = {
            "type": "Point",
            "coordinates": [24.0, 60.0],
        }
        item.assets = {}

        metadata = stac_client._extract_metadata(item)
        assert metadata["url"] == ""

    def test_extract_metadata_rendered_preview_fallback(self, stac_client):
        """Test metadata extraction falls back to rendered_preview asset."""
        item = Mock()
        item.id = "test-item"
        item.properties = {
            "datetime": "2023-12-15T10:34:31Z",
        }
        item.geometry = {
            "type": "Point",
            "coordinates": [24.0, 60.0],
        }
        item.assets = {
            "rendered_preview": Mock(href="https://example.com/preview.png"),
        }

        metadata = stac_client._extract_metadata(item)
        assert metadata["url"] == "https://example.com/preview.png"

    @patch("skyglass_backend.services.stac_client.Client")
    @patch("skyglass_backend.services.stac_client.planetary_computer")
    def test_get_item_by_id_success(self, mock_pc, mock_client_class, stac_client, mock_stac_item):
        """Test retrieving a STAC item by ID."""
        mock_collection = Mock()
        mock_collection.get_item.return_value = mock_stac_item

        mock_client_instance = Mock()
        mock_client_instance.get_collection.return_value = mock_collection
        mock_client_class.open.return_value = mock_client_instance

        mock_pc.sign.return_value = mock_stac_item

        result = stac_client.get_item_by_id(mock_stac_item.id)

        assert result["product_id"] == mock_stac_item.id
        mock_client_instance.get_collection.assert_called_once_with("sentinel-2-l2a")
        mock_collection.get_item.assert_called_once_with(mock_stac_item.id)

    @patch("skyglass_backend.services.stac_client.Client")
    def test_get_item_by_id_not_found(self, mock_client_class, stac_client):
        """Test error when item is not found."""
        mock_collection = Mock()
        mock_collection.get_item.return_value = None

        mock_client_instance = Mock()
        mock_client_instance.get_collection.return_value = mock_collection
        mock_client_class.open.return_value = mock_client_instance

        with pytest.raises(STACClientError, match="Item .* not found"):
            stac_client.get_item_by_id("nonexistent-item")

    @patch("skyglass_backend.services.stac_client.Client")
    def test_get_item_by_id_error(self, mock_client_class, stac_client):
        """Test error handling in get_item_by_id."""
        mock_client_instance = Mock()
        mock_client_instance.get_collection.side_effect = Exception("API Error")
        mock_client_class.open.return_value = mock_client_instance

        with pytest.raises(STACClientError, match="Failed to retrieve STAC item"):
            stac_client.get_item_by_id("test-item")

    @patch("skyglass_backend.services.stac_client.Client")
    @patch("skyglass_backend.services.stac_client.planetary_computer")
    def test_search_images_multiple_items(
        self, mock_pc, mock_client_class, stac_client, test_geometry
    ):
        """Test searching images returns multiple items."""
        item1 = Mock()
        item1.id = "item-1"
        item1.properties = {"datetime": "2023-12-15T10:00:00Z"}
        item1.geometry = {"type": "Point", "coordinates": [24.0, 60.0]}
        item1.assets = {"visual": Mock(href="https://example.com/1.tif")}

        item2 = Mock()
        item2.id = "item-2"
        item2.properties = {"datetime": "2023-12-20T10:00:00Z"}
        item2.geometry = {"type": "Point", "coordinates": [24.0, 60.0]}
        item2.assets = {"visual": Mock(href="https://example.com/2.tif")}

        mock_search = Mock()
        mock_search.items.return_value = [item1, item2]

        mock_client_instance = Mock()
        mock_client_instance.search.return_value = mock_search
        mock_client_class.open.return_value = mock_client_instance

        mock_pc.sign.side_effect = lambda x: x

        start_date = datetime(2023, 12, 1, tzinfo=UTC)
        end_date = datetime(2023, 12, 31, tzinfo=UTC)

        results = stac_client.search_images(
            geometry=test_geometry,
            start_date=start_date,
            end_date=end_date,
        )

        assert len(results) == 2
        assert results[0]["product_id"] == "item-1"
        assert results[1]["product_id"] == "item-2"
