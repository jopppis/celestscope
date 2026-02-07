"""Interpretation data models for LLM analysis of scenes."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, DateTime, Index
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from celestscope_backend.models.llm_usage import LLMUsage
    from celestscope_backend.models.notification import Notification
    from celestscope_backend.models.scene import Scene


class Interpretation(SQLModel, table=True):
    """Interpretation database table model.

    An interpretation represents the LLM's analysis of a scene image related
    to the monitoring definition.
    """

    __tablename__ = "interpretations"
    __table_args__ = (Index("ix_interpretations_created_at", "created_at"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    scene_id: uuid.UUID = Field(
        foreign_key="scenes.id", index=True, ondelete="CASCADE", unique=True
    )

    model_name: str | None = Field(default=None, max_length=100, nullable=True)
    prompt_version: str | None = Field(default=None, max_length=50, nullable=True)

    interpretation_text: str = Field(max_length=5000)

    alert_triggered: bool = Field(default=False, index=True)
    is_image_notification: bool = Field(default=False, index=True)

    confidence: float | None = Field(default=None, ge=0.0, le=1.0)

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    scene: "Scene" = Relationship(back_populates="interpretation")
    notification: Optional["Notification"] = Relationship(
        back_populates="interpretation",
        cascade_delete=True,
    )
    llm_usage: Optional["LLMUsage"] = Relationship(
        back_populates="interpretation",
    )


class InterpretationBase(SQLModel):
    """Base interpretation model with common fields."""

    interpretation_text: str = Field(max_length=5000)
    model_name: str | None = Field(default=None, max_length=100)
    prompt_version: str | None = Field(default=None, max_length=50)
    alert_triggered: bool = False
    is_image_notification: bool = False
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class InterpretationCreate(InterpretationBase):
    """Interpretation creation model."""

    scene_id: uuid.UUID


class InterpretationUpdate(SQLModel):
    """Interpretation update model with optional fields."""

    interpretation_text: str | None = Field(default=None, max_length=5000)
    model_name: str | None = Field(default=None, max_length=100)
    prompt_version: str | None = Field(default=None, max_length=50)
    alert_triggered: bool | None = None
    is_image_notification: bool | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class InterpretationPublic(InterpretationBase):
    """Interpretation public API response model."""

    id: uuid.UUID
    scene_id: uuid.UUID
    created_at: datetime


class InterpretationsPublic(SQLModel):
    """Paginated interpretations list response model."""

    data: list[InterpretationPublic]
    count: int
