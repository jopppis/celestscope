"""JWT token utilities module."""

import uuid
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from jwt.exceptions import InvalidTokenError

from celestscope_backend.core import security
from celestscope_backend.core.config import settings


def generate_password_reset_token(email: str) -> str:
    """Generate a password reset token."""
    delta = timedelta(hours=settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS)
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    return jwt.encode(
        {"exp": exp, "nbf": now, "sub": email},
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )


def verify_password_reset_token(token: str) -> str | None:
    """Verify a password reset token."""
    try:
        decoded_token = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        return str(decoded_token["sub"])
    except InvalidTokenError:
        return None


def generate_email_verification_token(email: str) -> str:
    """Generate an email verification token."""
    delta = timedelta(hours=settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS)
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    iat = now.timestamp()
    jti = str(uuid.uuid4())
    return jwt.encode(
        {
            "exp": exp,
            "nbf": now,
            "iat": iat,
            "jti": jti,
            "sub": email,
            "type": "email_verification",
        },
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )


def verify_email_verification_token(token: str) -> str | None:
    """Verify an email verification token and return email."""
    try:
        decoded_token = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        if decoded_token.get("type") != "email_verification":
            return None
        return str(decoded_token["sub"])
    except InvalidTokenError:
        return None


def generate_unsubscribe_token(user_id: UUID) -> str:
    """Generate an unsubscribe token for disabling all email notifications."""
    delta = timedelta(days=30)
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    iat = now.timestamp()
    jti = str(uuid.uuid4())
    return jwt.encode(
        {
            "exp": exp,
            "nbf": now,
            "iat": iat,
            "jti": jti,
            "sub": str(user_id),
            "type": "unsubscribe",
        },
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )


def verify_unsubscribe_token(token: str) -> UUID | None:
    """Verify an unsubscribe token and return user ID."""
    try:
        decoded_token = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        if decoded_token.get("type") != "unsubscribe":
            return None
        return UUID(decoded_token["sub"])
    except (InvalidTokenError, ValueError, KeyError):
        return None


def generate_monitoring_unsubscribe_token(user_id: UUID, monitoring_id: UUID) -> str:
    """Generate an unsubscribe token for disabling email notifications for a specific monitoring."""
    delta = timedelta(days=30)
    now = datetime.now(UTC)
    expires = now + delta
    exp = expires.timestamp()
    iat = now.timestamp()
    jti = str(uuid.uuid4())
    return jwt.encode(
        {
            "exp": exp,
            "nbf": now,
            "iat": iat,
            "jti": jti,
            "sub": str(user_id),
            "monitoring_id": str(monitoring_id),
            "type": "monitoring_unsubscribe",
        },
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )


def verify_monitoring_unsubscribe_token(token: str) -> tuple[UUID, UUID] | None:
    """Verify a monitoring unsubscribe token and return user ID and monitoring ID."""
    try:
        decoded_token = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        if decoded_token.get("type") == "monitoring_unsubscribe":
            user_id = UUID(decoded_token["sub"])
            monitoring_id = UUID(decoded_token["monitoring_id"])
            return (user_id, monitoring_id)
    except (InvalidTokenError, ValueError, KeyError):
        return None
    else:
        return None
