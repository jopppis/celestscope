"""Interpretation handling module."""

import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import selectinload
from sqlmodel import col, func, select

from celestscope_backend.api.deps import CurrentUser, SessionDep
from celestscope_backend.models import Interpretation, MonitoringAOI, Scene
from celestscope_backend.models.interpretation import (
    InterpretationPublic,
    InterpretationsPublic,
)
from celestscope_backend.models.monitoring import Monitoring

router = APIRouter(tags=["interpretations"])


@router.get("/scenes/{scene_id}/interpretation", response_model=InterpretationPublic)
def read_interpretation_for_scene(
    scene_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
) -> Interpretation:
    """Get LLM interpretation results for a specific scene.

    Retrieves the Vision LLM analysis of the satellite imagery scene, including
    interpretation text, confidence level, and whether an alert was triggered.

    Returns:
        InterpretationPublic: LLM interpretation with alert status and confidence.

    Raises:
        HTTPException: 404 if scene not found or no interpretation exists.
        HTTPException: 403 if user doesn't have access to this scene.
    """
    scene = session.exec(
        select(Scene)
        .where(Scene.id == scene_id)
        .options(
            selectinload(Scene.monitoring_aoi).selectinload(MonitoringAOI.monitoring)  # type: ignore[arg-type]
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
            detail="Not allowed to access this scene",
        )

    interpretation = session.exec(
        select(Interpretation).where(Interpretation.scene_id == scene_id)
    ).first()

    if not interpretation:
        raise HTTPException(
            status_code=404,
            detail="No interpretation found for this scene",
        )

    return interpretation


@router.get("/monitorings/{monitoring_id}/interpretations")
def read_interpretations_for_monitoring(
    *,
    session: SessionDep,
    monitoring_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    alert_triggered: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> InterpretationsPublic:
    """List interpretations for monitoring."""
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
        .select_from(Interpretation)
        .join(Scene)
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )
    if alert_triggered is not None:
        count_statement = count_statement.where(
            Interpretation.alert_triggered == alert_triggered
        )
    if start_date is not None:
        count_statement = count_statement.where(Interpretation.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Interpretation.created_at <= end_date)
    count = session.exec(count_statement).one()

    statement = (
        select(Interpretation)
        .join(Scene)
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )
    if alert_triggered is not None:
        statement = statement.where(Interpretation.alert_triggered == alert_triggered)
    if start_date is not None:
        statement = statement.where(Interpretation.created_at >= start_date)
    if end_date is not None:
        statement = statement.where(Interpretation.created_at <= end_date)
    statement = (
        statement.offset(skip)
        .limit(limit)
        .order_by(col(Interpretation.created_at).desc())
    )

    interpretations = session.exec(statement).all()

    return InterpretationsPublic(data=interpretations, count=count)


@router.get("/interpretations")
def read_all_interpretations_for_user(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    alert_triggered: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> InterpretationsPublic:
    """List all interpretations for user."""
    count_statement = (
        select(func.count())
        .select_from(Interpretation)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    if alert_triggered is not None:
        count_statement = count_statement.where(
            Interpretation.alert_triggered == alert_triggered
        )
    if start_date is not None:
        count_statement = count_statement.where(Interpretation.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Interpretation.created_at <= end_date)
    count = session.exec(count_statement).one()

    statement = (
        select(Interpretation)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    if alert_triggered is not None:
        statement = statement.where(Interpretation.alert_triggered == alert_triggered)
    if start_date is not None:
        statement = statement.where(Interpretation.created_at >= start_date)
    if end_date is not None:
        statement = statement.where(Interpretation.created_at <= end_date)
    statement = (
        statement.offset(skip)
        .limit(limit)
        .order_by(col(Interpretation.created_at).desc())
    )

    interpretations = session.exec(statement).all()

    return InterpretationsPublic(data=interpretations, count=count)


@router.get("/interpretations/{interpretation_id}", response_model=InterpretationPublic)
def read_interpretation(
    interpretation_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
) -> Interpretation:
    """Get single interpretation."""
    interpretation = session.exec(
        select(Interpretation)
        .where(Interpretation.id == interpretation_id)
        .options(
            selectinload(Interpretation.scene)  # type: ignore[arg-type]
            .selectinload(Scene.monitoring_aoi)  # type: ignore[arg-type]
            .selectinload(MonitoringAOI.monitoring)  # type: ignore[arg-type]
        )
    ).first()
    if not interpretation:
        raise HTTPException(status_code=404, detail="Interpretation not found")

    if (
        not current_user.is_admin
        and interpretation.scene.monitoring_aoi.monitoring.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this interpretation",
        )

    return interpretation
