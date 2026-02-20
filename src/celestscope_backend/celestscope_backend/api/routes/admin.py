"""Admin endpoints for system management and monitoring."""

import uuid
from datetime import datetime
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import String, cast, or_
from sqlmodel import col, func, select

from celestscope_backend.api.deps import (
    SessionDep,
    get_current_active_superuser,
)
from celestscope_backend.core.config import settings
from celestscope_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    Notification,
    Scene,
    User,
)
from celestscope_backend.models.admin import (
    SchedulerJob,
    SchedulerJobsPublic,
    SystemSettings,
    SystemSettingsPublic,
    SystemSettingsUpdate,
    SystemStats,
)
from celestscope_backend.models.base import Message
from celestscope_backend.models.interpretation import InterpretationsPublic
from celestscope_backend.models.llm_usage import SystemLLMUsage
from celestscope_backend.models.monitoring import MonitoringsPublic
from celestscope_backend.models.notification import NotificationsPublic
from celestscope_backend.models.scene import ScenesPublic
from celestscope_backend.services.llm_usage_service import get_monthly_system_usage

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_active_superuser)],
)


@router.get("/monitorings")
def list_all_monitorings(
    *,
    session: SessionDep,
    skip: int = 0,
    limit: int = 100,
    user_id: uuid.UUID | None = None,
    active: bool | None = None,
    search: str | None = None,
    sort_by: Literal["created", "name", "user_id"] = "created",
    sort_order: Literal["asc", "desc"] = "desc",
) -> MonitoringsPublic:
    """List all monitorings across all users (admin only)."""
    count_statement = select(func.count()).select_from(Monitoring)
    statement = select(Monitoring)

    if user_id is not None:
        count_statement = count_statement.where(Monitoring.user_id == user_id)
        statement = statement.where(Monitoring.user_id == user_id)

    if active is not None:
        count_statement = count_statement.where(Monitoring.active == active)
        statement = statement.where(Monitoring.active == active)

    if search:
        search_term = f"%{search.strip()}%"
        search_filter = or_(
            col(Monitoring.name).ilike(search_term),
            cast(Monitoring.user_id, String).ilike(search_term),
        )
        count_statement = count_statement.where(search_filter)
        statement = statement.where(search_filter)

    count = session.exec(count_statement).one()

    statement = statement.offset(skip).limit(limit)
    if sort_by == "name":
        statement = statement.order_by(
            col(Monitoring.name).asc()
            if sort_order == "asc"
            else col(Monitoring.name).desc()
        )
    elif sort_by == "user_id":
        user_id_order_column = cast(Monitoring.user_id, String)
        statement = statement.order_by(
            user_id_order_column.asc()
            if sort_order == "asc"
            else user_id_order_column.desc()
        )
    else:
        created_order_column = func.coalesce(Monitoring.created_at, datetime.min)
        statement = statement.order_by(
            created_order_column.asc()
            if sort_order == "asc"
            else created_order_column.desc()
        )
    monitorings = session.exec(statement).all()

    return MonitoringsPublic(data=monitorings, count=count)


