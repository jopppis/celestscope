"""Interpretation data models for LLM analysis of scenes."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.monitoring import MonitoringAOI
    from skyglass_backend.models.notification import Notification
    from skyglass_backend.models.scene import Scene


class Interpretation(SQLModel, table=True):
    """Interpretation database table model.

    An interpretation represents the LLM's analysis of a scene image.
    It contains the natural language interpretation, confidence score,
    and whether an alert should be triggered based on the monitoring definition.
    """

    __tablename__ = "interpretations"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    scene_id: uuid.UUID = Field(
        foreign_key="scenes.id", index=True, ondelete="CASCADE", unique=True
    )
    monitoring_aoi_id: uuid.UUID = Field(
        foreign_key="monitoring_aois.id", index=True, ondelete="CASCADE"
    )

    # LLM interpretation results
    interpretation_text: str = Field(max_length=5000)

    # Whether this interpretation triggered an alert
    alert_triggered: bool = Field(default=False, index=True)

    # Confidence score from the LLM (0.0 to 1.0)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)

    # LLM metadata
    model_name: str | None = Field(default=None, max_length=100)
    prompt_version: str | None = Field(default=None, max_length=50)

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Relationships
    scene: "Scene" = Relationship(back_populates="interpretation")
    monitoring_aoi: "MonitoringAOI" = Relationship(back_populates="interpretations")
    notification: "Notification | None" = Relationship(
        back_populates="interpretation", cascade_delete=True, sa_relationship_kwargs={"uselist": False}
    )


class InterpretationBase(SQLModel):
    """Base interpretation model with common fields."""

    interpretation_text: str = Field(max_length=5000)
    alert_triggered: bool = False
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    model_name: str | None = Field(default=None, max_length=100)
    prompt_version: str | None = Field(default=None, max_length=50)


class InterpretationCreate(InterpretationBase):
    """Interpretation creation model."""

    scene_id: uuid.UUID
    monitoring_aoi_id: uuid.UUID


class InterpretationUpdate(SQLModel):
    """Interpretation update model with optional fields."""

    interpretation_text: str | None = Field(default=None, max_length=5000)
    alert_triggered: bool | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    model_name: str | None = Field(default=None, max_length=100)
    prompt_version: str | None = Field(default=None, max_length=50)


class InterpretationPublic(InterpretationBase):
    """Interpretation public API response model."""

    id: uuid.UUID
    scene_id: uuid.UUID
    monitoring_aoi_id: uuid.UUID
    created_at: datetime


class InterpretationsPublic(SQLModel):
    """Paginated interpretations list response model."""

    data: list[InterpretationPublic]
    count: int
