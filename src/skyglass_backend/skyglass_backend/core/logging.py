"""Logging configuration and utilities."""

import contextvars
import logging
import sys
from datetime import UTC, datetime
from typing import ClassVar

from skyglass_backend.core.config import settings

user_id_context: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "user_id", default=None
)


class UserContextFilter(logging.Filter):
    """Filter to add user ID to log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Add user ID to log record if available."""
        user_id = user_id_context.get()
        record.user_id = user_id if user_id else "-"
        return True


class TimestampFormatter(logging.Formatter):
    """Formatter that includes timestamps in ISO format with timezone."""

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:  # noqa: N802
        """Format time with timezone information."""
        dt = datetime.fromtimestamp(record.created, tz=UTC)
        tz_offset = dt.strftime("%z")
        tz_formatted = f"{tz_offset[:3]}:{tz_offset[3:]}" if tz_offset else "+00:00"
        return dt.strftime("%Y-%m-%d %H:%M:%S") + tz_formatted

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with conditional user_id."""
        user_id = getattr(record, "user_id", None)
        timestamp = self.formatTime(record)
        levelname = record.levelname.ljust(8)
        name = record.name
        message = record.getMessage()

        if user_id and user_id != "-":
            return f"{timestamp} [{levelname}] [{name}] [user_id={user_id}] {message}"
        return f"{timestamp} [{levelname}] [{name}] {message}"

    def __init__(self) -> None:
        """Initialize formatter with ISO timestamp format."""
        super().__init__()


class HealthCheckFilter(logging.Filter):
    """Filter to exclude health check endpoints from uvicorn.access logs."""

    NOISY_PATHS: ClassVar[set[str]] = {
        f"{settings.API_V1_STR}/utils/health-check/",
        f"{settings.API_V1_STR}/health/",
        f"{settings.API_V1_STR}/health/db",
        f"{settings.API_V1_STR}/health/storage",
        f"{settings.API_V1_STR}/health/scheduler",
    }

    def filter(self, record: logging.LogRecord) -> bool:
        """Filter out health check endpoint logs."""
        message = record.getMessage()
        return all(path not in message for path in self.NOISY_PATHS)


def configure_logging() -> None:
    """Configure application-wide logging with timestamps and user context."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)

    formatter = TimestampFormatter()
    handler.setFormatter(formatter)

    handler.addFilter(UserContextFilter())

    root_logger.addHandler(handler)

    # Configure uvicorn loggers
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.setLevel(logging.INFO)
    uvicorn_logger.handlers = []
    uvicorn_logger.addHandler(handler)

    # Configure uvicorn.access with health check filter
    uvicorn_access_logger = logging.getLogger("uvicorn.access")
    uvicorn_access_logger.setLevel(logging.INFO)
    uvicorn_access_logger.handlers = []
    uvicorn_access_handler = logging.StreamHandler(sys.stdout)
    uvicorn_access_handler.setLevel(logging.INFO)
    uvicorn_access_handler.setFormatter(formatter)
    uvicorn_access_handler.addFilter(UserContextFilter())
    uvicorn_access_handler.addFilter(HealthCheckFilter())
    uvicorn_access_logger.addHandler(uvicorn_access_handler)

    uvicorn_error_logger = logging.getLogger("uvicorn.error")
    uvicorn_error_logger.setLevel(logging.INFO)
    uvicorn_error_logger.handlers = []
    uvicorn_error_logger.addHandler(handler)

    fastapi_logger = logging.getLogger("fastapi")
    fastapi_logger.setLevel(logging.INFO)
    fastapi_logger.handlers = []
    fastapi_logger.addHandler(handler)


def set_user_id(user_id: str | None) -> None:
    """Set user ID in context for logging."""
    user_id_context.set(user_id)


def get_user_id() -> str | None:
    """Get current user ID from context."""
    return user_id_context.get()
