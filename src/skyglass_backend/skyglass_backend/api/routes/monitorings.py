"""Monitoring handling module."""

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from sqlmodel import Session, col, func, select

from skyglass_backend.api.deps import CurrentUser, MonitoringJobDep, SessionDep
from skyglass_backend.core.logging import set_user_id
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import Interpretation, Message, MonitoringAOI, Scene
from skyglass_backend.models.export_audit import DataExport, ExportType
from skyglass_backend.models.export_responses import MonitoringExport
from skyglass_backend.models.interpretation import InterpretationPublic
from skyglass_backend.models.monitoring import (
    Monitoring,
    MonitoringCreate,
    MonitoringPublic,
    MonitoringPublicWithRelations,
    MonitoringsPublic,
    MonitoringsPublicWithAOIs,
    MonitoringUpdate,
)
from skyglass_backend.models.monitoring_aoi import MonitoringAOIPublic
from skyglass_backend.models.scene import ScenePublic
from skyglass_backend.models.user import UserRole

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/monitorings", tags=["monitorings"])


def validate_monitoring_start_time(
    start_time: datetime | None, current_user: CurrentUser
) -> None:
    """Validate monitoring start time based on user role.

    Free users: max 7 days back.
    Pro/Enterprise users: max 30 days back.
    Admins: unlimited.
    """
    if not start_time or current_user.is_admin:
        return

    now = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    max_days = 7 if current_user.role == UserRole.FREE else 30
    min_start_time = now - timedelta(
        days=max_days, hours=12
    )  # add 12h of leeway due to timezone differences

    if start_time <= min_start_time:
        role_name = "Free" if current_user.role == UserRole.FREE else "Pro/Enterprise"
        raise HTTPException(
            status_code=400,
            detail=f"{role_name} users can only monitor up to {max_days} days in the past.",
        )


@router.post("/", response_model=MonitoringPublic)
def create_monitoring(
    *,
    session: SessionDep,
    monitoring_in: MonitoringCreate,
    current_user: CurrentUser,
    monitoring_job: MonitoringJobDep,
    background_tasks: BackgroundTasks,
) -> Monitoring:
    """Create a new monitoring for satellite imagery analysis.

    Creates a monitoring configuration that will periodically check satellite imagery
    for specified conditions. Users must add at least one AOI to the monitoring after
    creation for it to become active.

    Args:
        session: Database session dependency.
        monitoring_in: Monitoring configuration including name, description, type, and definition.
        current_user: Authenticated user creating the monitoring.
        monitoring_job: Monitoring job service for triggering immediate processing.
        background_tasks: FastAPI background tasks for async processing.

    Returns:
        MonitoringPublic: Created monitoring with generated ID and timestamps.

    Raises:
        HTTPException: 403 if trying to create monitoring for another user.
    """
    if monitoring_in.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to create monitoring for another user",
        )

    validate_monitoring_start_time(monitoring_in.monitoring_start_time, current_user)

    monitoring = Monitoring.model_validate(monitoring_in)
    session.add(monitoring)
    session.commit()
    session.refresh(monitoring)

    logger.info(
        f"Created monitoring {monitoring.id} (user_id={current_user.id}, type={monitoring.monitoring_type})"
    )

    if monitoring_job and monitoring.active:
        background_tasks.add_task(
            _process_monitoring_background,
            monitoring_id=monitoring.id,
            user_id=str(current_user.id),
            monitoring_job=monitoring_job,
        )

    return monitoring


def _process_monitoring_background(
    monitoring_id: uuid.UUID, user_id: str, monitoring_job: MonitoringJobDep
) -> None:
    """Process a monitoring in the background after creation.

    This function runs as a FastAPI background task to avoid blocking the
    HTTP response when creating a monitoring.

    Args:
        monitoring_id: UUID of the monitoring to process.
        user_id: ID of the user who owns the monitoring.
        monitoring_job: Monitoring job service for processing.
    """
    set_user_id(user_id)

    if not monitoring_job:
        logger.warning(
            f"Monitoring job service not available, skipping background processing of monitoring {monitoring_id} (user_id={user_id})"
        )
        return

    try:
        with Session(get_engine()) as session:
            monitoring = session.get(Monitoring, monitoring_id)
            if monitoring:
                logger.info(
                    f"Background processing monitoring {monitoring_id} after creation (user_id={user_id})"
                )
                monitoring_job.process_monitoring(session, monitoring)
                session.commit()
                logger.info(
                    f"Completed background processing of monitoring {monitoring_id} (user_id={user_id})"
                )
    except Exception:
        logger.exception(
            f"Error processing monitoring {monitoring_id} in background task (user_id={user_id})"
        )
    finally:
        set_user_id(None)


