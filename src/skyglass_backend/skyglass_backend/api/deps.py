"""Dependency injection for the API."""

from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from sqlmodel import Session

from skyglass_backend.core import security
from skyglass_backend.core.config import settings
from skyglass_backend.db import get_engine
from skyglass_backend.models.token import TokenPayload
from skyglass_backend.models.user import User
from skyglass_backend.services.monitoring_job import MonitoringJobService
from skyglass_backend.services.scheduler import SchedulerService
from skyglass_backend.services.stac_client import STACClient

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/login/access-token"
)


def get_db() -> Generator[Session]:
    """Get a database session."""
    with Session(get_engine()) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(reusable_oauth2)]


def get_scheduler_service(request: Request) -> SchedulerService | None:
    """Get the scheduler service from app state."""
    return getattr(request.app.state, "scheduler", None)


SchedulerDep = Annotated[SchedulerService | None, Depends(get_scheduler_service)]


def get_monitoring_job_service(request: Request) -> MonitoringJobService | None:
    """Get the monitoring job service from app state."""
    scheduler: SchedulerService | None = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        return None
    return scheduler.monitoring_job_service


MonitoringJobDep = Annotated[
    MonitoringJobService | None, Depends(get_monitoring_job_service)
]


def get_stac_client(request: Request) -> STACClient | None:
    """Get the STAC client from app state."""
    return getattr(request.app.state, "stac_client", None)


STACClientDep = Annotated[STACClient | None, Depends(get_stac_client)]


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
