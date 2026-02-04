"""Tile serving module for COG imagery."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import httpx
import jwt
import planetary_computer
from fastapi import APIRouter, HTTPException, Query, Request, Response
from rasterio.crs import CRS
from rio_tiler.io import Reader  # type: ignore[attr-defined]
from rio_tiler.models import ImageData
from rio_tiler.mosaic import mosaic_reader  # type: ignore[attr-defined]
from shapely import unary_union

from celestscope_backend.api.deps import CurrentUser, SessionDep
from celestscope_backend.core.config import settings
from celestscope_backend.core.limiter import limiter
from celestscope_backend.core.logging import get_logger
from celestscope_backend.models import Scene

router = APIRouter(tags=["tiles"])
logger = get_logger(__name__)

TILE_TOKEN_EXPIRE_MINUTES = 60
WGS84 = CRS.from_epsg(4326)
MIN_ZOOM = 6
MAX_ZOOM = 20

SENTINEL_HUB_MIN_ZOOM = 6
SENTINEL_HUB_MAX_ZOOM = 14


def create_tile_token(scene_id: uuid.UUID, user_id: uuid.UUID) -> str:
    """Create a short-lived token for tile access."""
    expire = datetime.now(UTC) + timedelta(minutes=TILE_TOKEN_EXPIRE_MINUTES)
    payload = {
        "scene_id": str(scene_id),
        "user_id": str(user_id),
        "exp": expire,
        "type": "tile_access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def verify_tile_token(token: str, scene_id: uuid.UUID) -> uuid.UUID | None:
    """Verify a tile access token. Returns user_id if valid."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != "tile_access":
            return None
        if payload.get("scene_id") != str(scene_id):
            return None
        return uuid.UUID(payload["user_id"])
    except jwt.PyJWTError:
        return None


def validate_tile_coordinates(z: int, x: int, y: int) -> None:
    """Validate tile coordinates to prevent DoS attacks.

    Args:
        z: Zoom level
        x: Tile X coordinate
        y: Tile Y coordinate

    Raises:
        HTTPException: If coordinates are invalid
    """
    if z < MIN_ZOOM or z > MAX_ZOOM:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid zoom level: {z}. Must be between {MIN_ZOOM} and {MAX_ZOOM}",
        )

    max_coord = 2**z - 1
    if x < 0 or x > max_coord:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid x coordinate: {x}. Must be between 0 and {max_coord} for zoom {z}",
        )

    if y < 0 or y > max_coord:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid y coordinate: {y}. Must be between 0 and {max_coord} for zoom {z}",
        )