@router.get("/")
def read_monitorings(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    active: bool | None = None,
    include_aois: Annotated[
        bool, Query(description="Include AOIs for each monitoring")
    ] = False,
) -> MonitoringsPublic | MonitoringsPublicWithAOIs:
    """Retrieve all monitorings for the authenticated user with pagination and filtering.

    Returns a paginated list of the user's monitorings, ordered by creation date (newest first).
    Can be filtered by active status. Optionally includes AOIs for each monitoring.

    Args:
        session: Database session dependency.
        current_user: Authenticated user.
        skip: Number of records to skip for pagination (default: 0).
        limit: Maximum number of records to return (default: 100).
        active: Filter by active status. None returns all monitorings.
        include_aois: Include AOIs for each monitoring (default: False).

    Returns:
        MonitoringsPublic | MonitoringsPublicWithAOIs: Paginated list of monitorings with total count.
    """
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

    if include_aois:
        return MonitoringsPublicWithAOIs(data=monitorings, count=count)

    return MonitoringsPublic(data=monitorings, count=count)


@router.get("/{monitoring_id}", response_model=MonitoringPublicWithRelations)
def read_monitoring(
    monitoring_id: uuid.UUID, session: SessionDep, current_user: CurrentUser
) -> Monitoring:
    """Get detailed information for a specific monitoring including related AOIs.

    Retrieves a monitoring by ID with all associated Areas of Interest.
    Users can only access their own monitorings unless they are admins.

    Args:
        monitoring_id: UUID of the monitoring to retrieve.
        session: Database session dependency.
        current_user: Authenticated user.

    Returns:
        Monitoring: Complete monitoring details including AOIs.

    Raises:
        HTTPException: 404 if monitoring not found.
        HTTPException: 403 if user doesn't have access to this monitoring.
    """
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
    """Update monitoring configuration (name, description, active status, etc).

    Allows users to modify their monitoring settings. Common updates include
    activating/deactivating monitoring or updating the monitoring definition.

    Args:
        session: Database session dependency.
        monitoring_id: UUID of the monitoring to update.
        monitoring_in: Updated monitoring fields (only provided fields are updated).
        current_user: Authenticated user.

    Returns:
        MonitoringPublic: Updated monitoring.

    Raises:
        HTTPException: 404 if monitoring not found.
        HTTPException: 403 if user doesn't own this monitoring.
    """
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
        logger.info(
            f"Updated monitoring {monitoring_id} (user_id={current_user.id}, fields={list(update_data.keys())})"
        )

    return monitoring


@router.delete("/{monitoring_id}")
def delete_monitoring(
    session: SessionDep, current_user: CurrentUser, monitoring_id: uuid.UUID
) -> Message:
    """Permanently delete a monitoring and all associated data.

    Deletes the monitoring along with all related AOIs, scenes, interpretations,
    and notifications. This action cannot be undone.

    Args:
        session: Database session dependency.
        current_user: Authenticated user.
        monitoring_id: UUID of the monitoring to delete.

    Returns:
        Message: Confirmation of successful deletion.

    Raises:
        HTTPException: 404 if monitoring not found.
        HTTPException: 403 if user doesn't own this monitoring.
    """
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")
    if not current_user.is_admin and monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to delete this monitoring",
        )

    logger.info(
        f"Deleting monitoring {monitoring_id} (user_id={current_user.id}, name={monitoring.name})"
    )
    session.delete(monitoring)
    session.commit()
    return Message(message="Monitoring deleted successfully")


@router.get("/{monitoring_id}/export")
def export_monitoring_data(
    monitoring_id: uuid.UUID, session: SessionDep, current_user: CurrentUser
) -> MonitoringExport:
    """Export complete monitoring data for GDPR compliance and data portability.

    Exports all data associated with a monitoring including configuration, AOIs,
    scenes, and interpretations in a structured format. Useful for data backup,
    migration, or GDPR data export requests.

    Args:
        monitoring_id: UUID of the monitoring to export.
        session: Database session dependency.
        current_user: Authenticated user.

    Returns:
        MonitoringExport: Complete monitoring data export including all related entities.

    Raises:
        HTTPException: 404 if monitoring not found.
        HTTPException: 403 if user doesn't own this monitoring.
    """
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

    data_export = DataExport(
        user_id=current_user.id,
        export_type=ExportType.MONITORING,
        monitoring_id=monitoring_id,
        monitorings_count=1,
        aois_count=len(aois),
        scenes_count=len(scenes),
        interpretations_count=len(interpretations),
        notifications_count=0,
    )
    session.add(data_export)
    session.commit()

    return MonitoringExport(
        monitoring=MonitoringPublic.model_validate(monitoring),
        aois=[MonitoringAOIPublic.model_validate(a) for a in aois],
        scenes=[ScenePublic.model_validate(s) for s in scenes],
        interpretations=[
            InterpretationPublic.model_validate(i) for i in interpretations
        ],
    )
