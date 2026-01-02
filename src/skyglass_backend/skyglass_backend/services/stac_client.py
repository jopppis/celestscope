"""STAC API client for fetching satellite imagery metadata.

This module provides a client for interacting with STAC (SpatioTemporal Asset Catalog)
APIs to search and retrieve metadata for satellite imagery, specifically Sentinel-2 data
from Microsoft's Planetary Computer.
"""

from datetime import datetime

from pystac import Item
from pystac_client import Client
from pystac_client.collection_client import CollectionClient
from shapely.geometry import Polygon, shape
from tenacity import retry, stop_after_attempt, wait_exponential

from skyglass_backend.models.image import ImageCreate


class STACClientError(Exception):
    """Base exception for STAC client errors."""


class MissingAssetError(STACClientError):
    """STAC item is missing required asset error."""


class STACClient:
    """Client for interacting with STAC APIs.

    This client is configured to work with Microsoft's Planetary Computer STAC API
    but can be adapted for other STAC-compliant APIs.
    """

    def __init__(
        self, api_url: str, collection_id: str, client: Client | None = None
    ) -> None:
        """Initialize the STAC client."""
        self.api_url = api_url
        self.collection_id = collection_id
        self._client = client

    @property
    def client(self) -> Client:
        """Get or create the STAC client.

        Returns:
            Initialized STAC client.
        """
        if self._client is None:
            self._client = Client.open(self.api_url)
        return self._client

    @property
    def collection(self) -> CollectionClient:
        """Get the collection."""
        collection = self.client.get_collection(self.collection_id)

        if not isinstance(collection, CollectionClient):
            raise STACClientError(f"Collection {self.collection_id} is not supported")

        return collection

    def _parse_stac_item(self, stac_item: Item) -> ImageCreate:
        """Parse STAC item to image creation model."""
        properties = stac_item.properties
        instrument = None
        instruments = properties.get("instruments")
        if instruments:
            instrument = instruments[0]

        assets = stac_item.assets
        visual_asset = assets.get("visual")
        if visual_asset is None:
            raise MissingAssetError(
                f"No visual asset available for image {stac_item.id}"
            )
        asset_url = visual_asset.href

        scl_asset = assets.get("SCL")
        scl_asset_url = scl_asset.href if scl_asset else None

        # TODO: Add orbit state?

        return ImageCreate(
            product_id=stac_item.id,
            url=asset_url,
            scl_url=scl_asset_url,
            acquisition_datetime=stac_item.datetime,
            relative_orbit_number=properties.get("sat:relative_orbit"),
            satellite_platform=properties.get("platform"),
            instrument=instrument,
            tile_id=properties.get("s2:mgrs_tile"),
            cloud_cover=properties.get("eo:cloud_cover"),
            snow_cover=properties.get("s2:snow_ice_percentage"),
            geometry=shape(stac_item.geometry).wkt,  # type: ignore[arg-type]
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def search_images(
        self,
        geometry: Polygon,
        start_datetime: datetime,
        end_datetime: datetime,
        max_cloud_cover: float | None = None,
        sortby: str | None = "datetime",
    ) -> list[ImageCreate]:
        """Search for satellite images in a STAC catalog.

        Raises:
            STACClientError: If the search fails.
        """
        try:
            query_filter = {}

            if max_cloud_cover is not None:
                query_filter["eo:cloud_cover"] = {"lt": max_cloud_cover}

            search = self.client.search(
                collections=[self.collection_id],
                intersects=geometry,
                datetime=f"{start_datetime.isoformat()}/{end_datetime.isoformat()}",
                query=query_filter,
                sortby=sortby,
            )

            items = []
            for item in search.items():
                items.append(self._parse_stac_item(item))

        except Exception as e:
            msg = f"Failed to search STAC catalog: {e!s}"
            raise STACClientError(msg) from e

        return items

    def get_item_by_id(self, item_id: str) -> ImageCreate | None:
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
                return None

            return self._parse_stac_item(item)

        except Exception as e:
            msg = f"Failed to retrieve STAC item {item_id}: {e!s}"
            raise STACClientError(msg) from e
