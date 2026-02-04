"""Helper functions for STAC operations.

This module provides reusable functions for fetching and loading STAC items
that can be used across different services, including scene processing and tiling.
"""

import odc.stac
import xarray as xr
from pystac import Item
from shapely.geometry import Polygon

from celestscope_backend.models import Scene
from celestscope_backend.services.stac_client import STACClient


class StacHandlingError(Exception):
    """Base exception for STAC handling errors."""


def fetch_stac_items(
    stac_client: STACClient, scene: Scene, signed: bool = False
) -> list[Item]:
    """Fetch raw STAC items for a scene's images.

    Args:
        scene: Scene with linked images.
        stac_client: STAC client instance.
        signed: Whether to sign the items.

    Returns:
        List of pystac Item objects.

    Raises:
        StacHandlingError: If no STAC items are found.
    """
    product_ids = [img.product_id for img in scene.images]
    stac_items = stac_client.get_items_by_ids(product_ids, signed=signed)

    if not stac_items:
        msg = f"No STAC items found for scene {scene.id}"
        raise StacHandlingError(msg)

    return stac_items


def load_mosaic(
    stac_items: list[Item],
    bbox: Polygon,
    bands: list[str],
    groupby: str,
) -> xr.Dataset:
    """Load and mosaic STAC items.

    Args:
        stac_items: Signed STAC items.
        bbox: Bounding box to load (in WGS84).
        bands: List of band names to load.
        groupby: Group by field to use for mosaicking.

    Returns:
        xarray Dataset with mosaicked data.

    Raises:
        StacHandlingError: If required bands are missing from items.
    """
    for item in stac_items:
        for band in bands:
            if band not in item.assets:
                raise StacHandlingError(f"{band} asset not found for item {item.id}")

    minx, miny, maxx, maxy = bbox.bounds

    result: xr.Dataset = odc.stac.load(
        stac_items,
        bands=bands,
        groupby=groupby,
        bbox=(minx, miny, maxx, maxy),
        crs="utm",  # Auto-select correct UTM zone
        chunks={"x": 2048, "y": 2048},
        stac_cfg={
            "sentinel-2-l2a": {
                "assets": {
                    "*": {"data_type": "uint16", "nodata": 0},
                    "SCL": {"data_type": "uint8", "nodata": 0},
                }
            }
        },
    )
    return result
