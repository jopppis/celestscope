"""Notification data models for email alerts."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Optional

from pydantic import BaseModel
from pydantic import Field as PydanticField
from sqlalchemy import Column, DateTime, Index
from sqlmodel import Field, Relationship, SQLModel

from celestscope_backend.models.interpretation import InterpretationPublic
from celestscope_backend.models.scene import ScenePublicWithRelations
from celestscope_backend.utils.email import DeliveryStatus

if TYPE_CHECKING:
    from celestscope_backend.models.interpretation import Interpretation
    from celestscope_backend.models.scene import Scene


class Notification(SQLModel, table=True):
    """Notification database table model.

    A notification represents alert sent to a user via email or other means.
    All notifications link to a scene. AI notifications additionally link to
    an interpretation.
    """

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_created_at", "created_at"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys - scene_id is always set, interpretation_id only for AI notifications
    scene_id: uuid.UUID = Field(foreign_key="scenes.id", index=True, ondelete="CASCADE")
    interpretation_id: uuid.UUID | None = Field(
        default=None, foreign_key="interpretations.id", index=True, ondelete="CASCADE"
    )

    email_delivery_status: DeliveryStatus | None = Field(
        default=DeliveryStatus.PENDING, index=True, nullable=True
    )
    email_sent_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    email_failed_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    email_failure_reason: str | None = Field(default=None, max_length=1000)

    # Push Notification Status
    push_delivery_status: DeliveryStatus | None = Field(
        default=DeliveryStatus.PENDING, index=True, nullable=True
    )
    push_sent_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    push_failed_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    push_failure_reason: str | None = Field(default=None, max_length=1000)
    read_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    scheduled_send_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True, index=True),
    )

    external_id: str | None = Field(default=None, max_length=255)

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationships
    scene: "Scene" = Relationship(back_populates="notifications")
    interpretation: Optional["Interpretation"] = Relationship(
        back_populates="notification"
    )


class NotificationBase(SQLModel):
    """Base notification model with common fields."""

    email_delivery_status: DeliveryStatus | None = None
    push_delivery_status: DeliveryStatus | None = None


class NotificationCreate(NotificationBase):
    """Notification creation model."""

    scene_id: uuid.UUID
    interpretation_id: uuid.UUID | None = None


class NotificationUpdate(SQLModel):
    """Notification update model with optional fields."""

    email_delivery_status: DeliveryStatus | None = None
    email_sent_at: datetime | None = None
    email_failed_at: datetime | None = None
    email_failure_reason: str | None = Field(default=None, max_length=1000)
    push_delivery_status: DeliveryStatus | None = None
    push_sent_at: datetime | None = None
    push_failed_at: datetime | None = None
    push_failure_reason: str | None = Field(default=None, max_length=1000)
    external_id: str | None = Field(default=None, max_length=255)


class NotificationPublic(NotificationBase):
    """Notification public API response model."""

    id: uuid.UUID
    scene_id: uuid.UUID
    interpretation_id: uuid.UUID | None
    email_delivery_status: DeliveryStatus | None
    email_sent_at: datetime | None
    email_failed_at: datetime | None
    email_failure_reason: str | None
    push_delivery_status: DeliveryStatus | None
    push_sent_at: datetime | None
    push_failed_at: datetime | None
    push_failure_reason: str | None
    read_at: datetime | None
    scheduled_send_at: datetime | None
    created_at: datetime
    updated_at: datetime


class NotificationPublicWithRelations(NotificationPublic):
    """Notification public API response model with related data."""

    interpretation: InterpretationPublic | None = None
    scene: ScenePublicWithRelations | None = None


class NotificationsPublic(SQLModel):
    """Paginated notifications list response model."""

    data: list[NotificationPublic]
    count: int


class NotificationsPublicWithRelations(SQLModel):
    """Paginated notifications list response model with related data."""

    data: list[NotificationPublicWithRelations]
    count: int


class PushConfig(BaseModel):
    """Configuration for push notifications."""

    public_key: str | None = PydanticField(None, serialization_alias="publicKey")
