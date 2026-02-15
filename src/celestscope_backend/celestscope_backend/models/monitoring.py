"""Monitoring data models."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import model_validator
from sqlalchemy import DateTime, Index
from sqlmodel import Column, Field, Relationship, SQLModel

from celestscope_backend.models.monitoring_aoi import MonitoringAOI, MonitoringAOIPublic
from celestscope_backend.models.monitoring_type import (
    MonitoringType,
    validate_monitoring_definition,
)
from celestscope_backend.models.user import EmailNotificationFrequency

if TYPE_CHECKING:
    from celestscope_backend.models.user import User


class MonitoringBase(SQLModel):
    """Base monitoring model."""

    name: str = Field(max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    monitoring_type: MonitoringType = Field(index=True)
    monitoring_definition: str | None = Field(default=None, max_length=2000)
    active: bool = Field(default=True)
    max_cloud_cover: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Maximum cloud cover percentage (0-100) to filter images",
    )
    min_data_coverage: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Minimum data coverage percentage (0-100) to filter images",
    )
    monitoring_start_time: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
        description="Earliest time to start monitoring",
    )
    monitoring_end_time: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
        description="End time after which monitoring will be inactivated",
    )
    email_notifications_enabled: bool | None = Field(
        default=None,
        description="Override user's global email notification setting. None means use global setting.",
    )
    email_notification_frequency: EmailNotificationFrequency | None = Field(
        default=None,
        description="Override user's global email notification frequency. None means use global setting.",
    )
    push_notifications_enabled: bool | None = Field(
        default=None,
        description="Override user's global push notification setting. None means use global setting.",
    )


class MonitoringCreate(MonitoringBase):
    """Monitoring creation model."""

    user_id: uuid.UUID

    @model_validator(mode="after")
    def validate_definition(self) -> "MonitoringCreate":
        """Validate that monitoring type and monitoring_definition are compatible."""
        validate_monitoring_definition(self.monitoring_type, self.monitoring_definition)
        return self


class MonitoringUpdate(SQLModel):
    """Monitoring update model with optional fields."""

    name: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    monitoring_type: str | None = Field(default=None, max_length=100)
    monitoring_definition: str | None = Field(default=None, max_length=2000)
    active: bool | None = None
    max_cloud_cover: float | None = Field(default=None, ge=0.0, le=100.0)
    min_data_coverage: float | None = Field(default=None, ge=0.0, le=100.0)
    monitoring_end_time: datetime | None = None
    email_notifications_enabled: bool | None = None
    push_notifications_enabled: bool | None = None
    email_notification_frequency: EmailNotificationFrequency | None = None

    @model_validator(mode="after")
    def validate_definition(self) -> "MonitoringUpdate":
        """Validate that monitoring type and monitoring_definition are compatible when provided."""
        if self.monitoring_type is None:
            return self

        try:
            monitoring_type = MonitoringType(self.monitoring_type)
        except ValueError:
            return self

        validate_monitoring_definition(
            monitoring_type, self.monitoring_definition, allow_none=True
        )
        return self


class Monitoring(MonitoringBase, table=True):
    """Monitoring database table model."""

    __tablename__ = "monitorings"
    __table_args__ = (
        Index("ix_monitorings_user_active_created", "user_id", "active", "created_at"),
        Index("ix_monitorings_created_at", "created_at"),
        Index("ix_monitorings_active", "active"),
    )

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
    user: "User" = Relationship(back_populates="monitorings")
    aois: list[MonitoringAOI] = Relationship(
        back_populates="monitoring",
        cascade_delete=True,
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    @property
    def monitoring_type_title(self) -> str:
        """Title to use for monitoring type."""
        return self.monitoring_type.value.replace("_", " ").title()

    @property
    def effective_email_notifications_enabled(self) -> bool:
        """Get effective email notifications enabled setting.

        Returns monitoring-specific setting if set, otherwise falls back to user's global setting.
        If user's global setting is disabled, returns False regardless of monitoring setting.

        Returns:
            True if email notifications should be enabled, False otherwise.
        """
        if not self.user.email_notifications_enabled:
            return False
        if self.email_notifications_enabled is not None:
            return self.email_notifications_enabled
        return self.user.email_notifications_enabled

    @property
    def effective_push_notifications_enabled(self) -> bool:
        """Get effective push notifications enabled setting.

        Returns monitoring-specific setting if set, otherwise falls back to user's global setting.
        If user's global setting is disabled, returns False regardless of monitoring setting.

        Returns:
            True if push notifications should be enabled, False otherwise.
        """
        if not self.user.push_notifications_enabled:
            return False
        if self.push_notifications_enabled is not None:
            return self.push_notifications_enabled
        return self.user.push_notifications_enabled

    @property
    def effective_email_notification_frequency(self) -> EmailNotificationFrequency:
        """Get effective email notification frequency setting.

        Returns monitoring-specific setting if set, otherwise falls back to user's global setting.

        Returns:
            EmailNotificationFrequency to use for this monitoring.
        """
        if self.email_notification_frequency is not None:
            return self.email_notification_frequency
        return self.user.email_notification_frequency


class MonitoringPublic(MonitoringBase):
    """Monitoring public API response model."""

    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    effective_email_notifications_enabled: bool
    effective_push_notifications_enabled: bool
    effective_email_notification_frequency: EmailNotificationFrequency


class MonitoringPublicWithRelations(MonitoringPublic):
    """Monitoring public API response model with related data."""

    aois: list[MonitoringAOIPublic]


class MonitoringsPublic(SQLModel):
    """Paginated monitorings list response model."""

    data: list[MonitoringPublic]
    count: int


class MonitoringsPublicWithAOIs(SQLModel):
    """Paginated monitorings list response model with AOIs."""

    data: list[MonitoringPublicWithRelations]
    count: int
