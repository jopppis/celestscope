"""Admin-specific data models for system management endpoints."""

from sqlmodel import SQLModel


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
