"""Notification data models for email alerts."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime, Index
from sqlmodel import Field, Relationship, SQLModel

from skyglass_backend.models.interpretation import InterpretationPublic
from skyglass_backend.utils.email import DeliveryStatus

if TYPE_CHECKING:
    from skyglass_backend.models.interpretation import Interpretation


class Notification(SQLModel, table=True):
    """Notification database table model.

    A notification represents alert sent to a user via email or other means
    based on an interpretation that triggered an alert condition.
    """

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_created_at", "created_at"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    interpretation_id: uuid.UUID = Field(
        foreign_key="interpretations.id", index=True, ondelete="CASCADE"
    )

    delivery_status: DeliveryStatus = Field(default=DeliveryStatus.PENDING, index=True)
    sent_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    failed_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    failure_reason: str | None = Field(default=None, max_length=1000)
    read_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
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
    interpretation: "Interpretation" = Relationship(back_populates="notification")


class NotificationBase(SQLModel):
    """Base notification model with common fields."""

    delivery_status: DeliveryStatus = DeliveryStatus.PENDING


class NotificationCreate(NotificationBase):
    """Notification creation model."""

    interpretation_id: uuid.UUID


class NotificationUpdate(SQLModel):
    """Notification update model with optional fields."""

    delivery_status: DeliveryStatus | None = None
    sent_at: datetime | None = None
    failed_at: datetime | None = None
    failure_reason: str | None = Field(default=None, max_length=1000)
    external_id: str | None = Field(default=None, max_length=255)


class NotificationPublic(NotificationBase):
    """Notification public API response model."""

    id: uuid.UUID
    interpretation_id: uuid.UUID
    sent_at: datetime | None
    failed_at: datetime | None
    failure_reason: str | None
    read_at: datetime | None
    created_at: datetime
    updated_at: datetime


class NotificationPublicWithRelations(NotificationPublic):
    """Notification public API response model with related data."""

    interpretation: InterpretationPublic | None = None


class NotificationsPublic(SQLModel):
    """Paginated notifications list response model."""

    data: list[NotificationPublic]
    count: int


class NotificationsPublicWithRelations(SQLModel):
    """Paginated notifications list response model with related data."""

    data: list[NotificationPublicWithRelations]
    count: int
