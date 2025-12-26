"""Request timing middleware for performance monitoring."""

import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

# Paths to exclude from logging
NOISY_PATHS = {
    "/api/v1/utils/health-check/",
    "/api/v1/health/",
    "/api/v1/health/db",
    "/api/v1/health/storage",
    "/api/v1/health/scheduler",
}


class TimingMiddleware(BaseHTTPMiddleware):
    """Middleware to log response times for all API requests."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Process request and log timing information."""
        start_time = time.time()

        response = await call_next(request)

        duration = time.time() - start_time
        duration_ms = round(duration * 1000, 2)

        response.headers["X-Response-Time"] = f"{duration_ms}ms"

        # Only log non-health-check endpoints
        if request.url.path not in NOISY_PATHS:
            logger.info(
                f"{request.method} {request.url.path} - {response.status_code} - {duration_ms}ms"
            )

        return response
