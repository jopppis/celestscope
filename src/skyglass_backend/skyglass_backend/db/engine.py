"""Database module."""

from sqlalchemy.engine import Engine
from sqlmodel import create_engine

from skyglass_backend.core.config import settings

_engine: Engine | None = None


def get_engine() -> Engine:
    """Get database engine.

    Allow lazy initialization of the engine. This is needed for instance in testing.
    """
    global _engine  # noqa: PLW0603
    if _engine is None:
        _engine = create_engine(str(settings.sqlalchemy_database_uri))
    return _engine
