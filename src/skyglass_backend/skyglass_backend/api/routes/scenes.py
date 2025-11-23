"""Scene handling module."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlmodel import col, func, select

from skyglass_backend.api.deps import CurrentUser, SessionDep
from skyglass_backend.models import MonitoringAOI, Scene
from skyglass_backend.models.monitoring import Monitoring
from skyglass_backend.models.scene import ScenePublic, ScenesPublic
from skyglass_backend.services.notification_service import (
    NotificationService,
    NotificationServiceError,
)

router = APIRouter(tags=["scenes"])


class ScenePublicWithSignedURL(ScenePublic):
    """Scene public response model with signed URL."""

    signed_url: str | None = None


def _get_signed_url(scene: Scene) -> str | None:
    """Generate signed URL for a scene.

    Args:
        scene: Scene to generate URL for.

    Returns:
        Signed URL or None if scene has no URL.
    """
    if not scene.url:
        return None

    notification_service = NotificationService()
    try:
        return notification_service.generate_signed_scene_url(scene)
    except NotificationServiceError:
        return None


@router.get("/monitorings/{monitoring_id}/scenes")
def read_scenes_for_monitoring(  # noqa: PLR0913
    *,
    session: SessionDep,
    monitoring_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    processed: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> ScenesPublic:
    """List scenes for monitoring."""
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")

    if not current_user.is_admin and monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this monitoring",
        )

    count_statement = (
        select(func.count())
        .select_from(Scene)
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )
    if processed is not None:
        count_statement = count_statement.where(Scene.processed == processed)
    if start_date is not None:
        count_statement = count_statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Scene.created_at <= end_date)
    count = session.exec(count_statement).one()

    statement = (
        select(Scene)
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )
    if processed is not None:
        statement = statement.where(Scene.processed == processed)
    if start_date is not None:
        statement = statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        statement = statement.where(Scene.created_at <= end_date)
    statement = (
        statement.offset(skip).limit(limit).order_by(col(Scene.created_at).desc())
    )

    scenes = session.exec(statement).all()

    return ScenesPublic(data=scenes, count=count)


@router.get("/scenes")
def read_all_scenes_for_user(  # noqa: PLR0913
    *,
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    processed: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> ScenesPublic:
    """List all scenes for user's monitorings."""
    count_statement = (
        select(func.count())
        .select_from(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    if processed is not None:
        count_statement = count_statement.where(Scene.processed == processed)
    if start_date is not None:
        count_statement = count_statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Scene.created_at <= end_date)
    count = session.exec(count_statement).one()

    statement = (
        select(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    if processed is not None:
        statement = statement.where(Scene.processed == processed)
    if start_date is not None:
        statement = statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        statement = statement.where(Scene.created_at <= end_date)
    statement = (
        statement.offset(skip).limit(limit).order_by(col(Scene.created_at).desc())
    )

    scenes = session.exec(statement).all()

    return ScenesPublic(data=scenes, count=count)


@router.get("/scenes/{scene_id}")
def read_scene(
    scene_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
    include_signed_url: Annotated[
        bool, Query(description="Include signed URL for scene")
    ] = True,
) -> ScenePublicWithSignedURL:
    """Get scene with signed URL."""
    scene = session.get(Scene, scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    if (
        not current_user.is_admin
        and scene.monitoring_aoi.monitoring.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this scene",
        )

    scene_data = ScenePublicWithSignedURL.model_validate(scene)

    if include_signed_url:
        scene_data.signed_url = _get_signed_url(scene)

    return scene_data


@router.get("/aois/{aoi_id}/scenes")
def read_scenes_for_aoi(  # noqa: PLR0913
    *,
    session: SessionDep,
    aoi_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    processed: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> ScenesPublic:
    """List scenes for specific AOI."""
    aoi = session.get(MonitoringAOI, aoi_id)
    if not aoi:
        raise HTTPException(status_code=404, detail="AOI not found")

    if not current_user.is_admin and aoi.monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this AOI",
        )

    count_statement = (
        select(func.count()).select_from(Scene).where(Scene.monitoring_aoi_id == aoi_id)
    )
    if processed is not None:
        count_statement = count_statement.where(Scene.processed == processed)
    if start_date is not None:
        count_statement = count_statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Scene.created_at <= end_date)
    count = session.exec(count_statement).one()

    statement = select(Scene).where(Scene.monitoring_aoi_id == aoi_id)
    if processed is not None:
        statement = statement.where(Scene.processed == processed)
    if start_date is not None:
        statement = statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        statement = statement.where(Scene.created_at <= end_date)
    statement = (
        statement.offset(skip).limit(limit).order_by(col(Scene.created_at).desc())
    )

    scenes = session.exec(statement).all()

    return ScenesPublic(data=scenes, count=count)
