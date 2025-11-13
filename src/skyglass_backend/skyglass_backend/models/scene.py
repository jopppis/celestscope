"""Scene data models for processed satellite imagery."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, UniqueConstraint
from sqlmodel import Column, Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.image import Image
    from skyglass_backend.models.interpretation import Interpretation
    from skyglass_backend.models.monitoring import MonitoringAOI


class Scene(SQLModel, table=True):
    """Scene database table model.

    A scene represents a processed/clipped satellite image for a specific monitoring AOI.
    It is created when an Image intersects with a monitoring AOI and has been
    preprocessed (cloud masking, clipping to AOI bounds).
    """

    __tablename__ = "scenes"
    __table_args__ = (
        UniqueConstraint("image_id", "monitoring_aoi_id", name="uq_scene_image_aoi"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    image_id: uuid.UUID = Field(foreign_key="images.id", index=True, ondelete="CASCADE")
    monitoring_aoi_id: uuid.UUID = Field(
        foreign_key="monitoring_aois.id", index=True, ondelete="CASCADE"
    )

    file_path: str = Field(max_length=1000)

    # Geometry of the scene (related to monitoring AOI but may include buffer around AOI or be partial if on image boundary)
    geometry: str = Field(
        sa_column=Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)
    )

    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)

    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)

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
    interpretation: "Interpretation | None" = Relationship(
        back_populates="scene", cascade_delete=True, sa_relationship_kwargs={"uselist": False}
    )


class SceneBase(SQLModel):
    """Base scene model with common fields."""

    file_path: str = Field(max_length=1000)
    geometry: str  # WKT string representation
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)
    processed: bool = False


class SceneCreate(SceneBase):
    """Scene creation model."""

    image_id: uuid.UUID
    monitoring_aoi_id: uuid.UUID


class SceneUpdate(SQLModel):
    """Scene update model with optional fields."""

    file_path: str | None = Field(default=None, max_length=1000)
    geometry: str | None = None
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)
    processed: bool | None = None


class ScenePublic(SceneBase):
    """Scene public API response model."""

    id: uuid.UUID
    image_id: uuid.UUID
    monitoring_aoi_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ScenesPublic(SQLModel):
    """Paginated scenes list response model."""

    data: list[ScenePublic]
    count: int
