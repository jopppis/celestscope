"""Tests for STAC API client."""

# ruff: noqa
from datetime import UTC, datetime

from pystac_client.item_search import Item

TEST_ITEM = Item(
    id="S2C_MSIL2A_20250725T095051_R079_T35VLG_20250725T133315",
    bbox=[23.3706384, 59.4029675, 25.4095273, 60.426385],
    collection_id="sentinel-2-l2a",
    datetime=datetime(2025, 7, 25, 9, 50, 51, 25000, tzinfo=UTC),
    geometry="{'type': 'Polygon', 'coordinates': [[[23.3706384, 60.386986], [25.3616245, 60.426385], [25.4095273, 59.4408433], [23.4765375, 59.4029675], [23.3706384, 60.386986]]]}",
    common_metadata={"instruments": ["msi"], "platform": "Sentinel-2C"},
    assets={},
    extra_fields={
        "eo": {
            "cloud_cover": 2.77,
            "snow_cover": None,
            "properties": {
                "datetime": "2025-07-25T09:50:51.025000Z",
                "platform": "Sentinel-2C",
                "instruments": ["msi"],
                "s2:mgrs_tile": "35VLG",
                "constellation": "Sentinel 2",
                "s2:granule_id": "S2C_OPER_MSI_L2A_TL_2CPS_20250725T133315_A004625_T35VLG_N05.11",
                "eo:cloud_cover": 2.779914,
                "s2:datatake_id": "GS2C_20250725T095051_004625_N05.11",
                "s2:product_uri": "S2C_MSIL2A_20250725T095051_N0511_R079_T35VLG_20250725T133315.SAFE",
                "s2:datastrip_id": "S2C_OPER_MSI_L2A_DS_2CPS_20250725T133315_S20250725T095133_N05.11",
                "s2:product_type": "S2MSI2A",
                "sat:orbit_state": "descending",
                "s2:datatake_type": "INS-NOBS",
                "s2:generation_time": "2025-07-25T13:33:15.000000Z",
                "sat:relative_orbit": 79,
                "s2:water_percentage": 62.869555,
                "s2:mean_solar_zenith": 40.8452618812867,
                "s2:mean_solar_azimuth": 167.460528689979,
                "s2:processing_baseline": "05.11",
                "s2:snow_ice_percentage": 1e-05,
                "s2:vegetation_percentage": 30.322576,
                "s2:thin_cirrus_percentage": 0.654454,
                "s2:cloud_shadow_percentage": 1.334166,
                "s2:nodata_pixel_percentage": 0.0,
                "s2:unclassified_percentage": 0.332603,
                "s2:not_vegetated_percentage": 2.189907,
                "s2:degraded_msi_data_percentage": 0.0146,
                "s2:high_proba_clouds_percentage": 1.206051,
                "s2:reflectance_conversion_factor": 0.968659081527611,
                "s2:medium_proba_clouds_percentage": 0.91941,
                "s2:saturated_defective_pixel_percentage": 0.0,
                "proj:code": "EPSG:32635",
            },
        }
    },
)
# assets =
# {'AOT': <Asset href=https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/07...A/R10m/T35VLG_20250725T095051_AOT_10m.tif>, 'B01': <Asset href=https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/07...A/R60m/T35VLG_20250725T095051_B01_60m.tif>, 'B02': <Asset href=https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/07...A/R10m/T35VLG_20250725T095051_B02_10m.tif>, 'B03': <Asset href=https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/07...A/R10m/T35VLG_20250725T095051_B03_10m.tif>, 'B04': <Asset href=https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/07...A/R10m/T35VLG_20250725T095051_B04_10m.tif>, 'B05': <Asset href=https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/07...A/R20m/T35VLG_20250725T095051_B05_20m.tif>, 'B06': <Asset href=https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/07...A/R20m/T35VLG_20250725T095051_B06_20m.tif>, 'B07': <Asset href=https://sentinel2l2a01.blob.cor...


# @pytest.fixture
# def stac_client():
#     """Create a STAC client instance for testing."""
#     return STACClient(
#         api_url=PLANETARY_COMPUTER_STAC_API_URL,
#         collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
#     )


