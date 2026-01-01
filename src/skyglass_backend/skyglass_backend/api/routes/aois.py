"""AOI handling module."""

import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException
from shapely import wkt
from shapely.geometry import Polygon
from sqlmodel import Session, func, select

from skyglass_backend.api.deps import CurrentUser, MonitoringJobDep, SessionDep
from skyglass_backend.constants import CRS_WGS_84, MAX_AOI_AREA_KM2
from skyglass_backend.core.logging import set_user_id
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import Message
from skyglass_backend.models.monitoring import Monitoring
from skyglass_backend.models.monitoring_aoi import (
    MonitoringAOI,
    MonitoringAOICreate,
    MonitoringAOIPublic,
    MonitoringAOIsPublic,
    MonitoringAOIUpdate,
)
from skyglass_backend.utils.projections import get_geom_area_sq_meters

logger = logging.getLogger(__name__)

router = APIRouter(tags=["aois"])


def validate_geometry(geometry_wkt: str) -> None:
    """Validate AOI geometry.

    Args:
        geometry_wkt: Well-Known Text representation of the geometry

    Raises:
        HTTPException: If geometry is invalid
    """
    try:
        geom = wkt.loads(geometry_wkt)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid WKT geometry format: {e!s}",
        ) from e

    if not isinstance(geom, Polygon):
        raise HTTPException(
            status_code=400,
            detail="Geometry must be a Polygon",
        )

    if not geom.is_valid:
        raise HTTPException(
            status_code=400,
            detail="Geometry is not valid (may contain self-intersections or other issues)",
        )

    area = geom.area
    if area == 0:
        raise HTTPException(
            status_code=400,
            detail="AOI area cannot be zero",
        )

    area_km2 = get_geom_area_sq_meters(geom, CRS_WGS_84) * 1e-6
    if area_km2 > MAX_AOI_AREA_KM2:
        raise HTTPException(
            status_code=400,
            detail=f"AOI area ({area:.2f} sq km) exceeds maximum allowed area ({MAX_AOI_AREA_KM2} sq km)",
        )


@router.post("/monitorings/{monitoring_id}/aois", response_model=MonitoringAOIPublic)
def create_aoi(
    *,
    session: SessionDep,
    monitoring_id: uuid.UUID,
    aoi_in: MonitoringAOICreate,
    current_user: CurrentUser,
    monitoring_job: MonitoringJobDep,
    background_tasks: BackgroundTasks,
) -> MonitoringAOI:
    """Add an Area of Interest (AOI) to a monitoring.

    Creates a new AOI defined by a polygon geometry in WKT format. The AOI geometry
    is validated for proper format, size limits, and topology.

    Args:
        session: Database session dependency.
        monitoring_id: UUID of the monitoring to add the AOI to.
        aoi_in: AOI creation data including geometry.
        current_user: Authenticated user creating the AOI.
        monitoring_job: Monitoring job service for triggering immediate processing.
        background_tasks: FastAPI background tasks for async processing.

    Returns:
        MonitoringAOIPublic: Created AOI with generated ID.

    Raises:
        HTTPException: 404 if monitoring not found.
        HTTPException: 403 if user doesn't own the monitoring.
        HTTPException: 400 if geometry is invalid, too large, or monitoring ID mismatch.
    """
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")

    if monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to add AOI to this monitoring",
        )

    if aoi_in.monitoring_id != monitoring_id:
        raise HTTPException(
            status_code=400,
            detail="Monitoring ID in path must match monitoring ID in request body",
        )

    validate_geometry(aoi_in.geometry)

    aoi = MonitoringAOI.model_validate(aoi_in)
    session.add(aoi)
    session.commit()
    session.refresh(aoi)

    if monitoring_job and monitoring.active:
        background_tasks.add_task(
            _process_monitoring_after_aoi_background,
            monitoring_id=monitoring_id,
            user_id=str(current_user.id),
            monitoring_job=monitoring_job,
        )

    logger.info(
        f"Created AOI {aoi.id} for monitoring {monitoring_id} (user_id={current_user.id})"
    )
    return aoi


