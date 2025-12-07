"""Scene handling module."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlmodel import col, func, select

from skyglass_backend.api.deps import CurrentUser, SessionDep
from skyglass_backend.models import MonitoringAOI, Scene
from skyglass_backend.models.interpretation import InterpretationPublic
from skyglass_backend.models.monitoring import Monitoring
from skyglass_backend.models.scene import (
    ScenePublic,
    ScenePublicWithInterpretation,
    ScenesPublic,
    ScenesPublicWithInterpretations,
)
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
    include_interpretations: Annotated[
        bool, Query(description="Include interpretations for each scene")
    ] = False,
) -> ScenesPublic | ScenesPublicWithInterpretations:
    """List all satellite imagery scenes for a monitoring with filtering and pagination.

    Retrieves scenes collected for all AOIs in this monitoring. Can filter by
    processing status and date range. Scenes are ordered by creation date (newest first).

    Args:
        session: Database session dependency.
        monitoring_id: UUID of the monitoring.
        current_user: Authenticated user.
        skip: Number of records to skip for pagination (default: 0).
        limit: Maximum number of records to return (default: 100).
        processed: Filter by processing status (True/False/None for all).
        start_date: Filter scenes created after this date.
        end_date: Filter scenes created before this date.
        include_interpretations: Include interpretations for each scene (default: False).

    Returns:
        ScenesPublic | ScenesPublicWithInterpretations: Paginated list of scenes with metadata.

    Raises:
        HTTPException: 404 if monitoring not found.
        HTTPException: 403 if user doesn't have access to this monitoring.
    """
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

    if include_interpretations:
        scene_data = []
        for scene in scenes:
            scene_public = ScenePublicWithInterpretation.model_validate(scene)
            if scene.interpretation:
                scene_public.interpretation = InterpretationPublic.model_validate(
                    scene.interpretation
                )
            scene_data.append(scene_public)
        return ScenesPublicWithInterpretations(data=scene_data, count=count)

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
    include_interpretations: Annotated[
        bool, Query(description="Include interpretations for each scene")
    ] = False,
) -> ScenesPublic | ScenesPublicWithInterpretations:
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

    if include_interpretations:
        scene_data = []
        for scene in scenes:
            scene_public = ScenePublicWithInterpretation.model_validate(scene)
            if scene.interpretation:
                scene_public.interpretation = InterpretationPublic.model_validate(
                    scene.interpretation
                )
            scene_data.append(scene_public)
        return ScenesPublicWithInterpretations(data=scene_data, count=count)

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
    """Get detailed scene information with optional signed URL for image access.

    Retrieves scene metadata and optionally generates a time-limited signed URL
    for downloading the satellite imagery file from S3 storage.

    Args:
        scene_id: UUID of the scene to retrieve.
        session: Database session dependency.
        current_user: Authenticated user.
        include_signed_url: Whether to generate signed URL for imagery download (default: True).

    Returns:
        ScenePublicWithSignedURL: Scene details with metadata and optional signed URL.

    Raises:
        HTTPException: 404 if scene not found.
        HTTPException: 403 if user doesn't own the associated monitoring.
    """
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
    include_interpretations: Annotated[
        bool, Query(description="Include interpretations for each scene")
    ] = False,
) -> ScenesPublic | ScenesPublicWithInterpretations:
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

    if include_interpretations:
        scene_data = []
        for scene in scenes:
            scene_public = ScenePublicWithInterpretation.model_validate(scene)
            if scene.interpretation:
                scene_public.interpretation = InterpretationPublic.model_validate(
                    scene.interpretation
                )
            scene_data.append(scene_public)
        return ScenesPublicWithInterpretations(data=scene_data, count=count)

    return ScenesPublic(data=scenes, count=count)
