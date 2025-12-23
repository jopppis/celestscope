"""Scene data models for processed satellite imagery."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Optional, cast

from geoalchemy2 import Geometry, WKBElement
from geoalchemy2.shape import to_shape
from pydantic import field_validator
from shapely.geometry import Polygon
from sqlalchemy import DateTime, Index, UniqueConstraint
from sqlmodel import Column, Field, Relationship, SQLModel

from skyglass_backend.models.image import ImagePublic
from skyglass_backend.models.interpretation import InterpretationPublic
from skyglass_backend.models.monitoring_aoi import MonitoringAOIPublic

if TYPE_CHECKING:
    from skyglass_backend.models import Image, Interpretation, MonitoringAOI
    from skyglass_backend.models.notification import Notification


class Scene(SQLModel, table=True):
    """Scene database table model.

    A scene represents a processed/clipped satellite image for a specific monitoring AOI.
    It is created when an Image intersects with a monitoring AOI and has been
    preprocessed (cloud masking, clipping to AOI bounds).
    """

    __tablename__ = "scenes"
    __table_args__ = (
        UniqueConstraint("image_id", "monitoring_aoi_id", name="uq_scene_image_aoi"),
        Index("ix_scenes_created_at", "created_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    image_id: uuid.UUID = Field(foreign_key="images.id", index=True, ondelete="CASCADE")
    monitoring_aoi_id: uuid.UUID = Field(
        foreign_key="monitoring_aois.id", index=True, ondelete="CASCADE"
    )

    url: str | None = Field(default=None, max_length=1000)

    # Geometry of the scene (related to monitoring AOI but includes buffer
    # around AOI and can be partial if on image boundary)
    geometry: str | None = Field(
        default=None,
        sa_column=Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=True),
    )

    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)

    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)

    skipped: bool = Field(default=False, index=True)

    # Scene has been processed to generate a scene image for LLM interpretation
    # Does not mean that the LLM interpretation is done
    processed: bool = Field(default=False, index=True)

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationships
    image: "Image" = Relationship(back_populates="scenes")
    monitoring_aoi: "MonitoringAOI" = Relationship(back_populates="scenes")
    interpretation: Optional["Interpretation"] = Relationship(
        back_populates="scene",
        cascade_delete=True,
    )
    notifications: list["Notification"] = Relationship(
        back_populates="scene",
        cascade_delete=True,
    )

    @property
    def geometry_shape(self) -> Polygon:
        """Get shapely geometry from the geometry."""
        # Alembic does not work properly if we type the geometry as WKBElement
        # so keep the type hint as str but what geoalchemy actually returns is a
        # WKBElement
        return cast(Polygon, to_shape(cast(WKBElement, self.geometry)))


class SceneBase(SQLModel):
    """Base scene model with common fields."""

    url: str | None = Field(default=None, max_length=1000)
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)
    skipped: bool = False
    processed: bool = False


class SceneCreate(SceneBase):
    """Scene creation model."""

    image_id: uuid.UUID
    monitoring_aoi_id: uuid.UUID


class SceneUpdate(SQLModel):
    """Scene update model with optional fields."""

    url: str | None = Field(default=None, max_length=1000)
    geometry: str | None = None
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)
    processed: bool | None = None


class ScenePublic(SceneBase):
    """Scene public API response model."""

    id: uuid.UUID
    image_id: uuid.UUID
    monitoring_aoi_id: uuid.UUID
    geometry: str | None
    signed_url: str | None = Field(default=None)
    created_at: datetime
    updated_at: datetime

    @field_validator("geometry", mode="before")
    @classmethod
    def convert_geometry(cls, v: WKBElement | str | None) -> str | None:
        """Convert geometry from WKBElement to str.

        Geometries from DB are received as WKBElement from Geolachemy.
        For FastAPI models we want to convert those to WKT for API endpoints.
        """
        if isinstance(v, WKBElement):
            return str(to_shape(v).wkt)
        return v


class ScenePublicWithRelations(ScenePublic):
    """Scene public API response model with related data."""

    interpretation: InterpretationPublic | None = None
    image: ImagePublic | None = None
    monitoring_aoi: MonitoringAOIPublic | None = None


class ScenesPublic(SQLModel):
    """Paginated scenes list response model."""

    data: list[ScenePublic]
    count: int


class ScenesPublicWithRelations(SQLModel):
    """Paginated scenes list response model with related data."""

    data: list[ScenePublicWithRelations]
    count: int
