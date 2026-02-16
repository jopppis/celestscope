"""Main entry point for the application."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.routing import APIRoute
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.middleware.cors import CORSMiddleware

from celestscope_backend.api.main import api_router
from celestscope_backend.constants import (
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from celestscope_backend.core.config import settings
from celestscope_backend.core.limiter import limiter
from celestscope_backend.core.logging import configure_logging, get_logger
from celestscope_backend.middleware.timing import TimingMiddleware
from celestscope_backend.middleware.user_context import UserContextMiddleware
from celestscope_backend.services.stac_client import STACClient
from celestscope_backend.services.storage_service import StorageService

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage application lifespan events."""
    logger.info("starting application")
    app.state.stac_client = STACClient(
        api_url=PLANETARY_COMPUTER_STAC_API_URL,
        collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
    )
    app.state.storage_service = StorageService()

    yield

    logger.info("shutting down application")
    app.state.stac_client = None
    app.state.storage_service = None


def custom_generate_unique_id(route: APIRoute) -> str:
    """Generate a unique ID for a route."""
    return f"{route.tags[0]}-{route.name}"


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
    lifespan=lifespan,
)

app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """Add rate limit handler.

    Slowapi docs recommend doing this:
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    but that raises mypy error so use this alternative way to circumvent the
    mypy issue.
    """
    return _rate_limit_exceeded_handler(request, exc)


# Set all CORS enabled origins
if settings.all_cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.all_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.add_middleware(
    GZipMiddleware,
    minimum_size=1000,
    compresslevel=6,
)

app.add_middleware(TimingMiddleware)
app.add_middleware(UserContextMiddleware)

app.include_router(api_router, prefix=settings.API_V1_STR)
