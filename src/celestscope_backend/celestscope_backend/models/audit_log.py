"""Audit log models for security event tracking."""

import enum
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, DateTime, String, Text
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from celestscope_backend.models.user import User


class AuditEventType(str, enum.Enum):
    """Types of auditable security events."""

    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    PASSWORD_CHANGED = "PASSWORD_CHANGED"  # noqa: S105
    PASSWORD_RESET_REQUESTED = "PASSWORD_RESET_REQUESTED"  # noqa: S105
    EMAIL_VERIFIED = "EMAIL_VERIFIED"
    USER_REGISTERED = "USER_REGISTERED"
    TOKEN_REUSE_DETECTED = "TOKEN_REUSE_DETECTED"  # noqa: S105


class AuditOutcome(str, enum.Enum):
    """Outcome of an auditable event."""

    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"


class AuditLogBase(SQLModel):
    """Base audit log model with shared fields."""

    event_type: AuditEventType
    outcome: AuditOutcome
    ip_address: str | None = Field(default=None, max_length=45)  # IPv6 max length
    user_agent: str | None = Field(sa_column=Column(String(512), nullable=True))
    details: str | None = Field(sa_column=Column(Text, nullable=True))


class AuditLog(AuditLogBase, table=True):
    """Audit log database table model for tracking security events."""

    __tablename__ = "audit_logs"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
        default_factory=lambda: datetime.now(UTC),
    )
    user_id: uuid.UUID | None = Field(
        default=None,
        foreign_key="users.id",
        index=True,
        ondelete="SET NULL",
    )

    # Relationship to user (optional, for when user exists)
    user: Optional["User"] = Relationship()


class AuditLogPublic(AuditLogBase):
    """Public API response model for audit logs."""

    id: uuid.UUID
    created_at: datetime
    user_id: uuid.UUID | None


class AuditLogsPublic(SQLModel):
    """Paginated audit logs list response model."""

    data: list[AuditLogPublic]
    count: int
