"""Refresh token model for secure long-lived authentication sessions."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlmodel import Column, Field, SQLModel


class RefreshToken(SQLModel, table=True):
    """Refresh token model for long-lived authentication sessions."""

    __tablename__ = "refresh_tokens"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    token_hash: str = Field(index=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")

    # Token Family Support for Reuse Detection
    family_id: uuid.UUID = Field(default_factory=uuid.uuid4, index=True)
    parent_token_id: uuid.UUID | None = Field(
        default=None,
        foreign_key="refresh_tokens.id",
        nullable=True,
        ondelete="SET NULL",
    )

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )
    expires_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    # Status
    revoked_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    used_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )

    @property
    def is_valid(self) -> bool:
        """Check if token is valid (not expired, not revoked, not used)."""
        now = datetime.now(UTC)
        return (
            self.expires_at > now and self.revoked_at is None and self.used_at is None
        )
