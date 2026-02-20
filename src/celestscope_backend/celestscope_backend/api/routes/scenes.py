"""Scene handling module."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import selectinload
from sqlmodel import col, func, select

from celestscope_backend.api.deps import CurrentUser, SessionDep, StorageServiceDep
from celestscope_backend.models import (
    Image,
    Interpretation,
    MonitoringAOI,
    Scene,
    SceneImage,
)
from celestscope_backend.models.base import Message
from celestscope_backend.models.image import ImagePublic
from celestscope_backend.models.interpretation import InterpretationPublic
from celestscope_backend.models.monitoring import Monitoring
from celestscope_backend.models.monitoring_aoi import MonitoringAOIPublic
from celestscope_backend.models.scene import (
    ScenePublic,
    ScenePublicWithRelations,
    ScenesPublic,
    ScenesPublicWithRelations,
)

router = APIRouter(tags=["scenes"])


@router.get("/monitorings/{monitoring_id}/scenes")
def read_scenes_for_monitoring(  # noqa: PLR0912, PLR0915
    *,
    session: SessionDep,
    storage_service: StorageServiceDep,
    monitoring_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    processed: bool | None = None,
    skipped: bool | None = None,
    monitoring_aoi_id: uuid.UUID | None = None,
    alert_triggered: bool | None = None,
    satellite_platform: str | None = None,
    search: str | None = None,
    sort_by: Literal[
        "acquisition_time", "cloud_cover", "data_coverage", "created"
    ] = "created",
    sort_order: Literal["asc", "desc"] = "desc",
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    include_relations: Annotated[
        bool, Query(description="Include interpretations and image data for each scene")
    ] = False,
    include_signed_url: Annotated[
        bool, Query(description="Include signed URLs for scene images")
    ] = False,
) -> ScenesPublic | ScenesPublicWithRelations:
    """List all satellite imagery scenes for a monitoring with filtering and pagination.

    Retrieves scenes collected for all AOIs in this monitoring. Can filter by
    processing status and date range. Scenes are ordered by creation date (newest first).

    Args:
        session: Database session dependency.
        storage_service: Storage service dependency.
        monitoring_id: UUID of the monitoring.
        current_user: Authenticated user.
        skip: Number of records to skip for pagination (default: 0).
        limit: Maximum number of records to return (default: 100).
        processed: Filter by processing status (True/False/None for all).
        skipped: Filter by skipped status (True/False/None for all).
        monitoring_aoi_id: Filter scenes to a specific monitoring AOI.
        alert_triggered: Filter scenes by interpretation alert status.
        satellite_platform: Filter scenes by image satellite platform.
        search: Case-insensitive search term for AOI/scene/datatake identifiers.
        sort_by: Field to sort by (`created`, `acquisition_time`, `cloud_cover`, `data_coverage`).
        sort_order: Sort direction (`asc` or `desc`).
        start_date: Filter scenes created after this date.
        end_date: Filter scenes created before this date.
        include_relations: Include interpretations and image data for each scene (default: False).
        include_signed_url: Include signed URLs for scene images (default: False).

    Returns:
        ScenesPublic | ScenesPublicWithRelations: Paginated list of scenes with metadata.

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
    statement = (
        select(Scene)
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )

    if processed is not None:
        count_statement = count_statement.where(Scene.processed == processed)
        statement = statement.where(Scene.processed == processed)
    if skipped is not None:
        count_statement = count_statement.where(Scene.skipped == skipped)
        statement = statement.where(Scene.skipped == skipped)
    if monitoring_aoi_id is not None:
        count_statement = count_statement.where(
            Scene.monitoring_aoi_id == monitoring_aoi_id
        )
        statement = statement.where(Scene.monitoring_aoi_id == monitoring_aoi_id)
    if alert_triggered is not None:
        count_statement = count_statement.outerjoin(Interpretation).where(
            func.coalesce(Interpretation.alert_triggered, False) == alert_triggered
        )
        statement = statement.outerjoin(Interpretation).where(
            func.coalesce(Interpretation.alert_triggered, False) == alert_triggered
        )
    if search:
        search_term = f"%{search.strip()}%"
        search_filter = or_(
            cast(MonitoringAOI.id, String).ilike(search_term),
            col(MonitoringAOI.name).ilike(search_term),
            col(Scene.datatake_id).ilike(search_term),
            cast(Scene.id, String).ilike(search_term),
        )
        count_statement = count_statement.where(search_filter)
        statement = statement.where(search_filter)
    if satellite_platform:
        satellite_exists = (
            select(1)
            .select_from(SceneImage)
            .join(Image)
            .where(
                SceneImage.scene_id == Scene.id,
                col(Image.satellite_platform) == satellite_platform,
            )
            .exists()
        )
        count_statement = count_statement.where(satellite_exists)
        statement = statement.where(satellite_exists)
    if start_date is not None:
        count_statement = count_statement.where(Scene.created_at >= start_date)
        statement = statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Scene.created_at <= end_date)
        statement = statement.where(Scene.created_at <= end_date)
    count = session.exec(count_statement).one()

    if include_relations:
        statement = statement.options(
            selectinload(Scene.interpretation),  # type: ignore[arg-type]
            selectinload(Scene.images),  # type: ignore[arg-type]
            selectinload(Scene.monitoring_aoi),  # type: ignore[arg-type]
        )

    statement = statement.offset(skip).limit(limit)
    if sort_by == "acquisition_time":
        acquisition_datetime_subquery = (
            select(func.min(Image.acquisition_datetime))
            .select_from(SceneImage)
            .join(Image)
            .where(SceneImage.scene_id == Scene.id)
            .correlate(Scene)
            .scalar_subquery()
        )
        acquisition_order_column = func.coalesce(
            acquisition_datetime_subquery, Scene.created_at
        )
        statement = statement.order_by(
            acquisition_order_column.asc()
            if sort_order == "asc"
            else acquisition_order_column.desc()
        )
    elif sort_by == "cloud_cover":
        cloud_cover_order_column = func.coalesce(Scene.cloud_cover, 0)
        statement = statement.order_by(
            cloud_cover_order_column.asc()
            if sort_order == "asc"
            else cloud_cover_order_column.desc()
        )
    elif sort_by == "data_coverage":
        data_coverage_order_column = func.coalesce(Scene.data_coverage, 0)
        statement = statement.order_by(
            data_coverage_order_column.asc()
            if sort_order == "asc"
            else data_coverage_order_column.desc()
        )
    else:
        created_order_column = func.coalesce(Scene.created_at, datetime.min)
        statement = statement.order_by(
            created_order_column.asc()
            if sort_order == "asc"
            else created_order_column.desc()
        )

    scenes = session.exec(statement).all()

    if include_relations:
        scene_data_with_relations: list[ScenePublicWithRelations] = []
        for scene in scenes:
            scene_public = ScenePublicWithRelations.model_validate(scene)
            if scene.interpretation:
                scene_public.interpretation = InterpretationPublic.model_validate(
                    scene.interpretation
                )
            if scene.images:
                scene_public.images = [
                    ImagePublic.model_validate(img) for img in scene.images
                ]
            if scene.monitoring_aoi:
                scene_public.monitoring_aoi = MonitoringAOIPublic.model_validate(
                    scene.monitoring_aoi
                )
            if include_signed_url:
                scene_public.signed_url = storage_service.try_generate_signed_scene_url(
                    scene
                )
                scene_public.signed_thumbnail_url = (
                    storage_service.try_generate_signed_scene_thumbnail_url(scene)
                )
            scene_data_with_relations.append(scene_public)
        return ScenesPublicWithRelations(data=scene_data_with_relations, count=count)

    if include_signed_url:
        scene_data_with_url: list[ScenePublic] = []
        for scene in scenes:
            scene_with_url = ScenePublic.model_validate(scene)
            scene_with_url.signed_url = storage_service.try_generate_signed_scene_url(
                scene
            )
            scene_with_url.signed_thumbnail_url = (
                storage_service.try_generate_signed_scene_thumbnail_url(scene)
            )
            scene_data_with_url.append(scene_with_url)
        return ScenesPublic(data=scene_data_with_url, count=count)

    return ScenesPublic(data=scenes, count=count)


