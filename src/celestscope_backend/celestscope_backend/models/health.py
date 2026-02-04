"""Health check response models."""

from pydantic import BaseModel


class HealthCheckResponse(BaseModel):
    """Health check response model."""

    status: str
    database: str
    storage: str
    scheduler: str


class DBHealthResponse(BaseModel):
    """Database health check response."""

    status: str
    connection: str
    postgis_version: str | None = None


class StorageHealthResponse(BaseModel):
    """Storage health check response."""

    status: str
    connection: str
    bucket_accessible: bool


class SchedulerHealthResponse(BaseModel):
    """Scheduler health check response."""

    status: str
    running: bool
    jobs_count: int


class SystemStatusResponse(BaseModel):
    """System status response."""

    version: str
    environment: str
    uptime_seconds: float
    api_prefix: str
