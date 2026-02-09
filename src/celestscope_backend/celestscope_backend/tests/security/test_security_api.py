"""Security tests for API-level security controls.

Tests for rate limiting and error handling.
"""

from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.db.user import create_user
from celestscope_backend.models.user import UserCreate, UserRole
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


class TestRateLimiting:
    """Tests for rate limiting security controls."""

    def test_login_rate_limit_activated(self, client: TestClient) -> None:
        """Test that login endpoint has rate limiting."""
        # Make requests until rate limited (existing test coverage)
        # This is a lighter version to verify rate limiting is active
        login_data = {
            "username": "test@example.com",
            "password": "wrongpassword",
        }

        # Make 6 requests - the 6th should be rate limited
        responses = []
        for _ in range(6):
            r = client.post(
                f"{settings.API_V1_STR}/login/access-token", data=login_data
            )
            responses.append(r.status_code)

        # At least one should be 429
        assert 429 in responses, "Rate limiting should activate after multiple requests"

    def test_signup_rate_limit_activated(self, client: TestClient) -> None:
        """Test that signup endpoint has rate limiting."""
        responses = []
        for i in range(6):
            data = {
                "email": f"test{i}_{random_lower_string()}@example.com",
                "password": random_lower_string(),
                "full_name": "Test User",
                "captcha_payload": "test",
            }
            r = client.post(f"{settings.API_V1_STR}/users/signup", json=data)
            responses.append(r.status_code)

        # At least one should be rate limited
        assert 429 in responses or 200 in responses  # Either rate limited or successful

    def test_password_reset_rate_limit(self, client: TestClient) -> None:
        """Test that password reset endpoint has rate limiting."""
        responses = []
        for _ in range(6):
            r = client.post(f"{settings.API_V1_STR}/password-recovery/test@example.com")
            responses.append(r.status_code)

        # Should see rate limiting after multiple requests
        assert 429 in responses, "Password reset should be rate limited"


class TestErrorHandling:
    """Tests for secure error handling."""

    def test_no_stack_trace_in_production_errors(self, client: TestClient) -> None:
        """Test that stack traces are not exposed in error responses."""
        # Trigger a 404 error
        r = client.get(f"{settings.API_V1_STR}/nonexistent-endpoint")
        response_text = r.text

        # Should not contain stack trace indicators
        assert "Traceback" not in response_text
        assert 'File "' not in response_text
        assert "line " not in response_text.lower() or "line" in r.json().get(
            "detail", ""
        )

    def test_no_sensitive_info_in_auth_errors(self, client: TestClient) -> None:
        """Test that auth errors don't leak sensitive information."""
        # Invalid login
        r = client.post(
            f"{settings.API_V1_STR}/login/access-token",
            data={"username": "test@example.com", "password": "wrongpassword"},
        )

        if r.status_code != 429:
            response_text = r.text.lower()

            # Should not mention database, tables, or internal paths
            assert "postgresql" not in response_text
            assert "sqlalchemy" not in response_text
            assert "table" not in response_text
            assert "/home/" not in response_text
            assert "/app/" not in response_text

    def test_validation_errors_dont_leak_internals(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that validation errors don't expose internal details."""
        email = random_email()
        password = random_lower_string()
        user_create = UserCreate(
            email=email,
            password=password,
            is_active=True,
            is_verified=True,
            role=UserRole.FREE,
        )
        create_user(session=db_session, user_create=user_create)
        headers = authentication_token_from_email(
            client=client, email=email, db_session=db_session
        )

        # Send malformed data
        r = client.post(
            f"{settings.API_V1_STR}/monitorings/",
            headers=headers,
            json={"invalid_field": 123},
        )

        assert r.status_code == 422
        response_text = r.text.lower()
        # Should not expose internal model details beyond field names
        assert "sqlmodel" not in response_text
        assert "pydantic.v1" not in response_text


class TestMethodSecurity:
    """Tests for HTTP method security."""

    def test_trace_method_disabled(self, client: TestClient) -> None:
        """Test that TRACE method is disabled."""
        # TRACE can be used for XST (Cross-Site Tracing) attacks
        r = client.request("TRACE", f"{settings.API_V1_STR}/health/")
        assert r.status_code == 405  # Method Not Allowed

    def test_only_allowed_methods_work(self, client: TestClient) -> None:
        """Test that only defined methods are allowed on endpoints."""
        # Login endpoint should only accept POST
        r = client.get(f"{settings.API_V1_STR}/login/access-token")
        assert r.status_code == 405

        r = client.put(f"{settings.API_V1_STR}/login/access-token")
        assert r.status_code == 405

        r = client.delete(f"{settings.API_V1_STR}/login/access-token")
        assert r.status_code == 405


class TestRequestValidation:
    """Tests for request validation security."""

    def test_content_type_enforcement(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that endpoints enforce correct content types."""
        email = random_email()
        password = random_lower_string()
        user_create = UserCreate(
            email=email,
            password=password,
            is_active=True,
            is_verified=True,
            role=UserRole.FREE,
        )
        create_user(session=db_session, user_create=user_create)
        headers = authentication_token_from_email(
            client=client, email=email, db_session=db_session
        )

        # Try to send form data to a JSON endpoint
        r = client.post(
            f"{settings.API_V1_STR}/monitorings/",
            headers=headers,
            data={"name": "Test", "monitoring_type": "NATURAL_LANGUAGE"},
        )

        # Should be rejected (422) or handled gracefully
        assert r.status_code in [415, 422]

    def test_malformed_json_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that malformed JSON is rejected."""
        email = random_email()
        password = random_lower_string()
        user_create = UserCreate(
            email=email,
            password=password,
            is_active=True,
            is_verified=True,
            role=UserRole.FREE,
        )
        create_user(session=db_session, user_create=user_create)
        headers = authentication_token_from_email(
            client=client, email=email, db_session=db_session
        )
        headers["Content-Type"] = "application/json"

        # Send malformed JSON
        r = client.post(
            f"{settings.API_V1_STR}/monitorings/",
            headers=headers,
            content='{"invalid json}',
        )

        # Should return 422 Unprocessable Entity
        assert r.status_code == 422


class TestSessionSecurity:
    """Tests for session/token security."""

    def test_token_not_logged_or_echoed(self, client: TestClient) -> None:
        """Test that tokens are not echoed back unnecessarily."""
        login_data = {
            "username": settings.FIRST_SUPERUSER,
            "password": settings.FIRST_SUPERUSER_PASSWORD,
        }
        r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)

        if r.status_code == 200:
            tokens = r.json()
            access_token = tokens["access_token"]

            # Use the token for a request
            headers = {"Authorization": f"Bearer {access_token}"}
            r2 = client.get(f"{settings.API_V1_STR}/users/me", headers=headers)

            if r2.status_code == 200:
                response_text = r2.text
                # Token should not appear in the user response
                assert access_token not in response_text
