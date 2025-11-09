"""Base and shared data models."""

from sqlmodel import Field, SQLModel

from skyglass_backend.models.user import MIN_PASSWORD_LENGTH


class Message(SQLModel):
    """Generic API message model."""

    message: str


class Token(SQLModel):
    """JWT authentication token model."""

    access_token: str
    token_type: str = "bearer"  # noqa: S105


class TokenPayload(SQLModel):
    """JWT token payload model."""

    sub: str | None = None


class NewPassword(SQLModel):
    """Password reset model with token validation."""

    token: str
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)
