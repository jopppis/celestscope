"""Audit logging service for security event tracking."""

import uuid

from fastapi import Request
from sqlmodel import Session

from celestscope_backend.core.logging import get_logger
from celestscope_backend.models.audit_log import AuditEventType, AuditLog, AuditOutcome

logger = get_logger(__name__)


class AuditService:
    """Service for logging security-related audit events."""

    @staticmethod
    def get_client_ip(request: Request | None) -> str | None:
        """Extract client IP address from request.

        Handles X-Forwarded-For header for proxied requests.
        """
        if request is None:
            return None

        # Check for forwarded header (when behind proxy)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            # Take the first IP in the chain (original client)
            return forwarded.split(",")[0].strip()

        # Fall back to direct client IP
        if request.client:
            return request.client.host

        return None

    @staticmethod
    def get_user_agent(request: Request | None) -> str | None:
        """Extract user agent from request headers."""
        if request is None:
            return None
        return request.headers.get("User-Agent")

    @classmethod
    def log_event(
        cls,
        session: Session,
        event_type: AuditEventType,
        outcome: AuditOutcome,
        request: Request | None = None,
        user_id: uuid.UUID | None = None,
        details: str | None = None,
    ) -> AuditLog:
        """Log a security audit event.

        Args:
            session: Database session for persisting the log.
            event_type: Type of security event being logged.
            outcome: Whether the event was successful or failed.
            request: Optional FastAPI request to extract IP and user agent from.
            user_id: Optional user ID associated with the event.
            details: Optional additional context about the event.

        Returns:
            The created AuditLog record.
        """
        audit_log = AuditLog(
            event_type=event_type,
            outcome=outcome,
            ip_address=cls.get_client_ip(request),
            user_agent=cls.get_user_agent(request),
            user_id=user_id,
            details=details,
        )

        session.add(audit_log)
        session.commit()
        session.refresh(audit_log)

        logger.info(
            "audit log created",
            event_type=event_type.value,
            outcome=outcome.value,
            user_id=str(user_id) if user_id else None,
        )

        return audit_log