# @pytest.fixture
# def mock_stac_item():
#     """Create a mock STAC item."""
#     item = Mock()
#     item.id = "S2A_MSIL2A_20231215T103431_N0509_R108_T32UPC_20231215T143328"
#     item.properties = {
#         "datetime": "2023-12-15T10:34:31Z",
#         "s2:processing_baseline": "05.09",
#         "sat:relative_orbit": 108,
#         "platform": "sentinel-2a",
#         "instruments": ["msi"],
#         "s2:mgrs_tile": "32UPC",
#         "s2:data_coverage_percentage": 98.5,
#         "eo:cloud_cover": 5.2,
#         "s2:snow_ice_percentage": 0.1,
#     }
#     item.geometry = {
#         "type": "Polygon",
#         "coordinates": [
#             [
#                 [24.0, 60.0],
#                 [25.0, 60.0],
#                 [25.0, 61.0],
#                 [24.0, 61.0],
#                 [24.0, 60.0],
#             ]
#         ],
#     }
#     item.assets = {
#         "visual": Mock(href="https://example.com/visual.tif"),
#     }
#     return item


# @pytest.fixture
# def test_geometry():
#     """Create a test geometry (polygon around Helsinki)."""
#     return Polygon(
#         [
#             [24.0, 60.0],
#             [25.0, 60.0],
#             [25.0, 61.0],
#             [24.0, 61.0],
#             [24.0, 60.0],
#         ]
#     )


# def test_init_default_settings(self, stac_client):
#     """Test client initialization with default settings."""
#     assert stac_client.api_url == "https://planetarycomputer.microsoft.com/api/stac/v1"
#     assert stac_client.collection_id == "sentinel-2-l2a"
#     assert stac_client._client is None


# def test_init_custom_settings(self):
#     """Test client initialization with custom settings."""
#     client = STACClient(
#         api_url="https://custom.api/stac",
#         collection_id="custom-collection",
#     )
#     assert client.api_url == "https://custom.api/stac"
#     assert client.collection_id == "custom-collection"


# @patch("skyglass_backend.services.stac_client.Client")
# def test_client_property_lazy_initialization(self, mock_client_class, stac_client):
#     """Test that the client property lazily initializes the STAC client."""
#     mock_client_instance = Mock()
#     mock_client_class.open.return_value = mock_client_instance

#     assert stac_client._client is None

#     client = stac_client.client
#     assert client is mock_client_instance
#     mock_client_class.open.assert_called_once_with(stac_client.api_url)

#     client_again = stac_client.client
#     assert client_again is mock_client_instance
#     mock_client_class.open.assert_called_once()


# @patch("skyglass_backend.services.stac_client.Client")
# @patch("skyglass_backend.services.stac_client.planetary_computer")
# def test_search_images_with_polygon(
#     self, mock_pc, mock_client_class, stac_client, test_geometry, mock_stac_item
# ):
#     """Test searching images with a Shapely Polygon geometry."""
#     mock_search = Mock()
#     mock_search.items.return_value = [mock_stac_item]

#     mock_client_instance = Mock()
#     mock_client_instance.search.return_value = mock_search
#     mock_client_class.open.return_value = mock_client_instance

#     mock_pc.sign.return_value = mock_stac_item

#     start_date = datetime(2023, 12, 1, tzinfo=UTC)
#     end_date = datetime(2023, 12, 31, tzinfo=UTC)

#     results = stac_client.search_images(
#         geometry=test_geometry,
#         start_date=start_date,
#         end_date=end_date,
#         max_cloud_cover=10.0,
#         limit=50,
#     )

#     assert len(results) == 1
#     assert results[0]["product_id"] == mock_stac_item.id
#     assert results[0]["cloud_cover"] == 5.2
#     assert results[0]["satellite_platform"] == "sentinel-2a"

#     mock_client_instance.search.assert_called_once()
#     call_kwargs = mock_client_instance.search.call_args[1]
#     assert call_kwargs["collections"] == ["sentinel-2-l2a"]
#     assert call_kwargs["limit"] == 50
#     assert call_kwargs["query"]["eo:cloud_cover"]["lt"] == 10.0


# @patch("skyglass_backend.services.stac_client.Client")
# @patch("skyglass_backend.services.stac_client.planetary_computer")
# def test_search_images_with_geojson(
#     self,
#     mock_pc,
#     mock_client_class,
#     stac_client,
#     test_geometry_geojson,
#     mock_stac_item,
# ):
#     """Test searching images with a GeoJSON geometry dict."""
#     mock_search = Mock()
#     mock_search.items.return_value = [mock_stac_item]

