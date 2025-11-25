"""Monitoring handling module."""

import uuid

from fastapi import APIRouter, HTTPException
from sqlmodel import col, func, select

from skyglass_backend.api.deps import CurrentUser, SessionDep
from skyglass_backend.models import Interpretation, Message, MonitoringAOI, Scene
from skyglass_backend.models.export import MonitoringExport
from skyglass_backend.models.interpretation import InterpretationPublic
from skyglass_backend.models.monitoring import (
    Monitoring,
    MonitoringCreate,
    MonitoringPublic,
    MonitoringPublicWithRelations,
    MonitoringsPublic,
    MonitoringUpdate,
)
from skyglass_backend.models.monitoring_aoi import MonitoringAOIPublic
from skyglass_backend.models.scene import ScenePublic

router = APIRouter(prefix="/monitorings", tags=["monitorings"])


@router.post("/", response_model=MonitoringPublic)
def create_monitoring(
    *, session: SessionDep, monitoring_in: MonitoringCreate, current_user: CurrentUser
) -> Monitoring:
    """Create new monitoring."""
    if monitoring_in.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to create monitoring for another user",
        )

    monitoring = Monitoring.model_validate(monitoring_in)
    session.add(monitoring)
    session.commit()
    session.refresh(monitoring)
    return monitoring


@router.get("/")
def read_monitorings(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    active: bool | None = None,
) -> MonitoringsPublic:
    """Retrieve monitorings for current user."""
    count_statement = (
        select(func.count())
        .select_from(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    if active is not None:
        count_statement = count_statement.where(Monitoring.active == active)
    count = session.exec(count_statement).one()

    statement = select(Monitoring).where(Monitoring.user_id == current_user.id)
    if active is not None:
        statement = statement.where(Monitoring.active == active)
    statement = (
        statement.offset(skip).limit(limit).order_by(col(Monitoring.created_at).desc())
    )
    monitorings = session.exec(statement).all()

    return MonitoringsPublic(data=monitorings, count=count)


@router.get("/{monitoring_id}", response_model=MonitoringPublicWithRelations)
def read_monitoring(
    monitoring_id: uuid.UUID, session: SessionDep, current_user: CurrentUser
) -> Monitoring:
    """Get a specific monitoring by id."""
    monitoring = session.exec(
        select(Monitoring)
        .join(MonitoringAOI, isouter=True)
        .where(Monitoring.id == monitoring_id)
    ).first()
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")
    if not current_user.is_admin and (monitoring.user_id != current_user.id):
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this monitoring",
        )
    return monitoring


@router.patch("/{monitoring_id}", response_model=MonitoringPublic)
def update_monitoring(
    *,
    session: SessionDep,
    monitoring_id: uuid.UUID,
    monitoring_in: MonitoringUpdate,
    current_user: CurrentUser,
) -> Monitoring:
    """Update a monitoring."""
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")
    if monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to update this monitoring",
        )

    update_data = monitoring_in.model_dump(exclude_unset=True)
    if update_data:
        monitoring.sqlmodel_update(update_data)
        session.add(monitoring)
        session.commit()
        session.refresh(monitoring)

    return monitoring


@router.delete("/{monitoring_id}")
def delete_monitoring(
    session: SessionDep, current_user: CurrentUser, monitoring_id: uuid.UUID
) -> Message:
    """Delete a monitoring."""
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")
    if monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to delete this monitoring",
        )

    session.delete(monitoring)
    session.commit()
    return Message(message="Monitoring deleted successfully")


@router.get("/{monitoring_id}/export")
def export_monitoring_data(
    monitoring_id: uuid.UUID, session: SessionDep, current_user: CurrentUser
) -> MonitoringExport:
    """Export monitoring data with all related scenes and interpretations for GDPR compliance."""
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")
    if monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to export this monitoring",
        )

    aois_stmt = select(MonitoringAOI).where(
        MonitoringAOI.monitoring_id == monitoring_id
    )
    aois = session.exec(aois_stmt).all()
    aoi_ids = [a.id for a in aois]

    scenes_stmt = select(Scene).where(col(Scene.monitoring_aoi_id).in_(aoi_ids))
    scenes = session.exec(scenes_stmt).all()
    scene_ids = [s.id for s in scenes]

    interpretations_stmt = select(Interpretation).where(
        col(Interpretation.scene_id).in_(scene_ids)
    )
    interpretations = session.exec(interpretations_stmt).all()

    return MonitoringExport(
        monitoring=MonitoringPublic.model_validate(monitoring),
        aois=[MonitoringAOIPublic.model_validate(a) for a in aois],
        scenes=[ScenePublic.model_validate(s) for s in scenes],
        interpretations=[
            InterpretationPublic.model_validate(i) for i in interpretations
        ],
    )
