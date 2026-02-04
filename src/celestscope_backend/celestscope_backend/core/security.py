"""Security module.

Initial version from https://github.com/fastapi/full-stack-fastapi-template
"""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from celestscope_backend.core.config import settings

password_hash = PasswordHash.recommended()

ALGORITHM = "HS256"


def create_access_token(subject: uuid.UUID, expires_delta: timedelta) -> str:
    """Create a new access token."""
    expire = datetime.now(UTC) + expires_delta
    to_encode = {"exp": expire, "sub": str(subject)}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify given password."""
    return password_hash.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash given password."""
    return password_hash.hash(password)


def create_refresh_token() -> str:
    """Create a new refresh token (opaque string)."""
    return secrets.token_urlsafe(32)


def get_token_hash(token: str) -> str:
    """Hash a token using SHA256."""
    return hashlib.sha256(token.encode()).hexdigest()
