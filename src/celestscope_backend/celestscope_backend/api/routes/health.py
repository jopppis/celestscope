"""Health check and status endpoints."""

import datetime
import os

import boto3
import httpx
from botocore.exceptions import ClientError, EndpointConnectionError
from fastapi import APIRouter, HTTPException, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    CollectorRegistry,
    generate_latest,
    multiprocess,
)
from sqlmodel import Session, text

from celestscope_backend import __version__
from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.db.engine import get_engine
from celestscope_backend.models.health import (
    DBHealthResponse,
    HealthCheckResponse,
    SchedulerHealthResponse,
    StorageHealthResponse,
    SystemStatusResponse,
)

logger = get_logger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


app_start_time = datetime.datetime.now(datetime.UTC)


@router.get("/")
async def health_check(
    request: Request,
) -> HealthCheckResponse:
    """Comprehensive health check for all system components.

    Returns:
        Health status for database, storage, and scheduler.
    """
    db_status = "healthy"
    storage_status = "healthy"
    scheduler_status = "healthy"

    try:
        _check_database()
    except Exception as e:
        logger.warning("database health check failed", error=str(e))
        db_status = "unhealthy"

    try:
        _check_storage()
    except Exception as e:
        logger.warning("storage health check failed", error=str(e))
        storage_status = "unhealthy"

    try:
        await _check_scheduler_http()
    except Exception as e:
        logger.warning("scheduler health check failed", error=str(e))
        scheduler_status = "unhealthy"

    overall_status = "healthy"
    if db_status == "unhealthy" or storage_status == "unhealthy":
        overall_status = "unhealthy"
    elif scheduler_status == "unhealthy":
        overall_status = "degraded"

    return HealthCheckResponse(
        status=overall_status,
        database=db_status,
        storage=storage_status,
        scheduler=scheduler_status,
    )


@router.get("/db")
async def health_check_db() -> DBHealthResponse:
    """Check database connectivity and status.

    Returns:
        Database connection status and PostGIS version.

    Raises:
        HTTPException: If database check fails.
    """
    try:
        postgis_version = _check_database()
        return DBHealthResponse(
            status="healthy",
            connection="connected",
            postgis_version=postgis_version,
        )
    except Exception as e:
        logger.exception("database health check failed")
        raise HTTPException(status_code=503, detail=f"Database unhealthy: {e!s}") from e


@router.get("/storage")
async def health_check_storage() -> StorageHealthResponse:
    """Check S3 storage connectivity.

    Returns:
        Storage connection status and bucket accessibility.

    Raises:
        HTTPException: If storage check fails.
    """
    try:
        bucket_accessible = _check_storage()
        return StorageHealthResponse(
            status="healthy",
            connection="connected",
            bucket_accessible=bucket_accessible,
        )
    except Exception as e:
        logger.exception("storage health check failed")
        raise HTTPException(status_code=503, detail=f"Storage unhealthy: {e!s}") from e


@router.get("/scheduler")
async def health_check_scheduler() -> SchedulerHealthResponse:
    """Check background job scheduler status.

    Calls the scheduler worker's health endpoint via HTTP.

    Returns:
        Scheduler status and job count.

    Raises:
        HTTPException: If scheduler check fails.
    """
    try:
        return await _check_scheduler_http()
    except Exception as e:
        logger.exception("scheduler health check failed")
        raise HTTPException(
            status_code=503, detail=f"Scheduler unhealthy: {e!s}"
        ) from e


def _check_database() -> str | None:
    """Check database connectivity and get PostGIS version.

    Returns:
        PostGIS version string if available.

    Raises:
        Exception: If database connection fails.
    """
    with Session(get_engine()) as session:
        result = session.exec(text("SELECT PostGIS_Version()")).first()  # type: ignore[call-overload]
        return result[0] if result else None


def _check_storage() -> bool:
    """Check S3 storage connectivity and bucket accessibility.

    Returns:
        True if bucket is accessible.

    Raises:
        Exception: If storage connection fails.
    """
    if not settings.STORAGE_S3_ACCESS_KEY or not settings.STORAGE_S3_SECRET_KEY:
        raise ValueError("S3 credentials not configured")

    s3_client = boto3.client(
        "s3",
        endpoint_url=settings.STORAGE_S3_ENDPOINT,
        aws_access_key_id=settings.STORAGE_S3_ACCESS_KEY,
        aws_secret_access_key=settings.STORAGE_S3_SECRET_KEY,
    )

    try:
        s3_client.head_bucket(Bucket=settings.STORAGE_S3_BUCKET)
    except (ClientError, EndpointConnectionError):
        logger.exception("failed to access S3 bucket")
        return False
    else:
        return True


async def _check_scheduler_http() -> SchedulerHealthResponse:
    """Check scheduler status via HTTP call to scheduler worker.

    Returns:
        SchedulerHealthResponse from the scheduler worker.

    Raises:
        Exception: If scheduler worker is not available.
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{settings.SCHEDULER_URL}/health",
            timeout=5.0,
        )
        response.raise_for_status()
        data = response.json()
        return SchedulerHealthResponse(
            status=data["status"],
            running=data["running"],
            jobs_count=data["jobs_count"],
        )


@router.get("/status")
async def system_status() -> SystemStatusResponse:
    """Get system status information.

    Returns:
        System version, environment, uptime, and API prefix.
    """
    uptime = (datetime.datetime.now(datetime.UTC) - app_start_time).total_seconds()

    return SystemStatusResponse(
        version=__version__,  # type: ignore[arg-type]
        environment=settings.ENVIRONMENT,
        uptime_seconds=uptime,
        api_prefix=settings.API_V1_STR,
    )


@router.get("/metrics")
async def metrics() -> Response:
    """Expose Prometheus metrics for scraping.

    Returns:
        Prometheus-format metrics as plain text.
    """
    if "PROMETHEUS_MULTIPROC_DIR" in os.environ:
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)  # type: ignore[no-untyped-call]
    else:
        registry = REGISTRY

    return Response(
        content=generate_latest(registry),
        media_type=CONTENT_TYPE_LATEST,
    )
