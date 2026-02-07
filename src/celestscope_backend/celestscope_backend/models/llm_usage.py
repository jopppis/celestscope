"""LLM Usage tracking data models."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, DateTime, Index
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from celestscope_backend.models.interpretation import Interpretation
    from celestscope_backend.models.user import User


class LLMUsage(SQLModel, table=True):
    """Tracks individual LLM API calls for usage monitoring.

    Each record represents a single LLM API call with token usage.
    """

    __tablename__ = "llm_usage"
    __table_args__ = (
        # Composite index for per-user queries (user's usage over time)
        Index("ix_llm_usage_user_id_created_at", "user_id", "created_at"),
        # Standalone index for admin queries (all users within time range)
        Index("ix_llm_usage_created_at", "created_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Foreign keys
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    interpretation_id: uuid.UUID | None = Field(
        foreign_key="interpretations.id",
        index=True,
        ondelete="SET NULL",
        default=None,
        nullable=True,
    )

    # Usage metrics
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    model_name: str = Field(max_length=100)

    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
        default_factory=lambda: datetime.now(UTC),
    )

    # Relationships
    user: "User" = Relationship(back_populates="llm_usage_records")
    interpretation: Optional["Interpretation"] = Relationship(
        back_populates="llm_usage",
    )


class LLMUsageCreate(SQLModel):
    """LLM usage creation model."""

    user_id: uuid.UUID
    interpretation_id: uuid.UUID | None = None
    input_tokens: int
    output_tokens: int
    model_name: str


class SystemLLMUsage(SQLModel):
    """System-wide LLM usage summary for admin dashboard."""

    period_start: datetime
    period_end: datetime
    total_input_tokens: int
    total_output_tokens: int
    total_requests: int
    estimated_cost_cents: int
    budget_limit_cents: int
    budget_remaining_cents: int
