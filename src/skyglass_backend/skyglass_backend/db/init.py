"""Database module."""

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from skyglass_backend import db
from skyglass_backend.core.config import settings
from skyglass_backend.models.user import User, UserCreate, UserRole

_engine: Engine | None = None


def init_db(session: Session) -> None:
    """Initialize database with admin user."""
    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            role=UserRole.ADMIN,
        )
        user = db.user.create_user(session=session, user_create=user_in)
