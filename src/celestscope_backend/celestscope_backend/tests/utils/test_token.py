"""Tests for JWT token utilities."""

from datetime import UTC, datetime, timedelta

import jwt

from celestscope_backend.core import security
from celestscope_backend.core.config import settings
from celestscope_backend.tests.testing_utils.utils import random_email
from celestscope_backend.utils import token


def test_generate_password_reset_token() -> None:
    """Test generating a password reset token."""
    email = random_email()
    token_str = token.generate_password_reset_token(email)
    assert token_str is not None
    assert isinstance(token_str, str)
    assert len(token_str) > 0

    # Verify the token can be decoded
    decoded = jwt.decode(
        token_str, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
    )
    assert decoded["sub"] == email


def test_verify_password_reset_token() -> None:
    """Test verifying a valid password reset token."""
    email = random_email()
    token_str = token.generate_password_reset_token(email)
    verified_email = token.verify_password_reset_token(token_str)
    assert verified_email == email


def test_verify_password_reset_token_invalid() -> None:
    """Test verifying an invalid token."""
    invalid_token = "invalid.token.here"
    result = token.verify_password_reset_token(invalid_token)
    assert result is None


def test_verify_password_reset_token_expired() -> None:
    """Test verifying an expired token."""
    email = random_email()
    # Create an expired token
    delta = timedelta(hours=-1)  # Expired 1 hour ago
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    expired_token = jwt.encode(
        {"exp": exp, "nbf": now - timedelta(hours=2), "sub": email},
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )
    result = token.verify_password_reset_token(expired_token)
    assert result is None


def test_verify_password_reset_token_wrong_secret() -> None:
    """Test verifying a token signed with wrong secret."""
    email = random_email()
    # Create a token with a different secret
    delta = timedelta(hours=settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS)
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    wrong_token = jwt.encode(
        {"exp": exp, "nbf": now, "sub": email},
        "wrong-secret-key",
        algorithm=security.ALGORITHM,
    )
    result = token.verify_password_reset_token(wrong_token)
    assert result is None


def test_password_reset_token_expiration_time() -> None:
    """Test that token expiration is set correctly."""
    email = random_email()
    token_str = token.generate_password_reset_token(email)

    decoded = jwt.decode(
        token_str, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
    )
    exp_timestamp = decoded["exp"]
    exp_datetime = datetime.fromtimestamp(exp_timestamp, tz=UTC)
    now = datetime.now(UTC)

    # Check that expiration is approximately settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS from now
    expected_delta = timedelta(hours=settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS)
    actual_delta = exp_datetime - now

    # Allow 1 second tolerance for test execution time
    assert abs(actual_delta.total_seconds() - expected_delta.total_seconds()) < 1


def test_generate_unsubscribe_token() -> None:
    """Test generating an unsubscribe token."""
    import uuid

    user_id = uuid.uuid4()
    token_str = token.generate_unsubscribe_token(user_id)
    assert token_str is not None
    assert isinstance(token_str, str)
    assert len(token_str) > 0

    # Verify the token can be decoded
    decoded = jwt.decode(
        token_str, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
    )
    assert decoded["sub"] == str(user_id)
    assert decoded["type"] == "unsubscribe"


def test_verify_unsubscribe_token() -> None:
    """Test verifying a valid unsubscribe token."""
    import uuid

    user_id = uuid.uuid4()
    token_str = token.generate_unsubscribe_token(user_id)
    verified_user_id = token.verify_unsubscribe_token(token_str)
    assert verified_user_id == user_id


def test_verify_unsubscribe_token_invalid() -> None:
    """Test verifying an invalid unsubscribe token."""
    invalid_token = "invalid.token.here"
    result = token.verify_unsubscribe_token(invalid_token)
    assert result is None


def test_verify_unsubscribe_token_wrong_type() -> None:
    """Test verifying a token with wrong type."""
    import uuid

    user_id = uuid.uuid4()
    # Create a token with wrong type
    delta = timedelta(days=30)
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    wrong_token = jwt.encode(
        {"exp": exp, "nbf": now, "sub": str(user_id), "type": "wrong_type"},
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )
    result = token.verify_unsubscribe_token(wrong_token)
    assert result is None


def test_generate_monitoring_unsubscribe_token() -> None:
    """Test generating a monitoring unsubscribe token."""
    import uuid

    user_id = uuid.uuid4()
    monitoring_id = uuid.uuid4()
    token_str = token.generate_monitoring_unsubscribe_token(user_id, monitoring_id)
    assert token_str is not None
    assert isinstance(token_str, str)
    assert len(token_str) > 0

    # Verify the token can be decoded
    decoded = jwt.decode(
        token_str, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
    )
    assert decoded["sub"] == str(user_id)
    assert decoded["monitoring_id"] == str(monitoring_id)
    assert decoded["type"] == "monitoring_unsubscribe"


def test_verify_monitoring_unsubscribe_token() -> None:
    """Test verifying a valid monitoring unsubscribe token."""
    import uuid

    user_id = uuid.uuid4()
    monitoring_id = uuid.uuid4()
    token_str = token.generate_monitoring_unsubscribe_token(user_id, monitoring_id)
    result = token.verify_monitoring_unsubscribe_token(token_str)
    assert result is not None
    verified_user_id, verified_monitoring_id = result
    assert verified_user_id == user_id
    assert verified_monitoring_id == monitoring_id


def test_verify_monitoring_unsubscribe_token_invalid() -> None:
    """Test verifying an invalid monitoring unsubscribe token."""
    invalid_token = "invalid.token.here"
    result = token.verify_monitoring_unsubscribe_token(invalid_token)
    assert result is None


def test_verify_monitoring_unsubscribe_token_wrong_type() -> None:
    """Test verifying a token with wrong type."""
    import uuid

    user_id = uuid.uuid4()
    monitoring_id = uuid.uuid4()
    # Create a token with wrong type
    delta = timedelta(days=30)
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    wrong_token = jwt.encode(
        {
            "exp": exp,
            "nbf": now,
            "sub": str(user_id),
            "monitoring_id": str(monitoring_id),
            "type": "wrong_type",
        },
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )
    result = token.verify_monitoring_unsubscribe_token(wrong_token)
    assert result is None
