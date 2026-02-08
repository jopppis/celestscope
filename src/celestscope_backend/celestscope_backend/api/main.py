"""Routing definitions for the API."""

from fastapi import APIRouter

from celestscope_backend.api.routes import (
    admin,
    aois,
    captcha,
    geocoding,
    health,
    interpretations,
    login,
    monitoring_types,
    monitorings,
    notifications,
    private,
    scenes,
    tiles,
    users,
    utils,
)
from celestscope_backend.core.config import settings

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(monitorings.router)
api_router.include_router(monitoring_types.router)
api_router.include_router(aois.router)
api_router.include_router(scenes.router)
api_router.include_router(tiles.router)
api_router.include_router(geocoding.router)
api_router.include_router(interpretations.router)
api_router.include_router(notifications.router)
api_router.include_router(admin.router)
api_router.include_router(captcha.router)


if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
