"""Test fixtures for scene processing tests."""

import json
from pathlib import Path

import numpy as np
import pystac
import rioxarray as rxr  # noqa: F401 - enables .rio accessor
import xarray as xr

FIXTURES_DIR = Path(__file__).parent


def load_stac_item() -> pystac.Item:
    """Load single STAC item from fixture."""
    with open(FIXTURES_DIR / "stac_item.json") as f:
        return pystac.Item.from_dict(json.load(f))


def load_datatake_items() -> list[pystac.Item]:
    """Load datatake items (multiple tiles from same pass) from fixture."""
    with open(FIXTURES_DIR / "datatake_items.json") as f:
        items_data = json.load(f)
    return [pystac.Item.from_dict(item) for item in items_data]


class MockSTACClient:
    """Mock STAC client that returns items from fixtures."""

    def __init__(self, items: list[pystac.Item] | None = None):
        """Initialize with items to return.

        Args:
            items: List of pystac Items to return. If None, loads from fixtures.
        """
        self._items = items if items is not None else [load_stac_item()]

    def get_items_by_ids(
        self, item_ids: list[str], signed: bool = False
    ) -> list[pystac.Item]:
        """Return items matching the given IDs."""
        return [item for item in self._items if item.id in item_ids]

    def search_images(self, *args, **kwargs):
        """Mock search - not used in scene processing tests."""
        return []


def create_mock_xarray_dataset(
    width: int = 100,
    height: int = 100,
    bands: list[str] | None = None,
    epsg: int = 32622,
) -> xr.Dataset:
    """Create a mock xarray Dataset similar to odc-stac output.

    odc-stac returns each band as a separate (time, y, x) array.

    Args:
        width: Width in pixels.
        height: Height in pixels.
        bands: Band names to include. Defaults to ["B04", "B03", "B02"].
        epsg: EPSG code for spatial_ref.

    Returns:
        Mock xarray Dataset with realistic structure.
    """
    from pyproj import CRS

    if bands is None:
        bands = ["B04", "B03", "B02"]

    x_coords = np.arange(399960, 399960 + width * 10, 10)
    y_coords = np.arange(2100000, 2100000 - height * 10, -10)

    data_vars = {}
    for band in bands:
        if band in ("B04", "B03", "B02"):
            # Individual bands: (time, y, x) as uint16 reflectance (0-10000+)
            rng = np.random.default_rng()
            data = rng.integers(0, 10000, (1, height, width), dtype=np.uint16)
            data_vars[band] = xr.DataArray(
                data,
                dims=["time", "y", "x"],
                coords={"time": [0], "y": y_coords, "x": x_coords},
            )
        elif band == "SCL":
            # Scene classification: (time, y, x) as uint8
            # Use value 4 (vegetation) as default, some clouds (8, 9)
            data = np.full((1, height, width), 4, dtype=np.uint8)
            # Add some cloud pixels
            data[0, :10, :10] = 8  # medium probability clouds
            data[0, :5, :5] = 9  # high probability clouds
            data_vars[band] = xr.DataArray(
                data,
                dims=["time", "y", "x"],
                coords={"time": [0], "y": y_coords, "x": x_coords},
            )

    ds = xr.Dataset(data_vars)

    crs = CRS.from_epsg(epsg)
    return ds.rio.write_crs(crs)