def _process_monitoring_after_aoi_background(
    monitoring_id: uuid.UUID, user_id: str, monitoring_job: MonitoringJobDep
) -> None:
    """Process a monitoring in the background after AOI creation.

    This function runs as a FastAPI background task to avoid blocking the
    HTTP response when creating an AOI.

    Args:
        monitoring_id: UUID of the monitoring to process.
        user_id: ID of the user who owns the monitoring.
        monitoring_job: Monitoring job service for processing.
    """
    set_user_id(user_id)
    try:
        if not monitoring_job:
            logger.warning(
                f"Monitoring job service not available, skipping background processing of monitoring {monitoring_id} (user_id={user_id})"
            )
            return

        with Session(get_engine()) as session:
            monitoring = session.get(Monitoring, monitoring_id)
            if monitoring:
                logger.info(
                    f"Background processing monitoring {monitoring_id} after AOI creation (user_id={user_id})"
                )
                monitoring_job.process_monitoring(session, monitoring)
                session.commit()
                logger.info(
                    f"Completed background processing of monitoring {monitoring_id} (user_id={user_id})"
                )
    except Exception:
        logger.exception(
            f"Error processing monitoring {monitoring_id} in background task after AOI creation (user_id={user_id})"
        )
    finally:
        set_user_id(None)


@router.get("/monitorings/{monitoring_id}/aois")
def read_aois_for_monitoring(
    *,
    session: SessionDep,
    monitoring_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> MonitoringAOIsPublic:
    """List all Areas of Interest for a specific monitoring with pagination.

    Retrieves all AOIs associated with a monitoring, including their geometry.
    Users can only access AOIs for their own monitorings unless they are admins.

    Args:
        session: Database session dependency.
        monitoring_id: UUID of the monitoring.
        current_user: Authenticated user.
        skip: Number of records to skip for pagination (default: 0).
        limit: Maximum number of records to return (default: 100).

    Returns:
        MonitoringAOIsPublic: Paginated list of AOIs with total count.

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
        .select_from(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
        .offset(skip)
        .limit(limit)
    )
    aois = session.exec(statement).all()

    return MonitoringAOIsPublic(data=aois, count=count)


@router.get("/aois/{aoi_id}", response_model=MonitoringAOIPublic)
def read_aoi(
    aoi_id: uuid.UUID, session: SessionDep, current_user: CurrentUser
) -> MonitoringAOI:
    """Get a single AOI by ID with geometry details.

    Retrieves complete AOI information including the polygon geometry in WKT format.

    Returns:
        MonitoringAOIPublic: AOI details with geometry.

    Raises:
        HTTPException: 404 if AOI not found.
        HTTPException: 403 if user doesn't own the associated monitoring.
    """
    aoi = session.get(MonitoringAOI, aoi_id)
    if not aoi:
        raise HTTPException(status_code=404, detail="AOI not found")

    if not current_user.is_admin and aoi.monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this AOI",
        )

    return aoi


@router.patch("/aois/{aoi_id}", response_model=MonitoringAOIPublic)
def update_aoi(
    *,
    session: SessionDep,
    aoi_id: uuid.UUID,
    aoi_in: MonitoringAOIUpdate,
    current_user: CurrentUser,
) -> MonitoringAOI:
    """Update AOI geometry or other properties.

    Allows modifying the AOI polygon geometry. New geometry is validated for
    proper format, size constraints, and topology before being saved.

    Args:
        session: Database session dependency.
        aoi_id: UUID of the AOI to update.
        aoi_in: Updated AOI fields (only provided fields are updated).
        current_user: Authenticated user.

    Returns:
        MonitoringAOIPublic: Updated AOI.

    Raises:
        HTTPException: 404 if AOI not found.
        HTTPException: 403 if user doesn't own the associated monitoring.
        HTTPException: 400 if new geometry is invalid or too large.
    """
    aoi = session.get(MonitoringAOI, aoi_id)
    if not aoi:
        raise HTTPException(status_code=404, detail="AOI not found")

    if aoi.monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to update this AOI",
        )

    if aoi_in.geometry is not None:
        validate_geometry(aoi_in.geometry)

    update_data = aoi_in.model_dump(exclude_unset=True)
    if update_data:
        aoi.sqlmodel_update(update_data)
        session.add(aoi)
        session.commit()
        session.refresh(aoi)

    return aoi


@router.delete("/aois/{aoi_id}")
def delete_aoi(
    session: SessionDep, current_user: CurrentUser, aoi_id: uuid.UUID
) -> Message:
    """Delete an AOI and all associated scenes and interpretations.

    Permanently removes the AOI along with all scenes, interpretations, and
    notifications related to this AOI. This action cannot be undone.

    Args:
        session: Database session dependency.
        current_user: Authenticated user.
        aoi_id: UUID of the AOI to delete.

    Returns:
        Message: Confirmation of successful deletion.

    Raises:
        HTTPException: 404 if AOI not found.
        HTTPException: 403 if user doesn't own the associated monitoring.
    """
    aoi = session.get(MonitoringAOI, aoi_id)
    if not aoi:
        raise HTTPException(status_code=404, detail="AOI not found")

    if aoi.monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to delete this AOI",
        )

    session.delete(aoi)
    session.commit()
    return Message(message="AOI deleted successfully")
