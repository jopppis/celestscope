"""Image data models for satellite imagery."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from geoalchemy2 import Geometry, WKBElement
from geoalchemy2.shape import to_shape
from pydantic import field_validator
from shapely.geometry import Polygon
from sqlalchemy import DateTime
from sqlmodel import Column, Field, Relationship, SQLModel

from celestscope_backend.models.scene_image import SceneImage

if TYPE_CHECKING:
    from celestscope_backend.models.scene import Scene


class Image(SQLModel, table=True):
    """Image database table model.

    This model stores metadata for satellite images that have been ingested
    from a STAC API.

    The metadata includes satellite-specific fields that might be NULL for
    certain products.
    """

    __tablename__ = "images"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Satellite product identifier from the image provider
    product_id: str = Field(unique=True, index=True, max_length=255)

    acquisition_datetime: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True)
    )

    geometry: str = Field(
        sa_column=Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)
    )

    url: str = Field(max_length=1000)

    stored: bool = Field(default=False)

    processed: bool = Field(default=False, index=True)

    # processing software version, e.g. processing baseline for Sentinel-2
    processing_version: str | None = Field(default=None, max_length=50)

    relative_orbit_number: int | None = Field(default=None)

    satellite_platform: str | None = Field(default=None, max_length=50)

    instrument: str | None = Field(default=None, max_length=50)

    tile_id: str | None = Field(default=None, max_length=10, index=True)

    # ID of the datatake (e.g. Sentinel-2 datatake ID which contains multiple
    # images that can be mosaicked together)
    datatake_id: str | None = Field(default=None, max_length=255, index=True)

    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)

    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)

    snow_cover: float | None = Field(default=None, ge=0.0, le=100.0)

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationships
    scenes: list["Scene"] = Relationship(
        back_populates="images",
        link_model=SceneImage,
        sa_relationship_kwargs={"passive_deletes": True},
    )

    @property
    def geometry_shape(self) -> Polygon:
        """Get shapely geometry from the geometry."""
        # Alembic does not work properly if we type the geometry as WKBElement
        # so keep the type hint as str but what geoalchemy actually returns is a
        # WKBElement
        return cast(Polygon, to_shape(cast(WKBElement, self.geometry)))


class ImageBase(SQLModel):
    """Base image model with common fields."""

    product_id: str = Field(max_length=255)
    acquisition_datetime: datetime
    geometry: str
    url: str = Field(max_length=1000)
    stored: bool = False
    processed: bool = False
    processing_version: str | None = Field(default=None, max_length=50)
    relative_orbit_number: int | None = None
    satellite_platform: str | None = Field(default=None, max_length=50)
    instrument: str | None = Field(default=None, max_length=50)
    tile_id: str | None = Field(default=None, max_length=10)
    datatake_id: str | None = Field(default=None, max_length=255)
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)
    cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    snow_cover: float | None = Field(default=None, ge=0.0, le=100.0)

    @property
    def geometry_shape(self) -> Polygon:
        """Get shapely geometry from the geometry."""
        # Alembic does not work properly if we type the geometry as WKBElement
        # so keep the type hint as str but what geoalchemy actually returns is a
        # WKBElement
        return cast(Polygon, to_shape(cast(WKBElement, self.geometry)))


class ImageCreate(ImageBase):
    """Image creation model."""


class ImageUpdate(SQLModel):
    """Image update model with optional fields."""

    stored: bool | None = None
    processed: bool | None = None
    url: str | None = Field(default=None, max_length=1000)


class ImagePublic(ImageBase):
    """Image public API response model."""

    id: uuid.UUID
    geometry: str
    created_at: datetime
    updated_at: datetime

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


class ImagesPublic(SQLModel):
    """Paginated images list response model."""

    data: list[ImagePublic]
    count: int
