"""Item data models."""

import uuid
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from skyglass_backend.models.user import User


class ItemBase(SQLModel):
    """Base item model with shared properties."""

    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


class ItemCreate(ItemBase):
    """Item creation model."""

    pass


class ItemUpdate(ItemBase):
    """Item update model with optional fields."""

    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore[assignment]


class Item(ItemBase, table=True):
    """Item database table model."""

    __tablename__ = "items"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="users.id", nullable=False, ondelete="CASCADE"
    )
    owner: "User" = Relationship(back_populates="items")


class ItemPublic(ItemBase):
    """Item public API response model."""

    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    """Paginated items list response model."""

    data: list[ItemPublic]
    count: int
