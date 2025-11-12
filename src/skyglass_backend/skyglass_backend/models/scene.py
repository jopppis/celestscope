"""Scene data models for processed satellite imagery."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.image import Image
    from skyglass_backend.models.monitoring import MonitoringAOI


class Scene(SQLModel, table=True):
    """Scene database table model.

    A scene represents a processed/clipped satellite image for a specific monitoring AOI.
    It is created when an Image intersects with a monitoring AOI and has been
    preprocessed (cloud masking, clipping to AOI bounds).
    """

    __tablename__ = "scenes"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    image_id: uuid.UUID = Field(foreign_key="images.id", index=True, ondelete="CASCADE")
    monitoring_aoi_id: uuid.UUID = Field(
        foreign_key="monitoring_aois.id", index=True, ondelete="CASCADE"
    )

    # Storage location in S3/object storage
    file_path: str = Field(max_length=1000)

    # Optional cloud cover percentage for this specific clipped scene
    # (may differ from the full image cloud cover)
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)

    # Data coverage percentage - how much of the AOI is covered by valid data
    # (not masked out due to clouds, snow, or missing data)
    data_coverage: float = Field(ge=0.0, le=100.0)

    # Processing status - has this scene been interpreted by LLM?
    processed: bool = Field(default=False, index=True)

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Relationships
    image: "Image" = Relationship(back_populates="scenes")
    monitoring_aoi: "MonitoringAOI" = Relationship(back_populates="scenes")


class SceneBase(SQLModel):
    """Base scene model with common fields."""

    file_path: str = Field(max_length=1000)
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    data_coverage: float = Field(ge=0.0, le=100.0)
    processed: bool = False


class SceneCreate(SceneBase):
    """Scene creation model."""

    image_id: uuid.UUID
    monitoring_aoi_id: uuid.UUID


class SceneUpdate(SQLModel):
    """Scene update model with optional fields."""

    file_path: str | None = Field(default=None, max_length=1000)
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