@router.get("/scenes")
def read_all_scenes_for_user(  # noqa: PLR0912, PLR0915
    *,
    session: SessionDep,
    storage_service: StorageServiceDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    processed: bool | None = None,
    skipped: bool | None = None,
    monitoring_id: uuid.UUID | None = None,
    monitoring_aoi_id: uuid.UUID | None = None,
    alert_triggered: bool | None = None,
    is_image_notification: bool | None = None,
    satellite_platform: str | None = None,
    search: str | None = None,
    sort_by: Literal[
        "acquisition_time",
        "cloud_cover",
        "data_coverage",
        "monitoring_name",
        "aoi_name",
        "created",
    ] = "created",
    sort_order: Literal["asc", "desc"] = "desc",
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    include_relations: Annotated[
        bool, Query(description="Include interpretations and image data for each scene")
    ] = False,
    include_signed_url: Annotated[
        bool, Query(description="Include signed URLs for scene images")
    ] = False,
) -> ScenesPublic | ScenesPublicWithRelations:
    """List all scenes for user's monitorings."""
    count_statement = (
        select(func.count())
        .select_from(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    statement = (
        select(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    interpretation_joined = False

    if processed is not None:
        count_statement = count_statement.where(Scene.processed == processed)
        statement = statement.where(Scene.processed == processed)
    if skipped is not None:
        count_statement = count_statement.where(Scene.skipped == skipped)
        statement = statement.where(Scene.skipped == skipped)
    if monitoring_id is not None:
        count_statement = count_statement.where(
            MonitoringAOI.monitoring_id == monitoring_id
        )
        statement = statement.where(MonitoringAOI.monitoring_id == monitoring_id)
    if monitoring_aoi_id is not None:
        count_statement = count_statement.where(
            Scene.monitoring_aoi_id == monitoring_aoi_id
        )
        statement = statement.where(Scene.monitoring_aoi_id == monitoring_aoi_id)
    if alert_triggered is not None:
        if not interpretation_joined:
            count_statement = count_statement.outerjoin(Interpretation)
            statement = statement.outerjoin(Interpretation)
            interpretation_joined = True
        count_statement = count_statement.where(
            func.coalesce(Interpretation.alert_triggered, False) == alert_triggered
        )
        statement = statement.where(
            func.coalesce(Interpretation.alert_triggered, False) == alert_triggered
        )
    if is_image_notification is not None:
        if not interpretation_joined:
            count_statement = count_statement.outerjoin(Interpretation)
            statement = statement.outerjoin(Interpretation)
            interpretation_joined = True
        count_statement = count_statement.where(
            func.coalesce(Interpretation.is_image_notification, False)
            == is_image_notification
        )
        statement = statement.where(
            func.coalesce(Interpretation.is_image_notification, False)
            == is_image_notification
        )
    if search:
        search_term = f"%{search.strip()}%"
        search_filter = or_(
            cast(Scene.id, String).ilike(search_term),
            cast(MonitoringAOI.id, String).ilike(search_term),
            col(MonitoringAOI.name).ilike(search_term),
            col(Monitoring.name).ilike(search_term),
            col(Scene.datatake_id).ilike(search_term),
        )
        count_statement = count_statement.where(search_filter)
        statement = statement.where(search_filter)
    if satellite_platform:
        satellite_exists = (
            select(1)
            .select_from(SceneImage)
            .join(Image)
            .where(
                SceneImage.scene_id == Scene.id,
                col(Image.satellite_platform) == satellite_platform,
            )
            .exists()
        )
        count_statement = count_statement.where(satellite_exists)
        statement = statement.where(satellite_exists)
    if start_date is not None:
        count_statement = count_statement.where(Scene.created_at >= start_date)
        statement = statement.where(Scene.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Scene.created_at <= end_date)
        statement = statement.where(Scene.created_at <= end_date)
    count = session.exec(count_statement).one()

    if include_relations:
        statement = statement.options(
            selectinload(Scene.interpretation),  # type: ignore[arg-type]
            selectinload(Scene.images),  # type: ignore[arg-type]
            selectinload(Scene.monitoring_aoi),  # type: ignore[arg-type]
        )

    statement = statement.offset(skip).limit(limit)
    if sort_by == "acquisition_time":
        acquisition_datetime_subquery = (
            select(func.min(Image.acquisition_datetime))
            .select_from(SceneImage)
            .join(Image)
            .where(SceneImage.scene_id == Scene.id)
            .correlate(Scene)
            .scalar_subquery()
        )
        acquisition_order_column = func.coalesce(
            acquisition_datetime_subquery, Scene.created_at
        )
        statement = statement.order_by(
            acquisition_order_column.asc()
            if sort_order == "asc"
            else acquisition_order_column.desc()
        )
    elif sort_by == "cloud_cover":
        cloud_cover_order_column = func.coalesce(Scene.cloud_cover, 0)
        statement = statement.order_by(
            cloud_cover_order_column.asc()
            if sort_order == "asc"
            else cloud_cover_order_column.desc()
        )
    elif sort_by == "data_coverage":
        data_coverage_order_column = func.coalesce(Scene.data_coverage, 0)
        statement = statement.order_by(
            data_coverage_order_column.asc()
            if sort_order == "asc"
            else data_coverage_order_column.desc()
        )
    elif sort_by == "monitoring_name":
        monitoring_name_order_column = func.coalesce(Monitoring.name, "")
        statement = statement.order_by(
            monitoring_name_order_column.asc()
            if sort_order == "asc"
            else monitoring_name_order_column.desc()
        )
    elif sort_by == "aoi_name":
        aoi_name_order_column = func.coalesce(MonitoringAOI.name, "")
        statement = statement.order_by(
            aoi_name_order_column.asc()
            if sort_order == "asc"
            else aoi_name_order_column.desc()
        )
    else:
        created_order_column = func.coalesce(Scene.created_at, datetime.min)
        statement = statement.order_by(
            created_order_column.asc()
            if sort_order == "asc"
            else created_order_column.desc()
        )

    scenes = session.exec(statement).all()

    if include_relations:
        scene_data_with_relations: list[ScenePublicWithRelations] = []
        for scene in scenes:
            scene_public = ScenePublicWithRelations.model_validate(scene)
            if scene.interpretation:
                scene_public.interpretation = InterpretationPublic.model_validate(
                    scene.interpretation
                )
            if scene.images:
                scene_public.images = [
                    ImagePublic.model_validate(img) for img in scene.images
                ]
            if scene.monitoring_aoi:
                scene_public.monitoring_aoi = MonitoringAOIPublic.model_validate(
                    scene.monitoring_aoi
                )
            if include_signed_url:
                scene_public.signed_url = storage_service.try_generate_signed_scene_url(
                    scene
                )
                scene_public.signed_thumbnail_url = (
                    storage_service.try_generate_signed_scene_thumbnail_url(scene)
                )
            scene_data_with_relations.append(scene_public)
        return ScenesPublicWithRelations(data=scene_data_with_relations, count=count)

    if include_signed_url:
        scene_data_with_url: list[ScenePublic] = []
        for scene in scenes:
            scene_with_url = ScenePublic.model_validate(scene)
            scene_with_url.signed_url = storage_service.try_generate_signed_scene_url(
                scene
            )
            scene_with_url.signed_thumbnail_url = (
                storage_service.try_generate_signed_scene_thumbnail_url(scene)
            )
            scene_data_with_url.append(scene_with_url)
        return ScenesPublic(data=scene_data_with_url, count=count)

    return ScenesPublic(data=scenes, count=count)


@router.get("/scenes/{scene_id}")
def read_scene(
    scene_id: uuid.UUID,
    session: SessionDep,
    storage_service: StorageServiceDep,
    current_user: CurrentUser,
    include_signed_url: Annotated[
        bool, Query(description="Include signed URL for scene")
    ] = True,
    include_relations: Annotated[
        bool,
        Query(description="Include interpretations, image, and monitoring AOI data"),
    ] = False,
) -> ScenePublic | ScenePublicWithRelations:
    """Get detailed scene information with optional signed URL for image access.

    Retrieves scene metadata and optionally generates a time-limited signed URL
    for downloading the satellite imagery file from S3 storage.

    Args:
        scene_id: UUID of the scene to retrieve.
        session: Database session dependency.
        storage_service: Storage service dependency.
        current_user: Authenticated user.
        include_signed_url: Whether to generate signed URL for imagery download (default: True).
        include_relations: Include interpretations, image, and monitoring AOI data (default: False).

    Returns:
        ScenePublic | ScenePublicWithRelations: Scene details with metadata and optional signed URL.

    Raises:
        HTTPException: 404 if scene not found.
        HTTPException: 403 if user doesn't own the associated monitoring.
    """
    statement = select(Scene).where(Scene.id == scene_id)
    # Always load relations needed for permission checks
    statement = statement.options(
        selectinload(Scene.monitoring_aoi).selectinload(MonitoringAOI.monitoring),  # type: ignore[arg-type]
    )
    if include_relations:
        statement = statement.options(
            selectinload(Scene.interpretation),  # type: ignore[arg-type]
            selectinload(Scene.images),  # type: ignore[arg-type]
        )

    scene = session.exec(statement).first()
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

    if include_relations:
        scene_public = ScenePublicWithRelations.model_validate(scene)
        if scene.interpretation:
            scene_public.interpretation = InterpretationPublic.model_validate(
                scene.interpretation
            )
        if scene.images:
            scene_public.images = [
                ImagePublic.model_validate(img) for img in scene.images
            ]
        if scene.monitoring_aoi:
            scene_public.monitoring_aoi = MonitoringAOIPublic.model_validate(
                scene.monitoring_aoi
            )
        if include_signed_url:
            scene_public.signed_url = storage_service.try_generate_signed_scene_url(
                scene
            )
            scene_public.signed_thumbnail_url = (
                storage_service.try_generate_signed_scene_thumbnail_url(scene)
            )
        return scene_public

    scene_data = ScenePublic.model_validate(scene)

    if include_signed_url:
        scene_data.signed_url = storage_service.try_generate_signed_scene_url(scene)
        scene_data.signed_thumbnail_url = (
            storage_service.try_generate_signed_scene_thumbnail_url(scene)
        )

    return scene_data


@router.delete("/scenes/{scene_id}")
def delete_scene(
    session: SessionDep,
    current_user: CurrentUser,
    scene_id: uuid.UUID,
) -> Message:
    """Delete a scene and its associated interpretation.

    Args:
        session: Database session dependency.
        current_user: Authenticated user.
        scene_id: UUID of the scene to delete.

    Returns:
        Message confirming deletion.

    Raises:
        HTTPException: 404 if scene not found.
        HTTPException: 403 if user doesn't own the associated monitoring.
    """
    scene = session.exec(
        select(Scene)
        .where(Scene.id == scene_id)
        .options(
            selectinload(Scene.monitoring_aoi).selectinload(MonitoringAOI.monitoring),  # type: ignore[arg-type]
        )
    ).first()
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    if (
        not current_user.is_admin
        and scene.monitoring_aoi.monitoring.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Not allowed to delete this scene",
        )

    session.delete(scene)
    session.commit()

    return Message(message="Scene deleted successfully")


@router.get("/aois/{aoi_id}/scenes")
def read_scenes_for_aoi(  # noqa: PLR0912
    *,
    session: SessionDep,
    storage_service: StorageServiceDep,
    aoi_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    processed: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    include_relations: Annotated[
        bool, Query(description="Include interpretations and image data for each scene")
    ] = False,
    include_signed_url: Annotated[
        bool, Query(description="Include signed URLs for scene images")
    ] = False,
) -> ScenesPublic | ScenesPublicWithRelations:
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

    if include_relations:
        statement = statement.options(
            selectinload(Scene.interpretation),  # type: ignore[arg-type]
            selectinload(Scene.images),  # type: ignore[arg-type]
            selectinload(Scene.monitoring_aoi),  # type: ignore[arg-type]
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

    if include_relations:
        scene_data_with_relations: list[ScenePublicWithRelations] = []
        for scene in scenes:
            scene_public = ScenePublicWithRelations.model_validate(scene)
            if scene.interpretation:
                scene_public.interpretation = InterpretationPublic.model_validate(
                    scene.interpretation
                )
            if scene.images:
                scene_public.images = [
                    ImagePublic.model_validate(img) for img in scene.images
                ]
            if scene.monitoring_aoi:
                scene_public.monitoring_aoi = MonitoringAOIPublic.model_validate(
                    scene.monitoring_aoi
                )
            if include_signed_url:
                scene_public.signed_url = storage_service.try_generate_signed_scene_url(
                    scene
                )
                scene_public.signed_thumbnail_url = (
                    storage_service.try_generate_signed_scene_thumbnail_url(scene)
                )
            scene_data_with_relations.append(scene_public)
        return ScenesPublicWithRelations(data=scene_data_with_relations, count=count)

    if include_signed_url:
        scene_data_with_url: list[ScenePublic] = []
        for scene in scenes:
            scene_with_url = ScenePublic.model_validate(scene)
            scene_with_url.signed_url = storage_service.try_generate_signed_scene_url(
                scene
            )
            scene_with_url.signed_thumbnail_url = (
                storage_service.try_generate_signed_scene_thumbnail_url(scene)
            )
            scene_data_with_url.append(scene_with_url)
        return ScenesPublic(data=scene_data_with_url, count=count)

    return ScenesPublic(data=scenes, count=count)
