"""Tests for map projection utilities."""

import pytest
import shapely
from pyproj import CRS
from shapely.geometry import LineString, Point, Polygon

from celestscope_backend.utils.projections import (
    buffer_geom_in_meters,
    get_utm_zone_crs,
)


def test_get_utm_zone_crs_northern_hemisphere_zone_1() -> None:
    """Test UTM zone 1 in northern hemisphere (west of antimeridian)."""
    crs = get_utm_zone_crs(-177.0, 45.0)
    assert crs.to_string() == "EPSG:32601"


def test_get_utm_zone_crs_northern_hemisphere_zone_30() -> None:
    """Test UTM zone 30 in northern hemisphere (Europe)."""
    crs = get_utm_zone_crs(0.0, 51.5)
    assert crs.to_string() == "EPSG:32631"


def test_get_utm_zone_crs_northern_hemisphere_zone_60() -> None:
    """Test UTM zone 60 in northern hemisphere (east of antimeridian)."""
    crs = get_utm_zone_crs(177.0, 45.0)
    assert crs.to_string() == "EPSG:32660"


def test_get_utm_zone_crs_southern_hemisphere_zone_1() -> None:
    """Test UTM zone 1 in southern hemisphere."""
    crs = get_utm_zone_crs(-177.0, -45.0)
    assert crs.to_string() == "EPSG:32701"


def test_get_utm_zone_crs_southern_hemisphere_zone_30() -> None:
    """Test UTM zone 30 in southern hemisphere (South Africa)."""
    crs = get_utm_zone_crs(0.0, -30.0)
    assert crs.to_string() == "EPSG:32731"


def test_get_utm_zone_crs_southern_hemisphere_zone_60() -> None:
    """Test UTM zone 60 in southern hemisphere."""
    crs = get_utm_zone_crs(177.0, -45.0)
    assert crs.to_string() == "EPSG:32760"


def test_get_utm_zone_crs_equator_northern_hemisphere() -> None:
    """Test that equator (lat=0) is treated as northern hemisphere."""
    crs = get_utm_zone_crs(0.0, 0.0)
    assert crs.to_string() == "EPSG:32631"


def test_get_utm_zone_crs_prime_meridian() -> None:
    """Test coordinates on the prime meridian."""
    crs = get_utm_zone_crs(0.0, 51.5)
    assert crs.to_string() == "EPSG:32631"


def test_get_utm_zone_crs_antimeridian_west() -> None:
    """Test coordinates just west of antimeridian."""
    crs = get_utm_zone_crs(-179.9, 0.0)
    assert crs.to_string() == "EPSG:32601"


def test_get_utm_zone_crs_antimeridian_east() -> None:
    """Test coordinates just east of antimeridian."""
    crs = get_utm_zone_crs(179.9, 0.0)
    assert crs.to_string() == "EPSG:32660"


def test_get_utm_zone_crs_zone_boundary_lower() -> None:
    """Test zone boundary at -174 degrees (zone 1/2 boundary)."""
    crs = get_utm_zone_crs(-174.0, 0.0)
    assert crs.to_string() == "EPSG:32602"


def test_get_utm_zone_crs_zone_boundary_upper() -> None:
    """Test zone boundary at 174 degrees."""
    crs = get_utm_zone_crs(174.0, 0.0)
    assert crs.to_string() == "EPSG:32660"


def test_get_utm_zone_crs_invalid_longitude_too_low() -> None:
    """Test that longitude below -180 still calculates zone but may wrap."""
    crs = get_utm_zone_crs(-180.1, 0.0)
    assert crs.to_string() == "EPSG:32601"


def test_get_utm_zone_crs_invalid_longitude_too_high() -> None:
    """Test that longitude above 180 raises ValueError."""
    with pytest.raises(ValueError, match="Invalid longitude value"):
        get_utm_zone_crs(180.1, 0.0)


