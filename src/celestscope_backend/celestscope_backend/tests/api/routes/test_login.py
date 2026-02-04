"""Tests for login API routes."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.core.security import verify_password
from celestscope_backend.db.user import create_user
from celestscope_backend.models.user import UserCreate, UserRole
from celestscope_backend.tests.testing_utils.user import user_authentication_headers
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)
from celestscope_backend.utils.token import (
    generate_email_verification_token,
    generate_password_reset_token,
)


def test_get_access_token(client: TestClient) -> None:
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    tokens = r.json()
    assert r.status_code == 200
    assert "access_token" in tokens
    assert tokens["access_token"]


def test_get_access_token_incorrect_password(client: TestClient) -> None:
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": "incorrect",
    }
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    assert r.status_code == 401


def test_use_access_token(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.post(
        f"{settings.API_V1_STR}/login/test-token",
        headers=superuser_token_headers,
    )
    result = r.json()
    assert r.status_code == 200
    assert "email" in result


def test_recovery_password(
    client: TestClient, normal_user_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test password recovery sends email for existing user."""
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

    with (
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch(
            "celestscope_backend.core.config.settings.SMTP_USER", "admin@example.com"
        ),
    ):
        r = client.post(
            f"{settings.API_V1_STR}/password-recovery/{email}",
            headers=normal_user_token_headers,
        )
        assert r.status_code == 200
        assert r.json() == {
            "message": "If an account exists, a password recovery email has been sent"
        }


