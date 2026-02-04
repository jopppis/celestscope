"""Password models."""

from sqlmodel import Field, SQLModel

from celestscope_backend.constants import MIN_PASSWORD_LENGTH


class NewPassword(SQLModel):
    """Password reset model with token validation."""

    token: str
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)
