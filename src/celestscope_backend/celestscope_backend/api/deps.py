"""Dependency injection for the API."""

from collections.abc import Generator
from typing import Annotated, cast

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from sqlmodel import Session

from celestscope_backend.core import security
from celestscope_backend.core.config import settings
from celestscope_backend.db import get_engine
from celestscope_backend.models.token import TokenPayload
from celestscope_backend.models.user import User
from celestscope_backend.services.stac_client import STACClient
from celestscope_backend.services.storage_service import StorageService

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/login/access-token"
)


def get_db() -> Generator[Session]:
    """Get a database session."""
    with Session(get_engine()) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(reusable_oauth2)]


def get_stac_client(request: Request) -> STACClient:
    """Get the STAC client from app state."""
    return cast(STACClient, request.app.state.stac_client)


STACClientDep = Annotated[STACClient | None, Depends(get_stac_client)]


def get_storage_service(request: Request) -> StorageService:
    """Get the storage service from app state."""
    return cast(StorageService, request.app.state.storage_service)


StorageServiceDep = Annotated[StorageService, Depends(get_storage_service)]


def get_current_user(session: SessionDep, token: TokenDep) -> User:
    """Get current user."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        token_data = TokenPayload(**payload)
    except (InvalidTokenError, ValidationError) as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        ) from e
    user = session.get(User, token_data.sub)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    if not user.is_verified:
        raise HTTPException(status_code=400, detail="Email not verified")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_active_superuser(current_user: CurrentUser) -> User:
    """Get current active admin user."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=403, detail="The user doesn't have enough privileges"
        )
    return current_user
