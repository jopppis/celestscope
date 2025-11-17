"""Map projection related functionality."""

from pyproj import CRS, Transformer
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform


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

    crs_str = f"EPSG:{epsg_code}"

    return CRS(crs_str)


def buffer_geom_in_meters(
    geom: BaseGeometry, crs: CRS, distance_meters: float
) -> BaseGeometry:
    """Add buffer to geometry in meters.

    Since geographical coordinates systems like WGS84 (EPSG:4326) define units
    in degress, the required buffer (in coordinate units, i.e. degrees) will
    depend on the latitude. Add a buffer in UTM Zone projection and covert back
    to original CRS.
    """
    centroid = geom.centroid
    lon, lat = centroid.x, centroid.y
    utm_crs = get_utm_zone_crs(lon, lat)

    to_utm = Transformer.from_crs(crs, utm_crs, always_xy=True).transform
    from_utm = Transformer.from_crs(utm_crs, crs, always_xy=True).transform

    geom_utm = transform(to_utm, geom)

    buffered_geom = geom_utm.buffer(distance_meters)

    return transform(from_utm, buffered_geom)