@router.get("/scenes")
def list_all_scenes(
    *,
    session: SessionDep,
    skip: int = 0,
    limit: int = 100,
    processed: bool | None = None,
    skipped: bool | None = None,
    search: str | None = None,
    sort_order: Literal["asc", "desc"] = "desc",
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> ScenesPublic:
    """List all scenes with processing status (admin only)."""
    count_statement = select(func.count()).select_from(Scene)
    statement = select(Scene)

    if processed is not None:
        count_statement = count_statement.where(Scene.processed == processed)
        statement = statement.where(Scene.processed == processed)

    if skipped is not None:
        count_statement = count_statement.where(Scene.skipped == skipped)
        statement = statement.where(Scene.skipped == skipped)

    if search:
        search_term = f"%{search.strip()}%"
        search_filter = or_(
            cast(Scene.id, String).ilike(search_term),
            cast(Scene.monitoring_aoi_id, String).ilike(search_term),
            col(Scene.datatake_id).ilike(search_term),
        )
        count_statement = count_statement.where(search_filter)
        statement = statement.where(search_filter)

    if start_date is not None:
        count_statement = count_statement.where(Scene.created_at >= start_date)
        statement = statement.where(Scene.created_at >= start_date)

    if end_date is not None:
        count_statement = count_statement.where(Scene.created_at <= end_date)
        statement = statement.where(Scene.created_at <= end_date)

    count = session.exec(count_statement).one()
    order_by = (
        col(Scene.created_at).asc()
        if sort_order == "asc"
        else col(Scene.created_at).desc()
    )
    statement = statement.offset(skip).limit(limit).order_by(order_by)
    scenes = session.exec(statement).all()

    return ScenesPublic(data=scenes, count=count)


@router.get("/interpretations")
def list_all_interpretations(
    *,
    session: SessionDep,
    skip: int = 0,
    limit: int = 100,
    alert_triggered: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> InterpretationsPublic:
    """List all interpretations (admin only)."""
    count_statement = select(func.count()).select_from(Interpretation)
    statement = select(Interpretation)

    if alert_triggered is not None:
        count_statement = count_statement.where(
            Interpretation.alert_triggered == alert_triggered
        )
        statement = statement.where(Interpretation.alert_triggered == alert_triggered)

    if start_date is not None:
        count_statement = count_statement.where(Interpretation.created_at >= start_date)
        statement = statement.where(Interpretation.created_at >= start_date)

    if end_date is not None:
        count_statement = count_statement.where(Interpretation.created_at <= end_date)
        statement = statement.where(Interpretation.created_at <= end_date)

    count = session.exec(count_statement).one()
    statement = (
        statement.offset(skip).limit(limit).order_by(Interpretation.created_at.desc())  # type: ignore[attr-defined]
    )
    interpretations = session.exec(statement).all()

    return InterpretationsPublic(data=interpretations, count=count)


@router.get("/notifications")
def list_all_notifications(
    *,
    session: SessionDep,
    skip: int = 0,
    limit: int = 100,
    delivery_status: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> NotificationsPublic:
    """List all notifications with delivery stats (admin only)."""
    count_statement = select(func.count()).select_from(Notification)
    statement = select(Notification)

    if delivery_status is not None:
        count_statement = count_statement.where(
            Notification.email_delivery_status == delivery_status
        )
        statement = statement.where(
            Notification.email_delivery_status == delivery_status
        )

    if start_date is not None:
        count_statement = count_statement.where(Notification.created_at >= start_date)
        statement = statement.where(Notification.created_at >= start_date)

    if end_date is not None:
        count_statement = count_statement.where(Notification.created_at <= end_date)
        statement = statement.where(Notification.created_at <= end_date)

    count = session.exec(count_statement).one()
    statement = (
        statement.offset(skip).limit(limit).order_by(Notification.created_at.desc())  # type: ignore[attr-defined]
    )
    notifications = session.exec(statement).all()

    return NotificationsPublic(data=notifications, count=count)


@router.get("/stats")
def get_system_stats(
    session: SessionDep,
) -> SystemStats:
    """Get system-wide statistics for monitoring platform health (admin only).

    Returns comprehensive statistics across all users including total counts of
    users, monitorings, scenes, interpretations, alerts, notifications, and images.
    Useful for system monitoring and capacity planning.

    Returns:
        SystemStats: Platform-wide statistics with counts for all major entities.
    """
    total_users = session.exec(select(func.count()).select_from(User)).one()
    total_monitorings = session.exec(select(func.count()).select_from(Monitoring)).one()
    active_monitorings = session.exec(
        select(func.count()).select_from(Monitoring).where(Monitoring.active == True)
    ).one()
    total_scenes = session.exec(select(func.count()).select_from(Scene)).one()
    processed_scenes = session.exec(
        select(func.count()).select_from(Scene).where(Scene.processed == True)
    ).one()
    total_interpretations = session.exec(
        select(func.count()).select_from(Interpretation)
    ).one()
    total_alerts = session.exec(
        select(func.count())
        .select_from(Interpretation)
        .where(Interpretation.alert_triggered == True)
    ).one()
    total_notifications = session.exec(
        select(func.count()).select_from(Notification)
    ).one()
    total_images = session.exec(select(func.count()).select_from(Image)).one()

    return SystemStats(
        total_users=total_users,
        total_monitorings=total_monitorings,
        active_monitorings=active_monitorings,
        total_scenes=total_scenes,
        processed_scenes=processed_scenes,
        unprocessed_scenes=total_scenes - processed_scenes,
        total_interpretations=total_interpretations,
        total_alerts=total_alerts,
        total_notifications=total_notifications,
        total_images=total_images,
    )


@router.get("/scheduler/jobs")
async def list_scheduler_jobs() -> SchedulerJobsPublic:
    """List all scheduled jobs (admin only)."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.SCHEDULER_URL}/jobs",
                timeout=5.0,
            )
            response.raise_for_status()
            data = response.json()
            return SchedulerJobsPublic(
                data=[SchedulerJob(**job) for job in data["data"]],
                count=data["count"],
            )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Scheduler service not available: {e}"
        ) from e


@router.post("/scheduler/jobs/{job_id}/run")
async def run_scheduler_job(
    job_id: str,
) -> Message:
    """Manually run a specific scheduled job (admin only)."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.SCHEDULER_URL}/jobs/{job_id}/run",
                timeout=10.0,
            )
            if response.status_code == status.HTTP_404_NOT_FOUND:
                raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
            response.raise_for_status()
            return Message(**response.json())
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Scheduler service not available: {e}"
        ) from e


@router.patch("/scheduler/jobs/{job_id}/pause")
async def pause_scheduler_job(
    job_id: str,
) -> Message:
    """Pause a scheduled job (admin only)."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.patch(
                f"{settings.SCHEDULER_URL}/jobs/{job_id}/pause",
                timeout=5.0,
            )
            if response.status_code == status.HTTP_404_NOT_FOUND:
                raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
            response.raise_for_status()
            return Message(**response.json())
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Scheduler service not available: {e}"
        ) from e


@router.patch("/scheduler/jobs/{job_id}/resume")
async def resume_scheduler_job(
    job_id: str,
) -> Message:
    """Resume a paused scheduled job (admin only)."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.patch(
                f"{settings.SCHEDULER_URL}/jobs/{job_id}/resume",
                timeout=5.0,
            )
            if response.status_code == status.HTTP_404_NOT_FOUND:
                raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
            response.raise_for_status()
            return Message(**response.json())
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Scheduler service not available: {e}"
        ) from e


