"""Database module."""

from sqlmodel import Session, create_engine, select

from skyglass_backend import crud
from skyglass_backend.core.config import settings
from skyglass_backend.models import User, UserCreate

engine = create_engine(str(settings.sqlalchemy_database_uri))


def init_db(session: Session) -> None:
    """Initialize database with superuser."""
    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)
