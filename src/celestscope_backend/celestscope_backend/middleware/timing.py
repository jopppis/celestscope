"""Request timing middleware for performance monitoring.

This middleware logs response times and records Prometheus metrics for all
API requests, enabling both operational logging and metrics collection.
"""

import re
import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.core.metrics import (
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_IN_PROGRESS,
    HTTP_REQUESTS_TOTAL,
)

logger = get_logger(__name__)

NOISY_PATHS = {
    f"{settings.API_V1_STR}/utils/health-check/",
    f"{settings.API_V1_STR}/health/",
    f"{settings.API_V1_STR}/health/db",
    f"{settings.API_V1_STR}/health/storage",
    f"{settings.API_V1_STR}/health/scheduler",
    f"{settings.API_V1_STR}/health/metrics",
}


def _normalize_path(path: str) -> str:
    """Normalize path for metrics labels.

    Replaces UUID-like segments with {id} and tile coordinates with placeholders
    to prevent high cardinality.
    """
    # Replace UUID patterns with {id}
    uuid_pattern = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
    path = re.sub(uuid_pattern, "{id}", path, flags=re.IGNORECASE)

    # Replace tile coordinates in scene and sentinel2 mosaic endpoints.
    tile_pattern = r"/(tiles|sentinel2-mosaic)/\d+/\d+/\d+\.png"
    return re.sub(
        tile_pattern,
        lambda match: f"/{match.group(1)}/{{z}}/{{x}}/{{y}}.png",
        path,
    )


class TimingMiddleware(BaseHTTPMiddleware):
    """Middleware to log response times and record Prometheus metrics."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Process request and log timing information."""
        method = request.method
        path = _normalize_path(request.url.path)

        # Track in-progress requests
        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, path=path).inc()

        start_time = time.time()

        try:
            response = await call_next(request)
        finally:
            # Always decrement in-progress counter
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method, path=path).dec()

        duration = time.time() - start_time
        duration_ms = round(duration * 1000, 2)

        # Record Prometheus metrics
        HTTP_REQUESTS_TOTAL.labels(
            method=method, path=path, status=response.status_code
        ).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(method=method, path=path).observe(duration)

        response.headers["X-Response-Time"] = f"{duration_ms}ms"

        if request.url.path not in NOISY_PATHS:
            logger.info(
                "request completed",
                http_method=request.method,
                http_path=request.url.path,
                http_status=response.status_code,
                duration_ms=duration_ms,
                client_ip=request.client.host if request.client else None,
            )

        return response
