"""Monitoring data models."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from geoalchemy2 import Geometry, WKBElement
from geoalchemy2.shape import to_shape
from shapely.geometry import Polygon
from sqlalchemy import DateTime
from sqlmodel import Column, Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.scene import Scene
    from skyglass_backend.models.user import User


class MonitoringType(SQLModel, table=True):
    """Monitoring type database table model."""

    __tablename__ = "monitoring_types"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(unique=True, index=True, max_length=100)
    description: str = Field(max_length=500)
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationship
    monitorings: list["Monitoring"] = Relationship(back_populates="monitoring_type")


class MonitoringTypeCreate(SQLModel):
    """Monitoring type creation model."""

    name: str = Field(max_length=100)
    description: str = Field(max_length=500)


class MonitoringTypePublic(SQLModel):
    """Monitoring type public API response model."""

    id: uuid.UUID
    name: str
    description: str
    created_at: datetime


class MonitoringTypesPublic(SQLModel):
    """Paginated monitoring types list response model."""

    data: list[MonitoringTypePublic]
    count: int


class MonitoringAOI(SQLModel, table=True):
    """Monitoring AOI (Area of Interest) database table model with PostGIS geometry."""

    __tablename__ = "monitoring_aois"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    monitoring_id: uuid.UUID = Field(foreign_key="monitorings.id", index=True)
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
    geometry: str


class MonitoringAOIPublic(SQLModel):
    """Monitoring AOI public API response model."""

    id: uuid.UUID
    monitoring_id: uuid.UUID
    geometry: str
    created_at: datetime


# Shared properties
class MonitoringBase(SQLModel):
    """Base monitoring model."""

    name: str = Field(max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    extra_info: str | None = Field(
        default=None, max_length=2000
    )  # e.g., questions for LLM
    active: bool = Field(default=True)


class MonitoringCreate(MonitoringBase):
    """Monitoring creation model."""

    user_id: uuid.UUID
    monitoring_type_id: uuid.UUID


class MonitoringUpdate(SQLModel):
    """Monitoring update model with optional fields."""

    name: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    extra_info: str | None = Field(default=None, max_length=2000)
    active: bool | None = None
    monitoring_type_id: uuid.UUID | None = None


class Monitoring(MonitoringBase, table=True):
    """Monitoring database table model."""

    __tablename__ = "monitorings"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    monitoring_type_id: uuid.UUID = Field(
        foreign_key="monitoring_types.id", index=True, ondelete="RESTRICT"
    )
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationships
    user: "User" = Relationship(back_populates="monitorings")
    monitoring_type: MonitoringType = Relationship(back_populates="monitorings")
    aois: list[MonitoringAOI] = Relationship(
        back_populates="monitoring",
        cascade_delete=True,
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class MonitoringPublic(MonitoringBase):
    """Monitoring public API response model."""

    id: uuid.UUID
    user_id: uuid.UUID
    monitoring_type_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class MonitoringPublicWithRelations(MonitoringPublic):
    """Monitoring public API response model with related data."""

    monitoring_type: MonitoringTypePublic
    aois: list[MonitoringAOIPublic]


class MonitoringsPublic(SQLModel):
    """Paginated monitorings list response model."""

    data: list[MonitoringPublic]
    count: int
