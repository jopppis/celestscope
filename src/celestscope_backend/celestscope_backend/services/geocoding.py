"""Geocoding service with Nominatim backend.

This service proxies geocoding requests to Nominatim (OpenStreetMap) while
enforcing the usage policy requirements:
- Maximum 1 request per second (global, not per-user)
- Proper User-Agent identification
- Result caching to minimize API calls

See: https://operations.osmfoundation.org/policies/nominatim/
"""

import asyncio
import time

import httpx

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.models.geocoding import GeocodingResult

logger = get_logger(__name__)

NOMINATIM_BASE_URL = "https://nominatim.openstreetmap.org"
CACHE_TTL_SECONDS = 60 * 60  # 1 hour cache
MAX_RESULTS = 5
MAX_CACHE_ENTRIES = 1000


class GeocodingService:
    """Geocoding service with global rate limiting and caching."""

    def __init__(self) -> None:
        """Initialize the geocoding service."""
        self._cache: dict[str, tuple[float, list[GeocodingResult]]] = {}
        self._last_request_time: float = 0
        self._lock: asyncio.Lock = asyncio.Lock()
        self._user_agent: str = f"CelestScope/1.0 ({settings.FRONTEND_HOST})"

    def _get_cached(self, query: str) -> list[GeocodingResult] | None:
        """Get cached results if available and not expired."""
        cache_key = query.lower().strip()
        if cache_key in self._cache:
            timestamp, results = self._cache[cache_key]
            if time.time() - timestamp < CACHE_TTL_SECONDS:
                return results
            del self._cache[cache_key]
        return None

    def _set_cached(self, query: str, results: list[GeocodingResult]) -> None:
        """Cache results."""
        cache_key = query.lower().strip()
        self._cache[cache_key] = (time.time(), results)

        # Prune old cache entries periodically
        if len(self._cache) > MAX_CACHE_ENTRIES:
            current_time = time.time()
            self._cache = {
                k: v
                for k, v in self._cache.items()
                if current_time - v[0] < CACHE_TTL_SECONDS
            }

    async def _wait_for_rate_limit(self) -> None:
        """Enforce global 1 request/second rate limit."""
        async with self._lock:
            current_time = time.time()
            time_since_last = current_time - self._last_request_time
            if time_since_last < 1.0:
                wait_time = 1.0 - time_since_last
                logger.debug(
                    "rate limiting geocoding request",
                    wait_time=round(wait_time, 2),
                )
                await asyncio.sleep(wait_time)
            self._last_request_time = time.time()

    async def search(self, query: str) -> list[GeocodingResult]:
        """Search for places by name or address.

        Args:
            query: Search query (place name, address, etc.)

        Returns:
            List of matching places with lat, lon, display_name, type
        """
        query = query.strip()
        if not query:
            return []

        # Check cache first
        cached = self._get_cached(query)
        if cached is not None:
            logger.debug("geocoding cache hit", query=query)
            return cached

        # Wait for rate limit
        await self._wait_for_rate_limit()

        # Make request to Nominatim
        params = {
            "q": query,
            "format": "json",
            "limit": str(MAX_RESULTS),
            "addressdetails": "1",
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{NOMINATIM_BASE_URL}/search",
                    params=params,
                    headers={
                        "User-Agent": self._user_agent,
                        "Accept-Language": "en",
                    },
                )
                response.raise_for_status()
                results = response.json()

                # Transform results to our format
                formatted_results = [
                    GeocodingResult(
                        place_id=r.get("place_id"),
                        lat=r.get("lat", ""),
                        lon=r.get("lon", ""),
                        display_name=r.get("display_name", ""),
                        type=r.get("type"),
                        importance=r.get("importance"),
                    )
                    for r in results
                    if r.get("lat") and r.get("lon") and r.get("display_name")
                ]

                # Cache results
                self._set_cached(query, formatted_results)
                logger.info(
                    "geocoding search completed",
                    query=query,
                    result_count=len(formatted_results),
                )

                return formatted_results

        except httpx.HTTPStatusError:
            logger.exception("nominatim request failed", query=query)
            raise
        except httpx.RequestError:
            logger.exception("nominatim request failed", query=query)
            raise


class _GeocodingServiceHolder:
    """Holder for the singleton geocoding service instance."""

    instance: GeocodingService | None = None


def get_geocoding_service() -> GeocodingService:
    """Get the global geocoding service instance."""
    if _GeocodingServiceHolder.instance is None:
        _GeocodingServiceHolder.instance = GeocodingService()
    return _GeocodingServiceHolder.instance