def test_get_utm_zone_crs_invalid_longitude_far_negative() -> None:
    """Test that very negative longitude raises ValueError."""
    with pytest.raises(ValueError, match="Invalid longitude value"):
        get_utm_zone_crs(-500.0, 0.0)


def test_get_utm_zone_crs_invalid_longitude_far_positive() -> None:
    """Test that very positive longitude raises ValueError."""
    with pytest.raises(ValueError, match="Invalid longitude value"):
        get_utm_zone_crs(500.0, 0.0)


def test_get_utm_zone_crs_helsinki_finland() -> None:
    """Test real location: Helsinki, Finland."""
    crs = get_utm_zone_crs(24.9384, 60.1699)
    assert crs.to_string() == "EPSG:32635"


def test_get_utm_zone_crs_new_york_usa() -> None:
    """Test real location: New York, USA."""
    crs = get_utm_zone_crs(-74.0060, 40.7128)
    assert crs.to_string() == "EPSG:32618"


def test_get_utm_zone_crs_sydney_australia() -> None:
    """Test real location: Sydney, Australia."""
    crs = get_utm_zone_crs(151.2093, -33.8688)
    assert crs.to_string() == "EPSG:32756"


def test_get_utm_zone_crs_cape_town_south_africa() -> None:
    """Test real location: Cape Town, South Africa."""
    crs = get_utm_zone_crs(18.4241, -33.9249)
    assert crs.to_string() == "EPSG:32734"


def test_buffer_geom_in_meters_point_100m() -> None:
    """Test buffering a point by 100 meters."""
    wgs84 = CRS("EPSG:4326")
    point = Point(24.9384, 60.1699)
    buffered = buffer_geom_in_meters(point, wgs84, 100.0)

    assert isinstance(buffered, shapely.geometry.base.BaseGeometry)
    assert buffered.geom_type == "Polygon"
    assert buffered.area > 0

    centroid = buffered.centroid
    assert abs(centroid.x - 24.9384) < 0.0001
    assert abs(centroid.y - 60.1699) < 0.0001


def test_buffer_geom_in_meters_point_1km() -> None:
    """Test buffering a point by 1 kilometer."""
    wgs84 = CRS("EPSG:4326")
    point = Point(0.0, 0.0)
    buffered = buffer_geom_in_meters(point, wgs84, 1000.0)

    assert isinstance(buffered, shapely.geometry.base.BaseGeometry)
    assert buffered.area > 0
    assert buffered.contains(point)


def test_buffer_geom_in_meters_polygon_500m() -> None:
    """Test buffering a polygon by 500 meters."""
    wgs84 = CRS("EPSG:4326")
    polygon = Polygon(
        [(24.9, 60.1), (24.95, 60.1), (24.95, 60.15), (24.9, 60.15), (24.9, 60.1)]
    )
    buffered = buffer_geom_in_meters(polygon, wgs84, 500.0)

    assert isinstance(buffered, shapely.geometry.base.BaseGeometry)
    assert buffered.area > polygon.area
    assert buffered.contains(polygon)


def test_buffer_geom_in_meters_preserves_centroid_location() -> None:
    """Test that buffering preserves approximate centroid location."""
    wgs84 = CRS("EPSG:4326")
    original_point = Point(-74.0060, 40.7128)
    buffered = buffer_geom_in_meters(original_point, wgs84, 500.0)

    centroid = buffered.centroid
    assert abs(centroid.x - original_point.x) < 0.01
    assert abs(centroid.y - original_point.y) < 0.01


def test_buffer_geom_in_meters_northern_hemisphere() -> None:
    """Test buffering in northern hemisphere."""
    wgs84 = CRS("EPSG:4326")
    point = Point(10.0, 50.0)
    buffered = buffer_geom_in_meters(point, wgs84, 100.0)

    assert buffered.area > 0
    assert buffered.contains(point)


