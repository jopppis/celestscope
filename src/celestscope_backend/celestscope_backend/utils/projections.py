"""Map projection related functionality."""

from collections.abc import Callable
from typing import Any

from pyproj import CRS, Transformer
from shapely.geometry import Polygon
from shapely.ops import transform

from celestscope_backend.constants import CRS_WGS_84

DEFAULT_UTM_GRID_SIZE = 10.0  # Sentinel-2 resolution in meters


def get_utm_zone_crs(lon: float, lat: float) -> CRS:
    """Determine UTM zone CRS for given geographical coordinates."""
    utm_zone = int((lon + 180) / 6) + 1

    min_zone = 1
    max_zone = 60

    if not min_zone <= utm_zone <= max_zone:
        raise ValueError(f"Invalid longitude value ({lon})")

    # Northern hemisphere: 32600 + zone
    # Southern hemisphere: 32700 + zone
    starting_number = 32600 if lat >= 0 else 32700
    epsg_code = starting_number + utm_zone

    return CRS(f"EPSG:{epsg_code}")


def get_geometry_utm_zone_crs(geom: Polygon, crs: CRS) -> CRS:
    """Get UTM zone CRS for a geometry.

    Find optimal UTM CRS for a geometry's centroid.

    Args:
        geom: Input polygon geometry.
        crs: Coordinate reference system of the input geometry.

    Returns:
        UTM CRS for the geometry's centroid.
    """
    if crs != CRS_WGS_84:
        to_wgs_84 = Transformer.from_crs(crs, CRS_WGS_84, always_xy=True).transform
        geom_wgs_84 = transform(to_wgs_84, geom)
    else:
        geom_wgs_84 = geom

    centroid_wgs_84 = geom_wgs_84.centroid
    lon, lat = centroid_wgs_84.x, centroid_wgs_84.y
    return get_utm_zone_crs(lon, lat)


def _to_utm(
    geom: Polygon, crs: CRS
) -> tuple[Polygon, Callable[[Any, Any], tuple[Any, Any]]]:
    """Transform geometry to UTM and return reverse transformer.

    Args:
        geom: Input polygon geometry.
        crs: Coordinate reference system of the input geometry.

    Returns:
        Tuple of (geometry in UTM, reverse transform function).
    """
    utm_crs = get_geometry_utm_zone_crs(geom, crs)

    to_utm = Transformer.from_crs(crs, utm_crs, always_xy=True).transform
    from_utm = Transformer.from_crs(utm_crs, crs, always_xy=True).transform

    return transform(to_utm, geom), from_utm


def buffer_geom_in_meters(geom: Polygon, crs: CRS, distance_meters: float) -> Polygon:
    """Add buffer to geometry in meters.

    Since geographical coordinates systems like WGS84 (EPSG:4326) define units
    in degrees, the required buffer (in coordinate units, i.e. degrees) will
    depend on the latitude. Add a buffer in UTM Zone projection and convert back
    to original CRS.
    """
    geom_utm, from_utm = _to_utm(geom, crs)
    buffered_geom = geom_utm.buffer(distance_meters)
    return transform(from_utm, buffered_geom)  # type: ignore[arg-type]


def get_geom_area_sq_meters(geom: Polygon, crs: CRS) -> float:
    """Calculate area of polygon in square meters.

    Since geographical coordinates systems like WGS84 (EPSG:4326) define units
    in degrees, convert the geometry to UTM Zone projection and calculate the
    projected area.
    """
    geom_utm, _ = _to_utm(geom, crs)
    return geom_utm.area
