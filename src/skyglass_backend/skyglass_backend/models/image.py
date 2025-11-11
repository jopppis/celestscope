"""Image data models for satellite imagery."""

import uuid
from datetime import UTC, datetime

from geoalchemy2 import Geometry
from sqlmodel import Column, Field, SQLModel


class Image(SQLModel, table=True):
    """Image database table model for Sentinel-2 satellite imagery.

    This model stores metadata for satellite images fetched from the Sentinel-2 STAC API.
    Images represent raw satellite products before they are clipped and processed into scenes.
    """

    __tablename__ = "images"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Sentinel-2 product identifier (unique across all Sentinel-2 data)
    product_id: str = Field(unique=True, index=True, max_length=255)

    # Image acquisition timestamp
    acquisition_date: datetime = Field(index=True)

    # Cloud cover percentage (0-100)
    cloud_cover: float = Field(ge=0.0, le=100.0, index=True)

    # Snow cover percentage (0-100)
    snow_cover: float | None = Field(default=None, ge=0.0, le=100.0, index=True)

    # Geographic bounds of the image as PostGIS geometry (typically POLYGON)
    geometry: str = Field(
        sa_column=Column(Geometry(geometry_type="GEOMETRY", srid=4326), nullable=False)
    )

    # URL to download the image data from STAC API
    download_url: str = Field(max_length=1000)

    # Whether the image has been downloaded to storage
    downloaded: bool = Field(default=False, index=True)

    # Whether the image has been processed into scenes
    processed: bool = Field(default=False, index=True)

    # Sentinel-2 specific metadata fields
    # Processing baseline (e.g., "04.00", "05.09")
    processing_baseline: str | None = Field(default=None, max_length=50)

    # Relative orbit number (1-143 for Sentinel-2)
    relative_orbit_number: int | None = Field(default=None)

    # Satellite platform (e.g., "sentinel-2a", "sentinel-2b")
    satellite_platform: str | None = Field(default=None, max_length=50)

    # Instrument name (should be "MSI" for Sentinel-2)
    instrument: str | None = Field(default=None, max_length=50)

    # MGRS tile ID (e.g., "33UUP")
    tile_id: str | None = Field(default=None, max_length=10, index=True)

    # Data coverage percentage (0-100) - how much of the tile contains valid data
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)

    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# API models

class ImageBase(SQLModel):
    """Base image model with common fields."""

    product_id: str = Field(max_length=255)
    acquisition_date: datetime
    cloud_cover: float = Field(ge=0.0, le=100.0)
    snow_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    download_url: str = Field(max_length=1000)
    downloaded: bool = False
    processed: bool = False
    processing_baseline: str | None = Field(default=None, max_length=50)
    relative_orbit_number: int | None = None
    satellite_platform: str | None = Field(default=None, max_length=50)
    instrument: str | None = Field(default=None, max_length=50)
    tile_id: str | None = Field(default=None, max_length=10)
    data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)


class ImageCreate(ImageBase):
    """Image creation model."""

    geometry: str  # WKT or GeoJSON format


class ImageUpdate(SQLModel):
    """Image update model with optional fields."""

    downloaded: bool | None = None
    processed: bool | None = None
    download_url: str | None = Field(default=None, max_length=1000)


class ImagePublic(ImageBase):
    """Image public API response model."""

    id: uuid.UUID
    geometry: str  # Will be serialized as GeoJSON or WKT
    created_at: datetime


class ImagesPublic(SQLModel):
    """Paginated images list response model."""

    data: list[ImagePublic]
    count: int
