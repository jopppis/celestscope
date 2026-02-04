"""Logging configuration and utilities using structlog."""

import logging
import sys
import uuid
from collections.abc import MutableMapping
from typing import Any, ClassVar

import structlog
from structlog.types import Processor

from celestscope_backend.core.config import settings


def add_service_info(
    logger: structlog.types.WrappedLogger,
    method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """Add service name to log event."""
    event_dict["service"] = settings.SERVICE_NAME
    return event_dict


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
        """Filter out health check endpoint logs.

        Checks the 'path' attribute on the record if available (set by custom
        access log config), otherwise falls back to message inspection.
        """
        # Primary check: use structured path attribute if available
        path = getattr(record, "path", None)
        if path is not None:
            return path not in self.NOISY_PATHS

        # Fallback: check if any noisy path is in the message
        message = record.getMessage()
        return all(path not in message for path in self.NOISY_PATHS)


def get_log_level() -> int:
    """Get the configured log level."""
    level: int = getattr(logging, settings.LOG_LEVEL)
    return level


def _get_shared_processors() -> list[Processor]:
    """Get processors shared between structlog and stdlib logging."""
    return [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
        add_service_info,
    ]


def configure_logging() -> None:
    """Configure application-wide logging with structlog."""
    log_level = get_log_level()
    use_json = settings.LOG_FORMAT == "json"

    # Processors for structlog loggers - ends with wrap_for_formatter
    # so ProcessorFormatter knows these logs are already processed
    structlog.configure(
        processors=[
            *_get_shared_processors(),
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Final rendering processor
    renderer: Processor = (
        structlog.processors.JSONRenderer()
        if use_json
        else structlog.dev.ConsoleRenderer(colors=True)
    )

    # ProcessorFormatter handles both structlog and stdlib logs:
    # - structlog logs: already processed, just render
    # - stdlib logs (uvicorn, etc.): apply foreign_pre_chain first
    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.format_exc_info,
            renderer,
        ],
        foreign_pre_chain=_get_shared_processors(),
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers = []
    root_logger.addHandler(handler)

    # Configure uvicorn loggers
    for logger_name in ["uvicorn", "uvicorn.error", "fastapi"]:
        logger = logging.getLogger(logger_name)
        logger.setLevel(log_level)
        logger.handlers = []
        logger.addHandler(handler)
        logger.propagate = False

    # Disable uvicorn.access logs - timing middleware provides better request logging
    uvicorn_access_logger = logging.getLogger("uvicorn.access")
    uvicorn_access_logger.handlers = []
    uvicorn_access_logger.propagate = False
    uvicorn_access_logger.disabled = True

    # Reduce APScheduler noise - only log warnings and errors
    # Job execution info is already covered by our job completion logs
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structlog logger instance."""
    logger: structlog.stdlib.BoundLogger = structlog.get_logger(name)
    return logger


def bind_context(**kwargs: str | None) -> None:
    """Bind context variables for logging.

    Uses structlog's built-in contextvars support. Pass None to clear a key.
    """
    # Filter out None values to clear them
    to_bind = {k: v for k, v in kwargs.items() if v is not None}
    to_unbind = [k for k, v in kwargs.items() if v is None]

    if to_bind:
        structlog.contextvars.bind_contextvars(**to_bind)
    if to_unbind:
        structlog.contextvars.unbind_contextvars(*to_unbind)


def clear_context() -> None:
    """Clear all context variables."""
    structlog.contextvars.clear_contextvars()


def generate_request_id() -> str:
    """Generate a new unique request ID."""
    return str(uuid.uuid4())[:12]
