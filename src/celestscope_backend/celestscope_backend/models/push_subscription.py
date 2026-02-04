"""Push Subscription data models."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from celestscope_backend.models.user import User


class PushSubscriptionBase(SQLModel):
    """Base Push Subscription model."""

    endpoint: str = Field(max_length=1000)
    p256dh: str = Field(max_length=255)
    auth: str = Field(max_length=255)
    user_agent: str | None = Field(default=None, max_length=500)


class PushSubscriptionCreate(PushSubscriptionBase):
    """Push Subscription creation model."""


class PushSubscriptionPublic(PushSubscriptionBase):
    """Push Subscription public model."""

    id: uuid.UUID
    created_at: datetime


class PushSubscription(PushSubscriptionBase, table=True):
    """Push Subscription database table model."""

    __tablename__ = "push_subscriptions"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationships
    user: "User" = Relationship(back_populates="push_subscriptions")