@router.post("/scenes/{scene_id}/reprocess")
async def reprocess_scene(
    scene_id: uuid.UUID,
    session: SessionDep,
) -> Message:
    """Manually trigger reprocessing of a scene (admin only).

    Forces reprocessing and re-interpretation of a specific scene. Useful for fixing
    failed processing, testing new interpretation prompts, or recovering from errors.
    Creates new interpretation and may trigger new notifications.

    Returns:
        Message: Confirmation that reprocessing was triggered.

    Raises:
        HTTPException: 404 if scene not found.
        HTTPException: 503 if scheduler service is unavailable.
    """
    scene = session.get(Scene, scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.SCHEDULER_URL}/trigger/scene/{scene_id}/reprocess",
                timeout=10.0,
            )
            response.raise_for_status()
            return Message(**response.json())
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Scheduler service not available: {e}"
        ) from e


@router.post("/monitorings/{monitoring_id}/trigger")
async def trigger_monitoring_processing(
    monitoring_id: uuid.UUID,
    session: SessionDep,
) -> Message:
    """Manually trigger processing of a monitoring (admin only).

    Triggers the scheduler worker to fetch new satellite imagery and process
    scenes for the specified monitoring. Useful for testing or manually
    refreshing data.

    Returns:
        Message: Confirmation that processing was triggered.

    Raises:
        HTTPException: 404 if monitoring not found.
        HTTPException: 503 if scheduler service is unavailable.
    """
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.SCHEDULER_URL}/trigger/monitoring/{monitoring_id}",
                timeout=10.0,
            )
            response.raise_for_status()
            return Message(**response.json())
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Scheduler service not available: {e}"
        ) from e


@router.get("/settings", response_model=SystemSettingsPublic)
def get_system_settings(session: SessionDep) -> SystemSettings:
    """Get system settings (admin only)."""
    return session.get(SystemSettings, 1)  # type: ignore[return-value]


@router.patch("/settings", response_model=SystemSettingsPublic)
def update_system_settings(
    session: SessionDep,
    settings_in: SystemSettingsUpdate,
) -> SystemSettings:
    """Update system settings (admin only)."""
    settings_obj = session.get(SystemSettings, 1)
    if not settings_obj:
        raise HTTPException(status_code=404, detail="System settings not found")

    update_data = settings_in.model_dump(exclude_unset=True)
    settings_obj.sqlmodel_update(update_data)
    session.add(settings_obj)
    session.commit()
    session.refresh(settings_obj)
    return settings_obj


@router.get("/llm-usage/summary")
def get_llm_usage_summary(
    session: SessionDep,
) -> SystemLLMUsage:
    """Get system-wide LLM usage summary (admin only).

    Returns current month's token usage, costs, and budget status.
    """
    return get_monthly_system_usage(session)
