"""Integration tests for STAC API client."""

from datetime import datetime

import pytest
from shapely.geometry import Polygon

from skyglass_backend.constants import (
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.services.stac_client import STACClient

TEST_ITEM_ID = "S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316"


@pytest.fixture
def stac_client():
    """Create a STAC client instance for testing."""
    return STACClient(
        api_url=PLANETARY_COMPUTER_STAC_API_URL,
        collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
    )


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


def test_search_images(stac_client, test_geometry):
    """Test searching images with a Shapely Polygon geometry."""
    start_datetime = datetime(2025, 6, 1)
    end_datetime = datetime(2025, 6, 30)
    results = stac_client.search_images(
        geometry=test_geometry,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        max_cloud_cover=10.0,
    )

    assert len(results) == 1
    result = results[0]

    assert result.product_id == "S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316"
    assert (
        result.url
        == "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/35/V/LG/2025/06/20/S2A_MSIL2A_20250620T100041_N0511_R122_T35VLG_20250620T114316.SAFE/GRANULE/L2A_T35VLG_A052200_20250620T100041/IMG_DATA/R10m/T35VLG_20250620T100041_TCI_10m.tif"
    )


def test_get_item_by_id_success(stac_client):
    """Test retrieving a STAC item by ID."""
    result = stac_client.get_item_by_id(TEST_ITEM_ID)

    assert result.product_id == TEST_ITEM_ID
    # more asserts


def test_get_item_by_id_not_found(stac_client):
    """Test error when item is not found."""
    item = stac_client.get_item_by_id("nonexistent-item")

    assert item is None
