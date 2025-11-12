"""Notification data models for email alerts."""

import uuid
from datetime import UTC, datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.interpretation import Interpretation
    from skyglass_backend.models.monitoring import Monitoring
    from skyglass_backend.models.user import User


class DeliveryStatus(str, Enum):
    """Notification delivery status."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    BOUNCED = "bounced"


class Notification(SQLModel, table=True):
    """Notification database table model.

    A notification represents an email alert sent to a user based on an interpretation
    that triggered an alert condition.
    """

    __tablename__ = "notifications"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    monitoring_id: uuid.UUID = Field(
        foreign_key="monitorings.id", index=True, ondelete="CASCADE"
    )
    interpretation_id: uuid.UUID = Field(
        foreign_key="interpretations.id", index=True, ondelete="CASCADE", unique=True
    )

    # Email details
    email_subject: str = Field(max_length=500)
    email_body: str = Field(max_length=10000)

    # Delivery tracking
    delivery_status: DeliveryStatus = Field(default=DeliveryStatus.PENDING, index=True)
    sent_at: datetime | None = None
    failed_at: datetime | None = None
    failure_reason: str | None = Field(default=None, max_length=1000)

    # External email service tracking
    external_id: str | None = Field(
        default=None, max_length=255
    )  # ID from Resend or other email service

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Relationships
    user: "User" = Relationship(back_populates="notifications")
    monitoring: "Monitoring" = Relationship(back_populates="notifications")
    interpretation: "Interpretation" = Relationship(back_populates="notification")


class NotificationBase(SQLModel):
    """Base notification model with common fields."""

    email_subject: str = Field(max_length=500)
    email_body: str = Field(max_length=10000)
    delivery_status: DeliveryStatus = DeliveryStatus.PENDING


class NotificationCreate(NotificationBase):
    """Notification creation model."""

    user_id: uuid.UUID
    monitoring_id: uuid.UUID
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
    user_id: uuid.UUID
    monitoring_id: uuid.UUID
    interpretation_id: uuid.UUID
    sent_at: datetime | None
    failed_at: datetime | None
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class NotificationsPublic(SQLModel):
    """Paginated notifications list response model."""

    data: list[NotificationPublic]
    count: int
