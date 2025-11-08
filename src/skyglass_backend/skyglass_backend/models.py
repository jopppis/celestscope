"""Data models."""

import enum
import uuid
from datetime import UTC, datetime

from pydantic import EmailStr
from sqlmodel import Field, Relationship, SQLModel

MIN_PASSWORD_LENGTH = 12


class UserRole(str, enum.Enum):
    """User role enumeration for access control."""

    FREE = "FREE"
    PRO = "PRO"
    ENTERPRISE = "ENTERPRISE"
    ADMIN = "ADMIN"


# Shared properties
class UserBase(SQLModel):
    """Base user model."""

    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    role: UserRole = Field(default=UserRole.FREE)
    full_name: str | None = Field(default=None, max_length=255)


class UserCreate(UserBase):
    """User creation model with password validation."""

    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)


class UserRegister(SQLModel):
    """User self-registration model."""

    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)
    full_name: str | None = Field(default=None, max_length=255)


class UserUpdate(UserBase):
    """User update model with optional fields."""

    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(
        default=None, min_length=MIN_PASSWORD_LENGTH, max_length=40
    )


class UserUpdateMe(SQLModel):
    """User self-update model with limited fields."""

    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    """Password change model with current password validation."""

    current_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=40)


class User(UserBase, table=True):
    """User database table model."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)

    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return self.role == UserRole.ADMIN


class UserPublic(UserBase):
    """User public API response model."""

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class UsersPublic(SQLModel):
    """Paginated users list response model."""

    data: list[UserPublic]
    count: int


class ItemBase(SQLModel):
    """Base item model with shared properties."""

    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


class ItemCreate(ItemBase):
    """Item creation model."""

    pass


class ItemUpdate(ItemBase):
    """Item update model with optional fields."""

    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore


class Item(ItemBase, table=True):
    """Item database table model."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


class ItemPublic(ItemBase):
    """Item public API response model."""

    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    """Paginated items list response model."""

    data: list[ItemPublic]
    count: int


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
