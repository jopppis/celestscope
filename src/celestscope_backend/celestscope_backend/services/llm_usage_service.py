"""Service for tracking and managing LLM usage and costs."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func
from sqlmodel import Session, select

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.models.llm_usage import LLMUsage, SystemLLMUsage

logger = get_logger(__name__)


class LLMBudgetExceededError(Exception):
    """Raised when global LLM budget is exceeded."""


def calculate_cost_cents(input_tokens: int, output_tokens: int) -> int:
    """Calculate estimated cost in EUR cents for token usage.

    Args:
        input_tokens: Number of input tokens.
        output_tokens: Number of output tokens.

    Returns:
        Estimated cost in EUR cents.
    """
    input_cost = (input_tokens * settings.LLM_INPUT_TOKEN_COST_CENTS_PER_M) // 1_000_000
    output_cost = (
        output_tokens * settings.LLM_OUTPUT_TOKEN_COST_CENTS_PER_M
    ) // 1_000_000
    return input_cost + output_cost


def get_current_month_start() -> datetime:
    """Get the start of the current month in UTC."""
    now = datetime.now(UTC)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def get_current_month_end() -> datetime:
    """Get the end of the current month in UTC."""
    now = datetime.now(UTC)
    # Get first day of next month
    if now.month == 12:  # noqa: PLR2004
        next_month = now.replace(year=now.year + 1, month=1, day=1)
    else:
        next_month = now.replace(month=now.month + 1, day=1)
    return next_month.replace(hour=0, minute=0, second=0, microsecond=0)


def record_usage(
    session: Session,
    user_id: uuid.UUID,
    input_tokens: int,
    output_tokens: int,
    model_name: str,
    interpretation_id: uuid.UUID | None = None,
) -> LLMUsage:
    """Record LLM usage for a request.

    Args:
        session: Database session.
        user_id: User who triggered the LLM call.
        input_tokens: Number of input tokens used.
        output_tokens: Number of output tokens used.
        model_name: Name of the LLM model used.
        interpretation_id: Optional interpretation ID this usage is for.

    Returns:
        Created LLMUsage record.
    """
    usage = LLMUsage(
        user_id=user_id,
        interpretation_id=interpretation_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        model_name=model_name,
    )

    session.add(usage)
    session.flush()

    logger.info(
        "recorded llm usage",
        user_id=str(user_id),
        interpretation_id=str(interpretation_id),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )

    return usage


def get_monthly_system_usage(session: Session) -> SystemLLMUsage:
    """Get system-wide LLM usage for the current month.

    Args:
        session: Database session.

    Returns:
        System-wide usage summary with cost calculated from token aggregates.
    """
    period_start = get_current_month_start()
    period_end = get_current_month_end()

    result = session.exec(
        select(
            func.coalesce(func.sum(LLMUsage.input_tokens), 0),
            func.coalesce(func.sum(LLMUsage.output_tokens), 0),
            func.count(),
        ).where(LLMUsage.created_at >= period_start)
    ).one()

    # Access by tuple index: (total_input, total_output, total_requests)
    total_input = int(result[0])
    total_output = int(result[1])
    total_requests = int(result[2])

    # Calculate cost from aggregated tokens
    total_cost = calculate_cost_cents(total_input, total_output)
    budget_limit = settings.LLM_MONTHLY_COST_LIMIT_CENTS

    return SystemLLMUsage(
        period_start=period_start,
        period_end=period_end,
        total_input_tokens=total_input,
        total_output_tokens=total_output,
        total_requests=total_requests,
        estimated_cost_cents=total_cost,
        budget_limit_cents=budget_limit,
        budget_remaining_cents=max(0, budget_limit - total_cost),
    )


def check_global_budget(session: Session) -> bool:
    """Check if system is within global LLM budget.

    Args:
        session: Database session.

    Returns:
        True if within budget, False if exceeded.
    """
    usage = get_monthly_system_usage(session)
    return usage.estimated_cost_cents < settings.LLM_MONTHLY_COST_LIMIT_CENTS
