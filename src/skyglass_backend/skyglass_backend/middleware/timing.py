"""Request timing middleware for performance monitoring."""

import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from skyglass_backend.core.config import settings

logger = logging.getLogger(__name__)

# Paths to exclude from logging
NOISY_PATHS = {
    f"{settings.API_V1_STR}/utils/health-check/",
    f"{settings.API_V1_STR}/health/",
    f"{settings.API_V1_STR}/health/db",
    f"{settings.API_V1_STR}/health/storage",
    f"{settings.API_V1_STR}/health/scheduler",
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
