"""Data models package."""

from sqlmodel import SQLModel

# Import base models and user models first
from skyglass_backend.models.user import (
    MIN_PASSWORD_LENGTH,
    UpdatePassword,
    User,
    UserBase,
    UserCreate,
    UserPublic,
    UsersPublic,
    UserRegister,
    UserRole,
    UserUpdate,
    UserUpdateMe,
)

# Import item models (which reference User)
from skyglass_backend.models.item import (
    Item,
    ItemBase,
    ItemCreate,
    ItemPublic,
    ItemsPublic,
    ItemUpdate,
)

# Import shared models
from skyglass_backend.models.base import Message, NewPassword, Token, TokenPayload

__all__ = [
    # SQLModel base
    "SQLModel",
    # User models
    "MIN_PASSWORD_LENGTH",
    "User",
    "UserBase",
    "UserCreate",
    "UserPublic",
    "UsersPublic",
    "UserRegister",
    "UserRole",
    "UserUpdate",
    "UserUpdateMe",
    "UpdatePassword",
    # Item models
    "Item",
    "ItemBase",
    "ItemCreate",
    "ItemPublic",
    "ItemsPublic",
    "ItemUpdate",
    # Base models
    "Message",
    "Token",
    "TokenPayload",
    "NewPassword",
]
