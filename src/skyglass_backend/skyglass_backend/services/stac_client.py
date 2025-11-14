"""STAC API client for fetching satellite imagery metadata.

This module provides a client for interacting with STAC (SpatioTemporal Asset Catalog)
APIs to search and retrieve metadata for satellite imagery, specifically Sentinel-2 data
from Microsoft's Planetary Computer.
"""

from datetime import datetime
from typing import Any

import planetary_computer
from pystac_client import Client
from pystac_client.item_search import ItemSearch
from shapely.geometry import Polygon, mapping, shape
from tenacity import retry, stop_after_attempt, wait_exponential

from skyglass_backend.core.config import settings


class STACClientError(Exception):
    """Base exception for STAC client errors."""


class STACClient:
    """Client for interacting with STAC APIs.

    This client is configured to work with Microsoft's Planetary Computer STAC API
    but can be adapted for other STAC-compliant APIs.
    """

    def __init__(
        self,
        api_url: str | None = None,
        collection_id: str | None = None,
    ) -> None:
        """Initialize the STAC client.

        Args:
            api_url: STAC API endpoint URL. Defaults to settings.STAC_API_URL.
            collection_id: STAC collection identifier. Defaults to settings.STAC_COLLECTION_ID.
        """
        self.api_url = api_url or settings.STAC_API_URL
        self.collection_id = collection_id or settings.STAC_COLLECTION_ID
        self._client: Client | None = None

    @property
    def client(self) -> Client:
        """Get or create the STAC client.

        Returns:
            Initialized STAC client.
        """
        if self._client is None:
            self._client = Client.open(self.api_url)
        return self._client

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def search_images(
        self,
        geometry: dict[str, Any] | Polygon,
        start_date: datetime,
        end_date: datetime,
        max_cloud_cover: float | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Search for satellite images in a STAC catalog.

        Args:
            geometry: GeoJSON geometry or Shapely Polygon defining the area of interest.
            start_date: Start of the date range for image acquisition.
            end_date: End of the date range for image acquisition.
            max_cloud_cover: Maximum cloud cover percentage (0-100). Defaults to settings.STAC_MAX_CLOUD_COVER.
            limit: Maximum number of results to return. Defaults to settings.STAC_SEARCH_LIMIT.

        Returns:
            List of STAC items as dictionaries containing image metadata.

        Raises:
            STACClientError: If the search fails.
        """
        try:
            if max_cloud_cover is None:
                max_cloud_cover = settings.STAC_MAX_CLOUD_COVER

            if limit is None:
                limit = settings.STAC_SEARCH_LIMIT

            if isinstance(geometry, Polygon):
                geom_dict = mapping(geometry)
            else:
                geom_dict = geometry

            query_filter = {
                "eo:cloud_cover": {"lt": max_cloud_cover},
            }

            search = self.client.search(
                collections=[self.collection_id],
                intersects=geom_dict,
                datetime=f"{start_date.isoformat()}/{end_date.isoformat()}",
                query=query_filter,
                limit=limit,
            )

            items = []
            for item in search.items():
                signed_item = planetary_computer.sign(item)
                items.append(self._extract_metadata(signed_item))

            return items

        except Exception as e:
            msg = f"Failed to search STAC catalog: {e!s}"
            raise STACClientError(msg) from e

    def _extract_metadata(self, item: Any) -> dict[str, Any]:
        """Extract relevant metadata from a STAC item.

        Args:
            item: STAC item object.

        Returns:
            Dictionary containing extracted and normalized metadata.
        """
        properties = item.properties
        assets = item.assets

        visual_asset = assets.get("visual") or assets.get("rendered_preview")
        asset_url = visual_asset.href if visual_asset else ""

        geom = shape(item.geometry)
        if hasattr(geom, "wkt"):
            geometry_wkt = geom.wkt
        else:
            geometry_wkt = ""

        return {
            "product_id": item.id,
            "acquisition_datetime": datetime.fromisoformat(
                properties.get("datetime", "").replace("Z", "+00:00")
            ),
            "geometry": geometry_wkt,
            "url": asset_url,
            "processing_version": properties.get("s2:processing_baseline"),
            "relative_orbit_number": properties.get("sat:relative_orbit"),
            "satellite_platform": properties.get("platform"),
            "instrument": properties.get("instruments", [None])[0],
            "tile_id": properties.get("s2:mgrs_tile"),
            "data_coverage": properties.get("s2:data_coverage_percentage"),
            "cloud_cover": properties.get("eo:cloud_cover"),
            "snow_cover": properties.get("s2:snow_ice_percentage"),
        }

    def get_item_by_id(self, item_id: str) -> dict[str, Any]:
        """Retrieve a specific STAC item by its ID.

        Args:
            item_id: STAC item identifier.

        Returns:
            Dictionary containing the item's metadata.

        Raises:
            STACClientError: If the item cannot be retrieved.
        """
        try:
            collection = self.client.get_collection(self.collection_id)
            item = collection.get_item(item_id)

            if item is None:
                msg = f"Item {item_id} not found in collection {self.collection_id}"
                raise STACClientError(msg)

            signed_item = planetary_computer.sign(item)
            return self._extract_metadata(signed_item)

        except Exception as e:
            msg = f"Failed to retrieve STAC item {item_id}: {e!s}"
            raise STACClientError(msg) from e
