"""Tests for utility API routes."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from celestscope_backend.core.config import settings
from celestscope_backend.tests.testing_utils.utils import random_email


def test_health_check(client: TestClient) -> None:
    """Test health check endpoint."""
    r = client.get(f"{settings.API_V1_STR}/utils/health-check/")
    assert r.status_code == 200
    assert r.json()


def test_test_email(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test sending a test email."""
    email_to = random_email()
    with (
        patch(
            "celestscope_backend.api.routes.utils.utils.email.send_email",
            return_value=None,
        ) as mock_send,
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch(
            "celestscope_backend.core.config.settings.SMTP_USER", "admin@example.com"
        ),
    ):
        r = client.post(
            f"{settings.API_V1_STR}/utils/test-email/",
            headers=superuser_token_headers,
            params={"email_to": email_to},
        )
        assert r.status_code == 201
        content = r.json()
        assert content["message"] == "Test email sent"
        mock_send.assert_called_once()


def test_test_email_normal_user(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test that normal users cannot send test emails."""
    email_to = random_email()
    r = client.post(
        f"{settings.API_V1_STR}/utils/test-email/",
        headers=normal_user_token_headers,
        params={"email_to": email_to},
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "The user doesn't have enough privileges"


def test_test_email_unauthenticated(client: TestClient) -> None:
    """Test that unauthenticated users cannot send test emails."""
    email_to = random_email()
    r = client.post(
        f"{settings.API_V1_STR}/utils/test-email/",
        params={"email_to": email_to},
    )
    assert r.status_code == 401
    assert r.json()["detail"] == "Not authenticated"
