"""SceneImage association model for many-to-many Scene-Image relationship."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlmodel import Column, Field, SQLModel


class SceneImage(SQLModel, table=True):
    """Association table linking scenes to images.

    This enables a many-to-many relationship between Scene and Image,
    allowing a scene to be composed of multiple images (mosaicked from
    the same satellite pass) and an image to be used in multiple scenes
    (for different AOIs).
    """

    __tablename__ = "scene_images"

    scene_id: uuid.UUID = Field(
        foreign_key="scenes.id",
        primary_key=True,
        ondelete="CASCADE",
    )
    image_id: uuid.UUID = Field(
        foreign_key="images.id",
        primary_key=True,
        ondelete="CASCADE",
    )

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
