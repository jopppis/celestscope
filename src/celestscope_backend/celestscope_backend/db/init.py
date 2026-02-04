"""Database module."""

from sqlmodel import Session, select

from celestscope_backend import db
from celestscope_backend.core.config import settings
from celestscope_backend.models.user import User, UserCreate, UserRole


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
            is_verified=True,
        )
        user = db.user.create_user(session=session, user_create=user_in)
