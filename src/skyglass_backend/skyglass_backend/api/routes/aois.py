"""AOI handling module."""

import uuid

from fastapi import APIRouter, HTTPException
from shapely import wkt
from shapely.geometry import Polygon
from sqlmodel import func, select

from skyglass_backend.api.deps import CurrentUser, SessionDep
from skyglass_backend.constants import CRS_WGS_84, MAX_AOI_AREA_KM2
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
) -> MonitoringAOI:
    """Add AOI to monitoring."""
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
    return aoi


@router.get("/monitorings/{monitoring_id}/aois")
def read_aois_for_monitoring(
    *,
    session: SessionDep,
    monitoring_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> MonitoringAOIsPublic:
    """List AOIs for monitoring."""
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
    """Get single AOI with geometry."""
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
    """Update AOI geometry."""
    aoi = session.get(MonitoringAOI, aoi_id)
    if not aoi:
        raise HTTPException(status_code=404, detail="AOI not found")

    if aoi.monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to update this AOI",
        )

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
    """Delete AOI."""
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
