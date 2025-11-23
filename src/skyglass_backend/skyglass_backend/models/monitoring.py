"""Monitoring data models."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from geoalchemy2 import Geometry, WKBElement
from geoalchemy2.shape import to_shape
from pydantic import field_validator, model_validator
from shapely.geometry import Polygon
from sqlalchemy import DateTime
from sqlmodel import Column, Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.scene import Scene
    from skyglass_backend.models.user import User

from enum import Enum

MIN_DEFINITION_LENGTH = 20
MAX_DEFINITION_LENGTH = 1000


class MonitoringValidationError(ValueError):
    """Raised when monitoring validation fails."""


class MonitoringType(str, Enum):
    """Types of monitoring available."""

    NATURAL_LANGUAGE = "natural_language"
    SNOW_DETECTION = "snow_detection"
    WILDFIRE_DETECTION = "wildfire_detection"
    DEFORESTATION_DETECTION = "deforestation_detection"
    MILITARY_BUILDUP_DETECTION = "military_buildup_detection"


def validate_monitoring_definition(
    monitoring_type: MonitoringType,
    monitoring_definition: str | None,
    *,
    allow_none: bool = False,
) -> None:
    """Validate that monitoring type and monitoring_definition are compatible.

    Args:
        monitoring_type: The monitoring type
        monitoring_definition: The monitoring definition
        allow_none: Whether None monitoring_definition is allowed for natural language (for updates)

    Raises:
        MonitoringValidationError: If validation fails
    """
    if monitoring_type == MonitoringType.NATURAL_LANGUAGE:
        if monitoring_definition is None:
            if not allow_none:
                msg = (
                    "Natural Language monitoring type requires a monitoring definition"
                )
                raise MonitoringValidationError(msg)
            return

        trimmed = monitoring_definition.strip()
        if not trimmed:
            msg = "Natural Language monitoring definition cannot be empty or contain only whitespace"
            raise MonitoringValidationError(msg)

        if len(trimmed) < MIN_DEFINITION_LENGTH:
            msg = f"Natural Language monitoring definition must be at least {MIN_DEFINITION_LENGTH} characters"
            raise MonitoringValidationError(msg)

        if len(trimmed) > MAX_DEFINITION_LENGTH:
            msg = f"Natural Language monitoring definition cannot exceed {MAX_DEFINITION_LENGTH} characters"
            raise MonitoringValidationError(msg)
    elif monitoring_definition is not None and monitoring_definition.strip():
        msg = f"{monitoring_type.value} monitoring type does not accept custom definitions"
        raise MonitoringValidationError(msg)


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

    geometry: str


class MonitoringAOIsPublic(SQLModel):
    """Paginated monitoring AOIs list response model."""

    data: list[MonitoringAOIPublic]
    count: int


# Shared properties
class MonitoringBase(SQLModel):
    """Base monitoring model."""

    name: str = Field(max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    monitoring_type: MonitoringType = Field(index=True)
    monitoring_definition: str | None = Field(default=None, max_length=2000)
    active: bool = Field(default=True)


class MonitoringCreate(MonitoringBase):
    """Monitoring creation model."""

    user_id: uuid.UUID

    @model_validator(mode="after")
    def validate_definition(self) -> "MonitoringCreate":
        """Validate that monitoring type and monitoring_definition are compatible."""
        validate_monitoring_definition(self.monitoring_type, self.monitoring_definition)
        return self


class MonitoringUpdate(SQLModel):
    """Monitoring update model with optional fields."""

    name: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    monitoring_type: str | None = Field(default=None, max_length=100)
    monitoring_definition: str | None = Field(default=None, max_length=2000)
    active: bool | None = None

    @model_validator(mode="after")
    def validate_definition(self) -> "MonitoringUpdate":
        """Validate that monitoring type and monitoring_definition are compatible when provided."""
        if self.monitoring_type is None:
            return self

        try:
            monitoring_type = MonitoringType(self.monitoring_type)
        except ValueError:
            return self

        validate_monitoring_definition(
            monitoring_type, self.monitoring_definition, allow_none=True
        )
        return self


class Monitoring(MonitoringBase, table=True):
    """Monitoring database table model."""

    __tablename__ = "monitorings"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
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
    aois: list[MonitoringAOI] = Relationship(
        back_populates="monitoring",
        cascade_delete=True,
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    @property
    def monitoring_type_title(self) -> str:
        """Title to use for monitoring type."""
        return self.monitoring_type.value.replace("_", " ").title()


class MonitoringPublic(MonitoringBase):
    """Monitoring public API response model."""

    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class MonitoringPublicWithRelations(MonitoringPublic):
    """Monitoring public API response model with related data."""

    aois: list[MonitoringAOIPublic]


class MonitoringsPublic(SQLModel):
    """Paginated monitorings list response model."""

    data: list[MonitoringPublic]
    count: int
