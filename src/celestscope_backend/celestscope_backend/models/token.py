"""Token models."""

from sqlmodel import SQLModel


class Token(SQLModel):
    """JWT authentication token model."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105


class TokenPayload(SQLModel):
    """JWT token payload model."""

    sub: str | None = None
