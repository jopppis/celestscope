"""Admin-specific data models for system management endpoints."""

from datetime import UTC, datetime

from sqlalchemy import Column, DateTime
from sqlmodel import Field, SQLModel


class SystemSettings(SQLModel, table=True):
    """System-wide settings stored in database."""

    __tablename__ = "system_settings"

    id: int = Field(default=1, primary_key=True)
    registration_enabled: bool = Field(default=True)
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(
            DateTime(timezone=True),
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
            nullable=False,
        ),
    )


class SystemSettingsPublic(SQLModel):
    """Public view of system settings."""

    registration_enabled: bool
    updated_at: datetime


class SystemSettingsUpdate(SQLModel):
    """Update model for system settings."""

    registration_enabled: bool | None = None


class SystemStats(SQLModel):
    """System-wide statistics response model."""

    total_users: int
    total_monitorings: int
    active_monitorings: int
    total_scenes: int
    processed_scenes: int
    unprocessed_scenes: int
    total_interpretations: int
    total_alerts: int
    total_notifications: int
    total_images: int


class SchedulerJob(SQLModel):
    """Scheduler job information response model."""

    id: str
    name: str
    next_run_time: str | None
    trigger: str


class SchedulerJobsPublic(SQLModel):
    """List of scheduler jobs response model."""

    data: list[SchedulerJob]
    count: int
