"""Tests for LLM usage service."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from sqlmodel import Session

from celestscope_backend.models import User
from celestscope_backend.models.llm_usage import LLMUsage
from celestscope_backend.services.llm_usage_service import (
    calculate_cost_cents,
    check_global_budget,
    get_monthly_system_usage,
    record_usage,
)


class TestCalculateCostCents:
    """Tests for cost calculation."""

    def test_calculate_cost_no_tokens(self):
        """Test cost is zero when no tokens used."""
        cost = calculate_cost_cents(0, 0)
        assert cost == 0

    def test_calculate_cost_input_tokens(self):
        """Test cost calculation scales with input tokens."""
        from celestscope_backend.core.config import settings

        # Cost should be proportional to input tokens
        cost_1m = calculate_cost_cents(1_000_000, 0)
        assert cost_1m == settings.LLM_INPUT_TOKEN_COST_CENTS_PER_M

    def test_calculate_cost_output_tokens(self):
        """Test cost calculation scales with output tokens."""
        from celestscope_backend.core.config import settings

        # Cost should be proportional to output tokens
        cost_1m = calculate_cost_cents(0, 1_000_000)
        assert cost_1m == settings.LLM_OUTPUT_TOKEN_COST_CENTS_PER_M

    def test_calculate_cost_combined(self):
        """Test cost with both input and output tokens."""
        from celestscope_backend.core.config import settings

        cost = calculate_cost_cents(1_000_000, 1_000_000)
        expected = (
            settings.LLM_INPUT_TOKEN_COST_CENTS_PER_M
            + settings.LLM_OUTPUT_TOKEN_COST_CENTS_PER_M
        )
        assert cost == expected

    def test_calculate_cost_small_amounts_truncate(self):
        """Test that small token amounts truncate to 0 (integer division)."""
        # Less than 1M tokens = 0 cost (integer division)
        cost = calculate_cost_cents(100, 100)
        assert cost == 0


class TestRecordUsage:
    """Tests for recording LLM usage."""

    def test_record_usage_creates_record(
        self,
        db_session: Session,
        test_user: User,
    ):
        """Test that record_usage creates a database record."""
        usage = record_usage(
            session=db_session,
            user_id=test_user.id,
            input_tokens=1000,
            output_tokens=500,
            model_name="claude-3-5-sonnet",
        )

        assert usage.id is not None
        assert usage.user_id == test_user.id
        assert usage.input_tokens == 1000
        assert usage.output_tokens == 500
        assert usage.model_name == "claude-3-5-sonnet"

    def test_record_usage_without_interpretation(
        self,
        db_session: Session,
        test_user: User,
    ):
        """Test recording usage without linking to an interpretation."""
        usage = record_usage(
            session=db_session,
            user_id=test_user.id,
            input_tokens=500,
            output_tokens=100,
            model_name="claude-3-5-sonnet",
            interpretation_id=None,
        )

        assert usage.interpretation_id is None


class TestGetMonthlySystemUsage:
    """Tests for system-wide usage queries."""

    def test_empty_usage_returns_zeros(
        self,
        db_session: Session,
    ):
        """Test that empty database returns zero usage."""
        usage = get_monthly_system_usage(db_session)

        assert usage.total_input_tokens == 0
        assert usage.total_output_tokens == 0
        assert usage.total_requests == 0
        assert usage.estimated_cost_cents == 0
        assert usage.budget_limit_cents > 0
        assert usage.budget_remaining_cents == usage.budget_limit_cents

    def test_usage_aggregates_correctly(
        self,
        db_session: Session,
        test_user: User,
    ):
        """Test that multiple records are aggregated correctly."""
        # Create multiple usage records
        record_usage(db_session, test_user.id, 1000, 100, "model-a")
        record_usage(db_session, test_user.id, 2000, 200, "model-b")
        db_session.commit()

        usage = get_monthly_system_usage(db_session)

        assert usage.total_input_tokens == 3000
        assert usage.total_output_tokens == 300
        assert usage.total_requests == 2

    def test_old_usage_not_included(
        self,
        db_session: Session,
        test_user: User,
    ):
        """Test that last month's usage is not included."""
        # Create a record from last month
        old_usage = LLMUsage(
            user_id=test_user.id,
            input_tokens=10000,
            output_tokens=5000,
            model_name="old-model",
            created_at=datetime.now(UTC) - timedelta(days=35),
        )
        db_session.add(old_usage)
        db_session.commit()

        # Current month's usage record
        record_usage(db_session, test_user.id, 1000, 100, "new-model")
        db_session.commit()

        usage = get_monthly_system_usage(db_session)

        # Should only include current month
        assert usage.total_input_tokens == 1000
        assert usage.total_output_tokens == 100
        assert usage.total_requests == 1


class TestCheckGlobalBudget:
    """Tests for global budget checking."""

    def test_budget_ok_when_empty(
        self,
        db_session: Session,
    ):
        """Test budget check passes when no usage."""
        assert check_global_budget(db_session) is True

    def test_budget_ok_when_under_limit(
        self,
        db_session: Session,
        test_user: User,
    ):
        """Test budget check passes when under limit."""
        # Record some usage but under limit
        record_usage(db_session, test_user.id, 100_000, 10_000, "model")
        db_session.commit()

        assert check_global_budget(db_session) is True

    def test_budget_exceeded_when_over_limit(
        self,
        db_session: Session,
        test_user: User,
    ):
        """Test budget check fails when over limit."""
        # Mock low budget limit
        with patch(
            "celestscope_backend.services.llm_usage_service.settings"
        ) as mock_settings:
            mock_settings.LLM_MONTHLY_COST_LIMIT_CENTS = 1  # Very low limit
            mock_settings.LLM_INPUT_TOKEN_COST_CENTS_PER_M = 300
            mock_settings.LLM_OUTPUT_TOKEN_COST_CENTS_PER_M = 1500

            # Record usage that exceeds limit
            record_usage(db_session, test_user.id, 10_000_000, 1_000_000, "model")
            db_session.commit()

            assert check_global_budget(db_session) is False
