"""Monitoring AOI (Area of Interest) models."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from geoalchemy2 import Geometry, WKBElement
from geoalchemy2.shape import to_shape
from pydantic import field_validator
from shapely.geometry import Polygon
from sqlalchemy import DateTime, String
from sqlmodel import Column, Field, Relationship, SQLModel

if TYPE_CHECKING:
    from celestscope_backend.models.monitoring import Monitoring
    from celestscope_backend.models.scene import Scene


class MonitoringAOI(SQLModel, table=True):
    """Monitoring AOI (Area of Interest) database table model with PostGIS geometry."""

    __tablename__ = "monitoring_aois"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    monitoring_id: uuid.UUID = Field(
        foreign_key="monitorings.id", index=True, ondelete="CASCADE"
    )
    name: str = Field(sa_column=Column(String(length=100), nullable=False))
    geometry: str = Field(
        sa_column=Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)
    )
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationships
    monitoring: "Monitoring" = Relationship(back_populates="aois")
    scenes: list["Scene"] = Relationship(
        back_populates="monitoring_aoi", cascade_delete=True
    )

    @property
    def geometry_shape(self) -> Polygon:
        """Get shapely geometry from the geometry."""
        # Alembic does not work properly if we type the geometry as WKBElement
        # so keep the type hint as str but what geoalchemy actually returns is a
        # WKBElement
        return cast(Polygon, to_shape(cast(WKBElement, self.geometry)))


class MonitoringAOICreate(SQLModel):
    """Monitoring AOI creation model."""

    monitoring_id: uuid.UUID
    name: str
    geometry: str


class MonitoringAOIPublic(SQLModel):
    """Monitoring AOI public API response model."""

    id: uuid.UUID
    monitoring_id: uuid.UUID
    name: str
    geometry: str
    created_at: datetime

    @field_validator("geometry", mode="before")
    @classmethod
    def convert_geometry(cls, v: WKBElement | str) -> str:
        """Convert geometry from WKBElement to str.

        Geometries from DB are received as WKBElement from Geolachemy.
        For FastAPI models we want to convert those to WKT for API endpoints.
        """
        if isinstance(v, WKBElement):
            return str(to_shape(v).wkt)
        return v


class MonitoringAOIUpdate(SQLModel):
    """Monitoring AOI update model."""

    name: str | None = None
    geometry: str | None = None


class MonitoringAOIsPublic(SQLModel):
    """Paginated monitoring AOIs list response model."""

    data: list[MonitoringAOIPublic]
    count: int
