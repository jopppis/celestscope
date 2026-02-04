"""Data export tracking models for GDPR audit trail."""

import enum
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from celestscope_backend.models.user import User


class ExportType(str, enum.Enum):
    """Types of data exports."""

    USER_FULL = "USER_FULL"
    MONITORING = "MONITORING"


class DataExport(SQLModel, table=True):
    """Data export tracking table for GDPR compliance audit trail.

    Tracks when users request their data exports for compliance purposes.
    """

    __tablename__ = "data_exports"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    export_type: ExportType = Field(index=True)
    monitoring_id: uuid.UUID | None = Field(default=None, index=True)

    monitorings_count: int = Field(default=0)
    aois_count: int = Field(default=0)
    scenes_count: int = Field(default=0)
    interpretations_count: int = Field(default=0)
    notifications_count: int = Field(default=0)

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    user: "User" = Relationship(back_populates="data_exports")


class DataExportPublic(SQLModel):
    """Data export public API response model."""

    id: uuid.UUID
    user_id: uuid.UUID
    export_type: ExportType
    monitoring_id: uuid.UUID | None
    monitorings_count: int
    aois_count: int
    scenes_count: int
    interpretations_count: int
    notifications_count: int
    created_at: datetime


class DataExportsPublic(SQLModel):
    """Paginated data exports list response model."""

    data: list[DataExportPublic]
    count: int
