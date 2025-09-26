"""Routing definitions for the API."""

from fastapi import APIRouter

from skyglass_backend.api.routes import items, login, private, users, utils
from skyglass_backend.core.config import settings

api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)


if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
