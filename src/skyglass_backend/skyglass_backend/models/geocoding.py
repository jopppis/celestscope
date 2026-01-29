"""Geocoding response models."""

from pydantic import BaseModel


class GeocodingResult(BaseModel):
    """A single geocoding search result."""

    place_id: int | None = None
    lat: str
    lon: str
    display_name: str
    type: str | None = None
    importance: float | None = None