def test_buffer_geom_in_meters_southern_hemisphere() -> None:
    """Test buffering in southern hemisphere."""
    wgs84 = CRS("EPSG:4326")
    point = Point(10.0, -50.0)
    buffered = buffer_geom_in_meters(point, wgs84, 100.0)

    assert buffered.area > 0
    assert buffered.contains(point)


def test_buffer_geom_in_meters_near_equator() -> None:
    """Test buffering near the equator."""
    wgs84 = CRS("EPSG:4326")
    point = Point(0.0, 0.0)
    buffered = buffer_geom_in_meters(point, wgs84, 100.0)

    assert buffered.area > 0
    assert buffered.contains(point)


def test_buffer_geom_in_meters_small_distance() -> None:
    """Test buffering with very small distance (10 meters)."""
    wgs84 = CRS("EPSG:4326")
    point = Point(24.9384, 60.1699)
    buffered = buffer_geom_in_meters(point, wgs84, 10.0)

    assert buffered.area > 0
    assert buffered.contains(point)


def test_buffer_geom_in_meters_large_distance() -> None:
    """Test buffering with large distance (10 kilometers)."""
    wgs84 = CRS("EPSG:4326")
    point = Point(24.9384, 60.1699)
    buffered = buffer_geom_in_meters(point, wgs84, 10000.0)

    assert buffered.area > 0
    assert buffered.contains(point)


def test_buffer_geom_in_meters_zero_distance() -> None:
    """Test buffering with zero distance."""
    wgs84 = CRS("EPSG:4326")
    point = Point(24.9384, 60.1699)
    buffered = buffer_geom_in_meters(point, wgs84, 0.0)

    assert buffered.area == 0 or buffered.is_empty or buffered.equals(point)


def test_buffer_geom_in_meters_returns_to_original_crs() -> None:
    """Test that buffered geometry is in the original CRS."""
    wgs84 = CRS("EPSG:4326")
    point = Point(24.9384, 60.1699)
    buffered = buffer_geom_in_meters(point, wgs84, 100.0)

    coords = list(buffered.exterior.coords)
    for x, y in coords:
        assert 24 <= x <= 25
        assert 60 <= y <= 61


def test_buffer_geom_in_meters_linestring() -> None:
    """Test buffering a LineString geometry."""
    wgs84 = CRS("EPSG:4326")
    line = LineString([(24.9, 60.1), (24.95, 60.15)])
    buffered = buffer_geom_in_meters(line, wgs84, 100.0)

    assert buffered.area > 0
    assert buffered.contains(line)


def test_buffer_geom_in_meters_complex_polygon() -> None:
    """Test buffering a complex polygon with multiple vertices."""
    wgs84 = CRS("EPSG:4326")
    polygon = Polygon(
        [
            (24.9, 60.1),
            (24.92, 60.1),
            (24.94, 60.12),
            (24.96, 60.14),
            (24.94, 60.16),
            (24.92, 60.16),
            (24.9, 60.14),
            (24.9, 60.1),
        ]
    )
    buffered = buffer_geom_in_meters(polygon, wgs84, 200.0)

    assert buffered.area > polygon.area
    assert buffered.contains(polygon)


def test_buffer_geom_in_meters_validates_distance_accuracy() -> None:
    """Test that buffer distance is accurate by converting to metric projection."""
    from pyproj import Transformer
    from shapely.ops import transform

    wgs84 = CRS("EPSG:4326")
    buffer_distance = 500.0

    lon, lat = 24.9384, 60.1699
    point_wgs84 = Point(lon, lat)

    buffered_wgs84 = buffer_geom_in_meters(point_wgs84, wgs84, buffer_distance)

    utm_crs = get_utm_zone_crs(lon, lat)
    to_utm = Transformer.from_crs(wgs84, utm_crs, always_xy=True).transform

    point_utm = transform(to_utm, point_wgs84)
    buffered_utm = transform(to_utm, buffered_wgs84)

    distance_to_edge = point_utm.distance(buffered_utm.exterior)

    assert abs(distance_to_edge - buffer_distance) < 1
