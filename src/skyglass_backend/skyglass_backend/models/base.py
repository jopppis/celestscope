"""Base and shared data models."""

from sqlmodel import SQLModel


class Message(SQLModel):
    """Generic API message model."""

    message: str
