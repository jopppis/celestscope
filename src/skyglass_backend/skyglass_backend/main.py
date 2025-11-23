"""Main entry point for the application."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.routing import APIRoute
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.middleware.cors import CORSMiddleware

from skyglass_backend.api.main import api_router
from skyglass_backend.core.config import settings
from skyglass_backend.core.limiter import limiter
from skyglass_backend.services.scheduler import SchedulerService

logger = logging.getLogger(__name__)


scheduler_service: SchedulerService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage application lifespan events."""
    global scheduler_service  # noqa: PLW0603

    logger.info("Starting application")
    scheduler_service = SchedulerService()
    scheduler_service.start()

    yield

    logger.info("Shutting down application")
    if scheduler_service:
        scheduler_service.shutdown()


def custom_generate_unique_id(route: APIRoute) -> str:
    """Generate a unique ID for a route."""
    return f"{route.tags[0]}-{route.name}"


skyglass_backend = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
    lifespan=lifespan,
)

skyglass_backend.state.limiter = limiter


@skyglass_backend.exception_handler(RateLimitExceeded)
def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """Add rate limit handler.

    Slowapi docs recommend doing this:
    skyglass_backend.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    but that raises mypy error so use this alternative way to circumvent the
    mypy issue.
    """
    return _rate_limit_exceeded_handler(request, exc)


# Set all CORS enabled origins
if settings.all_cors_origins:
    skyglass_backend.add_middleware(
        CORSMiddleware,
        allow_origins=settings.all_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

skyglass_backend.include_router(api_router, prefix=settings.API_V1_STR)