def test_recovery_password_user_not_exists_returns_same_message(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Non-existent users get same response to prevent email enumeration."""
    email = "nonexistent@example.com"
    r = client.post(
        f"{settings.API_V1_STR}/password-recovery/{email}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    assert r.json() == {
        "message": "If an account exists, a password recovery email has been sent"
    }


def test_reset_password(client: TestClient, db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()
    new_password = random_lower_string()

    user_create = UserCreate(
        email=email,
        full_name="Test User",
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)
    token = generate_password_reset_token(email=email)
    headers = user_authentication_headers(client=client, email=email, password=password)
    data = {"new_password": new_password, "token": token}

    r = client.post(
        f"{settings.API_V1_STR}/reset-password/",
        headers=headers,
        json=data,
    )

    assert r.status_code == 200
    assert r.json() == {"message": "Password updated successfully"}

    db_session.refresh(user)
    assert verify_password(new_password, user.hashed_password)


def test_reset_password_invalid_token(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {"new_password": "changethis12chars", "token": "invalid"}
    r = client.post(
        f"{settings.API_V1_STR}/reset-password/",
        headers=superuser_token_headers,
        json=data,
    )
    response = r.json()

    assert "detail" in response
    assert r.status_code == 400
    assert response["detail"] == "Invalid or expired token"


def test_login_with_rate_limiting_enabled(client: TestClient) -> None:
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_rate_limit_exceeded(client: TestClient) -> None:
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    for i in range(6):
        r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        if i < 5:
            assert r.status_code == 200, f"Request {i + 1} failed with {r.status_code}"
            assert "access_token" in r.json()
        else:
            assert r.status_code == 429, (
                f"Expected 429 on request {i + 1}, got {r.status_code}"
            )
            response_data = r.json()
            assert "error" in response_data


def test_login_unverified_user(client: TestClient, db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=False,
        role=UserRole.FREE,
    )
    create_user(session=db_session, user_create=user_create)

    login_data = {"username": email, "password": password}
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    assert r.status_code == 401
    assert r.json()["detail"] == "Email not verified"


def test_verify_email(client: TestClient, db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=False,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)
    assert user.is_verified is False

    token = generate_email_verification_token(email=email)
    r = client.post(f"{settings.API_V1_STR}/verify-email/{token}")
    assert r.status_code == 200
    assert r.json()["message"] == "Email verified successfully"

    db_session.refresh(user)
    assert user.is_verified is True


def test_verify_email_already_verified(client: TestClient, db_session: Session) -> None:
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

    token = generate_email_verification_token(email=email)
    r = client.post(f"{settings.API_V1_STR}/verify-email/{token}")
    assert r.status_code == 200
    assert r.json()["message"] == "Email already verified"


def test_verify_email_invalid_token(client: TestClient) -> None:
    r = client.post(f"{settings.API_V1_STR}/verify-email/invalid-token")
    assert r.status_code == 400
    assert r.json()["detail"] == "Invalid or expired token"


def test_verify_email_user_not_found(client: TestClient) -> None:
    """Non-existent users get same error as invalid token to prevent enumeration."""
    token = generate_email_verification_token(email="nonexistent@example.com")
    r = client.post(f"{settings.API_V1_STR}/verify-email/{token}")
    assert r.status_code == 400
    assert r.json()["detail"] == "Invalid or expired token"


def test_resend_verification_email(client: TestClient, db_session: Session) -> None:
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=False,
        role=UserRole.FREE,
    )
    create_user(session=db_session, user_create=user_create)

    with (
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch(
            "celestscope_backend.core.config.settings.SMTP_USER", "admin@example.com"
        ),
    ):
        r = client.post(f"{settings.API_V1_STR}/resend-verification/{email}")
        assert r.status_code == 200
        assert "verification email" in r.json()["message"].lower()


def test_resend_verification_email_already_verified(
    client: TestClient, db_session: Session
) -> None:
    """Already verified users get same response to prevent enumeration."""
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

    r = client.post(f"{settings.API_V1_STR}/resend-verification/{email}")
    assert r.status_code == 200
    assert "verification email" in r.json()["message"].lower()


def test_resend_verification_email_user_not_found(client: TestClient) -> None:
    """Non-existent users get same response to prevent enumeration."""
    r = client.post(
        f"{settings.API_V1_STR}/resend-verification/nonexistent@example.com"
    )
    assert r.status_code == 200
    assert "verification email" in r.json()["message"].lower()


def test_verify_email_rate_limit_exceeded(client: TestClient) -> None:
    """Test rate limiting on verify-email endpoint."""
    for i in range(6):
        r = client.post(f"{settings.API_V1_STR}/verify-email/invalid-token")
        if i < 5:
            assert r.status_code == 400, f"Request {i + 1} failed with {r.status_code}"
        else:
            assert r.status_code == 429, (
                f"Expected 429 on request {i + 1}, got {r.status_code}"
            )


def test_password_recovery_rate_limit_exceeded(client: TestClient) -> None:
    """Test rate limiting on password-recovery endpoint."""
    for i in range(6):
        r = client.post(f"{settings.API_V1_STR}/password-recovery/test@example.com")
        if i < 5:
            assert r.status_code == 200, f"Request {i + 1} failed with {r.status_code}"
        else:
            assert r.status_code == 429, (
                f"Expected 429 on request {i + 1}, got {r.status_code}"
            )


def test_reset_password_rate_limit_exceeded(client: TestClient) -> None:
    """Test rate limiting on reset-password endpoint."""
    data = {"new_password": "newpassword123", "token": "invalid"}
    for i in range(6):
        r = client.post(f"{settings.API_V1_STR}/reset-password/", json=data)
        if i < 5:
            assert r.status_code == 400, f"Request {i + 1} failed with {r.status_code}"
        else:
            assert r.status_code == 429, (
                f"Expected 429 on request {i + 1}, got {r.status_code}"
            )


def test_resend_verification_rate_limit_exceeded(client: TestClient) -> None:
    """Test rate limiting on resend-verification endpoint."""
    for i in range(6):
        r = client.post(f"{settings.API_V1_STR}/resend-verification/test@example.com")
        if i < 5:
            assert r.status_code == 200, f"Request {i + 1} failed with {r.status_code}"
        else:
            assert r.status_code == 429, (
                f"Expected 429 on request {i + 1}, got {r.status_code}"
            )


def test_account_lockout_after_failed_attempts(
    client: TestClient, db_session: Session
) -> None:
    """Test that account is locked after too many failed login attempts."""
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    # Make failed attempts up to threshold - 1 (staying under rate limit of 5/min)
    for i in range(min(settings.ACCOUNT_LOCKOUT_THRESHOLD - 1, 4)):
        r = client.post(
            f"{settings.API_V1_STR}/login/access-token",
            data={"username": email, "password": "wrong_password"},
        )
        assert r.status_code == 401, f"Attempt {i + 1} should return 401"

    db_session.refresh(user)
    assert user.failed_login_attempts == min(settings.ACCOUNT_LOCKOUT_THRESHOLD - 1, 4)
    assert user.locked_until is None  # Not locked yet

    # Simulate reaching the threshold by directly updating the user
    user.failed_login_attempts = settings.ACCOUNT_LOCKOUT_THRESHOLD - 1
    db_session.add(user)
    db_session.commit()

    # One more failed attempt should trigger lockout
    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": "wrong_password"},
    )
    assert r.status_code == 401

    db_session.refresh(user)
    assert user.failed_login_attempts == settings.ACCOUNT_LOCKOUT_THRESHOLD
    assert user.locked_until is not None


def test_locked_account_cannot_login(client: TestClient, db_session: Session) -> None:
    """Test that a locked account cannot login even with correct password."""
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    user.locked_until = datetime.now(UTC) + timedelta(minutes=15)
    user.failed_login_attempts = settings.ACCOUNT_LOCKOUT_THRESHOLD
    db_session.add(user)
    db_session.commit()

    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert r.status_code == 403
    assert "Account locked" in r.json()["detail"]


def test_account_unlocks_after_lockout_duration(
    client: TestClient, db_session: Session
) -> None:
    """Test that account can login after lockout duration expires."""
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    user.locked_until = datetime.now(UTC) - timedelta(minutes=1)
    user.failed_login_attempts = settings.ACCOUNT_LOCKOUT_THRESHOLD
    db_session.add(user)
    db_session.commit()

    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()

    db_session.refresh(user)
    assert user.failed_login_attempts == 0
    assert user.locked_until is None


def test_successful_login_resets_failed_attempts(
    client: TestClient, db_session: Session
) -> None:
    """Test that successful login resets failed login attempts counter."""
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    for _ in range(3):
        client.post(
            f"{settings.API_V1_STR}/login/access-token",
            data={"username": email, "password": "wrong_password"},
        )

    db_session.refresh(user)
    assert user.failed_login_attempts == 3

    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert r.status_code == 200

    db_session.refresh(user)
    assert user.failed_login_attempts == 0
    assert user.locked_until is None