#     mock_client_instance = Mock()
#     mock_client_instance.search.return_value = mock_search
#     mock_client_class.open.return_value = mock_client_instance

#     mock_pc.sign.return_value = mock_stac_item

#     start_date = datetime(2023, 12, 1, tzinfo=UTC)
#     end_date = datetime(2023, 12, 31, tzinfo=UTC)

#     results = stac_client.search_images(
#         geometry=test_geometry_geojson,
#         start_date=start_date,
#         end_date=end_date,
#     )

#     assert len(results) == 1
#     mock_client_instance.search.assert_called_once()
#     call_kwargs = mock_client_instance.search.call_args[1]
#     assert call_kwargs["intersects"] == test_geometry_geojson


# @patch("skyglass_backend.services.stac_client.Client")
# @patch("skyglass_backend.services.stac_client.planetary_computer")
# def test_search_images_default_parameters(
#     self, mock_pc, mock_client_class, stac_client, test_geometry, mock_stac_item
# ):
#     """Test searching images with default cloud cover and limit parameters."""
#     mock_search = Mock()
#     mock_search.items.return_value = [mock_stac_item]

#     mock_client_instance = Mock()
#     mock_client_instance.search.return_value = mock_search
#     mock_client_class.open.return_value = mock_client_instance

#     mock_pc.sign.return_value = mock_stac_item

#     start_date = datetime(2023, 12, 1, tzinfo=UTC)
#     end_date = datetime(2023, 12, 31, tzinfo=UTC)

#     results = stac_client.search_images(
#         geometry=test_geometry,
#         start_date=start_date,
#         end_date=end_date,
#     )

#     assert len(results) == 1

#     call_kwargs = mock_client_instance.search.call_args[1]
#     assert call_kwargs["query"]["eo:cloud_cover"]["lt"] == 20.0
#     assert call_kwargs["limit"] == 100


# @patch("skyglass_backend.services.stac_client.Client")
# def test_search_images_error_handling(
#     self, mock_client_class, stac_client, test_geometry
# ):
#     """Test error handling in search_images."""
#     mock_client_instance = Mock()
#     mock_client_instance.search.side_effect = Exception("API Error")
#     mock_client_class.open.return_value = mock_client_instance

#     start_date = datetime(2023, 12, 1, tzinfo=UTC)
#     end_date = datetime(2023, 12, 31, tzinfo=UTC)

#     with pytest.raises(STACClientError, match="Failed to search STAC catalog"):
#         stac_client.search_images(
#             geometry=test_geometry,
#             start_date=start_date,
#             end_date=end_date,
#         )


# def test_extract_metadata(self, stac_client, mock_stac_item):
#     """Test metadata extraction from STAC item."""
#     metadata = stac_client._extract_metadata(mock_stac_item)

#     assert metadata["product_id"] == mock_stac_item.id
#     assert isinstance(metadata["acquisition_datetime"], datetime)
#     assert metadata["acquisition_datetime"].year == 2023
#     assert metadata["acquisition_datetime"].month == 12
#     assert metadata["acquisition_datetime"].day == 15
#     assert metadata["url"] == "https://example.com/visual.tif"
#     assert metadata["processing_version"] == "05.09"
#     assert metadata["relative_orbit_number"] == 108
#     assert metadata["satellite_platform"] == "sentinel-2a"
#     assert metadata["instrument"] == "msi"
#     assert metadata["tile_id"] == "32UPC"
#     assert metadata["data_coverage"] == 98.5
#     assert metadata["cloud_cover"] == 5.2
#     assert metadata["snow_cover"] == 0.1
#     assert isinstance(metadata["geometry"], str)


# def test_extract_metadata_missing_visual_asset(self, stac_client):
#     """Test metadata extraction when visual asset is missing."""
#     item = Mock()
#     item.id = "test-item"
#     item.properties = {
#         "datetime": "2023-12-15T10:34:31Z",
#     }
#     item.geometry = {
#         "type": "Point",
#         "coordinates": [24.0, 60.0],
#     }
#     item.assets = {}

