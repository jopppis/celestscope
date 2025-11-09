"""Database module."""

from sqlalchemy.engine import Engine
from sqlmodel import Session, create_engine, select

from skyglass_backend import crud
from skyglass_backend.core.config import settings
from skyglass_backend.models.user import User, UserCreate, UserRole

_engine: Engine | None = None


def get_engine() -> Engine:
    """Get database engine.

    Allow lazy initialization of the engine. This is needed for instance in testing.
    """
    global _engine  # noqa: PLW0603
    if _engine is None:
        _engine = create_engine(str(settings.sqlalchemy_database_uri))
    return _engine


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
        user = crud.user.create_user(session=session, user_create=user_in)