@router.get("/scenes/{scene_id}/tiles/token")
@limiter.limit(settings.TILE_TOKEN_RATE_LIMIT)
def get_tile_token(
    request: Request,
    scene_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, str]:
    """Get a short-lived token for accessing scene tiles.

    This token should be included in tile URLs as a query parameter.
    Rate limited to prevent abuse.
    """
    scene = session.get(Scene, scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    if (
        not current_user.is_admin
        and scene.monitoring_aoi.monitoring.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this scene",
        )

    if not scene.images:
        raise HTTPException(status_code=404, detail="Scene has no satellite images")

    token = create_tile_token(scene_id, current_user.id)
    return {"token": token}


@router.get("/scenes/{scene_id}/tiles/{z}/{x}/{y}.png")
@limiter.limit(settings.TILE_RATE_LIMIT)
def get_scene_tile(
    request: Request,
    scene_id: uuid.UUID,
    z: int,
    x: int,
    y: int,
    session: SessionDep,
    token: Annotated[str, Query(description="Tile access token")],
) -> Response:
    """Get a tile from the scene's satellite imagery.

    Serves XYZ tiles from the scene's associated satellite images (COGs).
    Handles reprojection from the source CRS to Web Mercator (EPSG:3857).
    Requires a valid tile access token obtained from the token endpoint.
    Rate limited to prevent abuse.
    """
    validate_tile_coordinates(z, x, y)

    user_id = verify_tile_token(token, scene_id)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired tile token")

    scene = session.get(Scene, scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    if not scene.images:
        raise HTTPException(status_code=404, detail="Scene has no satellite images")

    try:
        signed_urls = [planetary_computer.sign(image.url) for image in scene.images]

        def tiler(src_path: str, x: int, y: int, z: int) -> ImageData:
            with Reader(src_path) as src:
                result: ImageData = src.tile(x, y, z)
                return result

        tile, _ = mosaic_reader(signed_urls, tiler, x, y, z)
        content = tile.render(img_format="PNG")

        return Response(
            content=content,
            media_type="image/png",
            headers={
                "Cache-Control": "public, max-age=86400",
            },
        )
    except Exception as e:
        logger.warning("failed to get tile", z=z, x=x, y=y, error=str(e))
        raise HTTPException(status_code=404, detail="Tile not found") from e


@router.get("/scenes/{scene_id}/tiles/tilejson.json")
@limiter.limit(settings.TILE_TOKEN_RATE_LIMIT)
def get_scene_tilejson(
    request: Request,
    scene_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Get TileJSON metadata for a scene's satellite imagery.

    Returns TileJSON 2.2.0 compatible metadata including bounds and zoom levels.
    Also includes a tile access token in the tile URLs.
    Rate limited to prevent abuse.
    """
    scene = session.get(Scene, scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    if (
        not current_user.is_admin
        and scene.monitoring_aoi.monitoring.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this scene",
        )

    if not scene.images:
        raise HTTPException(status_code=404, detail="Scene has no satellite image")

    try:
        token = create_tile_token(scene_id, current_user.id)

        geometries = [image.geometry_shape for image in scene.images]
        union_geom = unary_union(geometries)
        base_url = str(request.base_url).rstrip("/")
        if request.headers.get("x-forwarded-proto") == "https":
            base_url = base_url.replace("http://", "https://", 1)
        return {
            "tilejson": "2.2.0",
            "name": f"Scene {scene_id}",
            "tiles": [
                f"{base_url}{settings.API_V1_STR}/scenes/{scene_id}/tiles/{{z}}/{{x}}/{{y}}.png?token={token}"
            ],
            "minzoom": MIN_ZOOM,
            "maxzoom": MAX_ZOOM,
            "bounds": list(union_geom.bounds),
        }
    except Exception as e:
        logger.exception("failed to get TileJSON for scene", scene_id=str(scene_id))
        raise HTTPException(
            status_code=500, detail="Failed to read satellite image metadata"
        ) from e


@router.get("/sentinel2-mosaic/{z}/{x}/{y}.png")
@limiter.limit(settings.TILE_RATE_LIMIT)
async def get_sentinel2_mosaic_tile(
    request: Request,
    z: int,
    x: int,
    y: int,
    current_user: CurrentUser,
) -> Response:
    """Serve Sentinel-2 cloudless mosaicked tiles.

    Returns the most recent cloud-free Sentinel-2 imagery as a mosaic,
    proxied through Sentinel Hub WMTS service.
    """
    if not settings.SENTINEL_HUB_INSTANCE_ID:
        raise HTTPException(status_code=503, detail="Sentinel Hub not configured")

    if z < SENTINEL_HUB_MIN_ZOOM or z > SENTINEL_HUB_MAX_ZOOM:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid zoom level: {z}. Must be between {SENTINEL_HUB_MIN_ZOOM} and {SENTINEL_HUB_MAX_ZOOM}",
        )

    max_coord = 2**z - 1
    if x < 0 or x > max_coord or y < 0 or y > max_coord:
        raise HTTPException(status_code=400, detail="Invalid tile coordinates")

    wmts_url = (
        f"https://sh.dataspace.copernicus.eu/ogc/wmts/{settings.SENTINEL_HUB_INSTANCE_ID}"
        f"?layer={settings.SENTINEL_HUB_LAYER}"
        f"&tilematrixset=PopularWebMercator256"
        f"&Service=WMTS&Request=GetTile&Version=1.0.0"
        f"&Format=image/png&TileMatrix={z}&TileCol={x}&TileRow={y}"
    )

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(wmts_url)

        if not response.is_success:
            logger.warning(
                "sentinel hub returned error",
                status=response.status_code,
                z=z,
                x=x,
                y=y,
            )
            raise HTTPException(status_code=502, detail="Failed to fetch tile")

        return Response(
            content=response.content,
            media_type="image/png",
            headers={
                "Cache-Control": "public, max-age=86400",
            },
        )
    except httpx.RequestError as e:
        logger.warning("failed to fetch sentinel2 tile", z=z, x=x, y=y, error=str(e))
        raise HTTPException(status_code=502, detail="Failed to fetch tile") from e


@router.get("/sentinel2-mosaic/available")
async def get_sentinel2_mosaic_availability(
    current_user: CurrentUser,
) -> dict[str, bool]:
    """Check if Sentinel-2 mosaic tiles are available."""
    return {"available": bool(settings.SENTINEL_HUB_INSTANCE_ID)}