#     metadata = stac_client._extract_metadata(item)
#     assert metadata["url"] == ""


# def test_extract_metadata_rendered_preview_fallback(self, stac_client):
#     """Test metadata extraction falls back to rendered_preview asset."""
#     item = Mock()
#     item.id = "test-item"
#     item.properties = {
#         "datetime": "2023-12-15T10:34:31Z",
#     }
#     item.geometry = {
#         "type": "Point",
#         "coordinates": [24.0, 60.0],
#     }
#     item.assets = {
#         "rendered_preview": Mock(href="https://example.com/preview.png"),
#     }

#     metadata = stac_client._extract_metadata(item)
#     assert metadata["url"] == "https://example.com/preview.png"


# @patch("skyglass_backend.services.stac_client.Client")
# @patch("skyglass_backend.services.stac_client.planetary_computer")
# def test_get_item_by_id_success(
#     self, mock_pc, mock_client_class, stac_client, mock_stac_item
# ):
#     """Test retrieving a STAC item by ID."""
#     mock_collection = Mock()
#     mock_collection.get_item.return_value = mock_stac_item

#     mock_client_instance = Mock()
#     mock_client_instance.get_collection.return_value = mock_collection
#     mock_client_class.open.return_value = mock_client_instance

#     mock_pc.sign.return_value = mock_stac_item

#     result = stac_client.get_item_by_id(mock_stac_item.id)

#     assert result["product_id"] == mock_stac_item.id
#     mock_client_instance.get_collection.assert_called_once_with("sentinel-2-l2a")
#     mock_collection.get_item.assert_called_once_with(mock_stac_item.id)


# @patch("skyglass_backend.services.stac_client.Client")
# def test_get_item_by_id_not_found(self, mock_client_class, stac_client):
#     """Test error when item is not found."""
#     mock_collection = Mock()
#     mock_collection.get_item.return_value = None

#     mock_client_instance = Mock()
#     mock_client_instance.get_collection.return_value = mock_collection
#     mock_client_class.open.return_value = mock_client_instance

#     with pytest.raises(STACClientError, match="Item .* not found"):
#         stac_client.get_item_by_id("nonexistent-item")


# @patch("skyglass_backend.services.stac_client.Client")
# def test_get_item_by_id_error(self, mock_client_class, stac_client):
#     """Test error handling in get_item_by_id."""
#     mock_client_instance = Mock()
#     mock_client_instance.get_collection.side_effect = Exception("API Error")
#     mock_client_class.open.return_value = mock_client_instance

#     with pytest.raises(STACClientError, match="Failed to retrieve STAC item"):
#         stac_client.get_item_by_id("test-item")


# @patch("skyglass_backend.services.stac_client.Client")
# @patch("skyglass_backend.services.stac_client.planetary_computer")
# def test_search_images_multiple_items(
#     self, mock_pc, mock_client_class, stac_client, test_geometry
# ):
#     """Test searching images returns multiple items."""
#     item1 = Mock()
#     item1.id = "item-1"
#     item1.properties = {"datetime": "2023-12-15T10:00:00Z"}
#     item1.geometry = {"type": "Point", "coordinates": [24.0, 60.0]}
#     item1.assets = {"visual": Mock(href="https://example.com/1.tif")}

#     item2 = Mock()
#     item2.id = "item-2"
#     item2.properties = {"datetime": "2023-12-20T10:00:00Z"}
#     item2.geometry = {"type": "Point", "coordinates": [24.0, 60.0]}
#     item2.assets = {"visual": Mock(href="https://example.com/2.tif")}

#     mock_search = Mock()
#     mock_search.items.return_value = [item1, item2]

#     mock_client_instance = Mock()
#     mock_client_instance.search.return_value = mock_search
#     mock_client_class.open.return_value = mock_client_instance

#     mock_pc.sign.side_effect = lambda x: x

#     start_date = datetime(2023, 12, 1, tzinfo=UTC)
#     end_date = datetime(2023, 12, 31, tzinfo=UTC)

#     results = stac_client.search_images(
#         geometry=test_geometry,
#         start_date=start_date,
#         end_date=end_date,
#     )

#     assert len(results) == 2
#     assert results[0]["product_id"] == "item-1"
#     assert results[1]["product_id"] == "item-2"
