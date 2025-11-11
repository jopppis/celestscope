"""Notification data models for email notifications."""

import enum
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.monitoring import Monitoring
    from skyglass_backend.models.user import User


class DeliveryStatus(str, enum.Enum):
    """Notification delivery status enumeration."""

    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"
    BOUNCED = "BOUNCED"


class Notification(SQLModel, table=True):
    """Notification database table model.

    This model stores information about email notifications sent to users
    when their monitoring detects events in satellite imagery.
    """

    __tablename__ = "notifications"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    monitoring_id: uuid.UUID = Field(foreign_key="monitorings.id", index=True)

    # Interpretation relationship (nullable until interpretation model is implemented)
    interpretation_id: uuid.UUID | None = Field(
        default=None, foreign_key="interpretations.id", index=True
    )

    # Delivery tracking
    delivery_status: DeliveryStatus = Field(default=DeliveryStatus.PENDING, index=True)
    sent_at: datetime | None = Field(default=None, index=True)

    # Email content
    email_subject: str = Field(max_length=255)
    email_body: str = Field(max_length=10000)

    # Error tracking (for failed deliveries)
    error_message: str | None = Field(default=None, max_length=1000)

    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Relationships
    user: "User" = Relationship(back_populates="notifications")
    monitoring: "Monitoring" = Relationship(back_populates="notifications")


class NotificationBase(SQLModel):
    """Base notification model with common fields."""

    email_subject: str = Field(max_length=255)
    email_body: str = Field(max_length=10000)


class NotificationCreate(NotificationBase):
    """Notification creation model."""

    user_id: uuid.UUID
    monitoring_id: uuid.UUID
    interpretation_id: uuid.UUID | None = None


class NotificationUpdate(SQLModel):
    """Notification update model with optional fields."""

    delivery_status: DeliveryStatus | None = None
    sent_at: datetime | None = None
    error_message: str | None = Field(default=None, max_length=1000)


class NotificationPublic(NotificationBase):
    """Notification public API response model."""

    id: uuid.UUID
    user_id: uuid.UUID
    monitoring_id: uuid.UUID
    interpretation_id: uuid.UUID | None
    delivery_status: DeliveryStatus
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime


class NotificationsPublic(SQLModel):
    """Paginated notifications list response model."""

    data: list[NotificationPublic]
    count: int
