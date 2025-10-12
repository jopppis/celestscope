"""Main entry point for the application."""

from fastapi import FastAPI
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware

from skyglass_backend.api.main import api_router
from skyglass_backend.core.config import settings
import logging


def custom_generate_unique_id(route: APIRoute) -> str:
    """Generate a unique ID for a route."""
    return f"{route.tags[0]}-{route.name}"


skyglass_backend = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
)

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
