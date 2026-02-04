"""Scene data models for processed satellite imagery."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Optional, cast

from geoalchemy2 import Geometry, WKBElement
from geoalchemy2.shape import to_shape
from pydantic import computed_field, field_validator
from shapely.geometry import Polygon
from sqlalchemy import DateTime, Index, UniqueConstraint
from sqlmodel import Column, Field, Relationship, SQLModel

from celestscope_backend.models.image import ImagePublic
from celestscope_backend.models.interpretation import InterpretationPublic
from celestscope_backend.models.monitoring_aoi import MonitoringAOIPublic
from celestscope_backend.models.scene_image import SceneImage

if TYPE_CHECKING:
    from celestscope_backend.models import Image, Interpretation, MonitoringAOI
    from celestscope_backend.models.notification import Notification


class Scene(SQLModel, table=True):
    """Scene database table model.

    A scene represents processed satellite imagery for a specific monitoring AOI.
    It can be composed of multiple images from the same satellite pass (datatake),
    which are mosaicked together to cover the full AOI.
    """

    __tablename__ = "scenes"
    __table_args__ = (
        UniqueConstraint(
            "datatake_id", "monitoring_aoi_id", name="uq_scene_datatake_aoi"
        ),
        Index("ix_scenes_created_at", "created_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Datatake identifier groups images from the same satellite pass
    datatake_id: str = Field(max_length=255, index=True)

    # Foreign key to monitoring AOI
    monitoring_aoi_id: uuid.UUID = Field(
        foreign_key="monitoring_aois.id", index=True, ondelete="CASCADE"
    )

    url: str | None = Field(default=None, max_length=1000)
    thumbnail_url: str | None = Field(default=None, max_length=1000)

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
    images: list["Image"] = Relationship(
        back_populates="scenes",
        link_model=SceneImage,
        sa_relationship_kwargs={"passive_deletes": True},
    )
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

    @property
    def acquisition_datetime(self) -> datetime | None:
        """Get acquisition datetime from the first image."""
        if self.images:
            return self.images[0].acquisition_datetime
        return None


class SceneBase(SQLModel):
    """Base scene model with common fields."""

    url: str | None = Field(default=None, max_length=1000)
    thumbnail_url: str | None = Field(default=None, max_length=1000)
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)
    skipped: bool = False
    processed: bool = False


class SceneCreate(SceneBase):
    """Scene creation model."""

    datatake_id: str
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
    datatake_id: str
    monitoring_aoi_id: uuid.UUID
    geometry: str | None
    signed_url: str | None = Field(default=None)
    signed_thumbnail_url: str | None = Field(default=None)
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
    images: list[ImagePublic] = []
    monitoring_aoi: MonitoringAOIPublic | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def acquisition_datetime(self) -> datetime | None:
        """Get acquisition datetime from the first image."""
        if self.images:
            return self.images[0].acquisition_datetime
        return None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def satellite_platform(self) -> str | None:
        """Get satellite platform from the first image."""
        if self.images:
            return self.images[0].satellite_platform
        return None


class ScenesPublic(SQLModel):
    """Paginated scenes list response model."""

    data: list[ScenePublic]
    count: int


class ScenesPublicWithRelations(SQLModel):
    """Paginated scenes list response model with related data."""

    data: list[ScenePublicWithRelations]
    count: int
