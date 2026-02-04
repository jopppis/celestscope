"""Geocoding API routes."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from celestscope_backend.api.deps import CurrentUser
from celestscope_backend.models.geocoding import GeocodingResult
from celestscope_backend.services.geocoding import get_geocoding_service

router = APIRouter(prefix="/geocoding", tags=["geocoding"])


@router.get("/search")
async def search_places(
    current_user: CurrentUser,
    q: Annotated[str, Query(min_length=1, max_length=200, description="Search query")],
) -> list[GeocodingResult]:
    """Search for places by name or address.

    This endpoint proxies requests to Nominatim (OpenStreetMap) with proper
    rate limiting (1 request/second globally) and caching to comply with
    their usage policy.

    Returns a list of matching places with coordinates.
    """
    service = get_geocoding_service()
    try:
        return await service.search(q)
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Geocoding service unavailable: {e}",
        ) from e
