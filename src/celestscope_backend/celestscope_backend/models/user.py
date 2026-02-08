"""User data models."""

import enum
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import EmailStr
from sqlalchemy import Column, DateTime
from sqlmodel import Field, Relationship, SQLModel

from celestscope_backend.constants import MIN_PASSWORD_LENGTH

if TYPE_CHECKING:
    from celestscope_backend.models.export_audit import DataExport
    from celestscope_backend.models.llm_usage import LLMUsage
    from celestscope_backend.models.monitoring import Monitoring
    from celestscope_backend.models.push_subscription import PushSubscription


class UserRole(str, enum.Enum):
    """User role enumeration for access control."""

    FREE = "FREE"
    PRO = "PRO"
    ENTERPRISE = "ENTERPRISE"
    ADMIN = "ADMIN"


class EmailNotificationFrequency(str, enum.Enum):
    """Email notification frequency enumeration for user preferences."""

    IMMEDIATE = "IMMEDIATE"
    DAILY_DIGEST = "DAILY_DIGEST"
    WEEKLY_DIGEST = "WEEKLY_DIGEST"


# Shared properties
class UserBase(SQLModel):
    """Base user model."""

    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_verified: bool = False
    role: UserRole = Field(default=UserRole.FREE)
    full_name: str | None = Field(default=None, max_length=255)
    email_notifications_enabled: bool = Field(default=True)
    email_notification_frequency: EmailNotificationFrequency = Field(
        default=EmailNotificationFrequency.IMMEDIATE
    )
    push_notifications_enabled: bool = Field(default=True)
    debug_mode: bool = Field(default=False)


class UserCreate(UserBase):
    """User creation model with password validation."""

    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)


class UserRegister(SQLModel):
    """User self-registration model."""

    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)
    full_name: str | None = Field(default=None, max_length=255)
    altcha_payload: str | None = Field(default=None)  # CAPTCHA verification payload


class UserUpdate(UserBase):
    """User update model with optional fields."""

    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore[assignment]
    password: str | None = Field(
        default=None, min_length=MIN_PASSWORD_LENGTH, max_length=40
    )


class UserUpdateMe(SQLModel):
    """User self-update model with limited fields."""

    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    """Password change model with current password validation."""

    current_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)


class UserPreferencesUpdate(SQLModel):
    """User notification preferences update model."""

    email_notifications_enabled: bool | None = None
    push_notifications_enabled: bool | None = None
    email_notification_frequency: EmailNotificationFrequency | None = None
    debug_mode: bool | None = None


class User(UserBase, table=True):
    """User database table model."""

    __tablename__ = "users"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
    failed_login_attempts: int = Field(default=0)
    locked_until: datetime | None = Field(
        sa_column=Column(DateTime(timezone=True), nullable=True),
        default=None,
    )
    monitorings: list["Monitoring"] = Relationship(
        back_populates="user", cascade_delete=True
    )
    data_exports: list["DataExport"] = Relationship(
        back_populates="user", cascade_delete=True
    )
    push_subscriptions: list["PushSubscription"] = Relationship(
        back_populates="user", cascade_delete=True
    )
    llm_usage_records: list["LLMUsage"] = Relationship(
        back_populates="user", cascade_delete=True
    )

    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return self.role == UserRole.ADMIN


class UserPublic(UserBase):
    """User public API response model."""

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class UsersPublic(SQLModel):
    """Paginated users list response model."""

    data: list[UserPublic]
    count: int


class UserStats(SQLModel):
    """User statistics response model."""

    total_monitorings: int
    active_monitorings: int
    total_scenes: int
    total_alerts: int
    total_notifications: int


class MonitoringSummary(SQLModel):
    """Summary information for a single monitoring."""

    id: uuid.UUID
    name: str
    active: bool
    monitoring_type: str
    scene_count: int
    alert_count: int
    last_scene_date: datetime | None
    last_alert_date: datetime | None


class UserMonitoringsSummary(SQLModel):
    """Summary of all user monitorings."""

    data: list[MonitoringSummary]
    count: int
