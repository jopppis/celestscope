"""Database module."""

import threading

from sqlalchemy.engine import Engine
from sqlmodel import create_engine

from skyglass_backend.core.config import settings

_engine: Engine | None = None
_engine_lock = threading.Lock()


def get_engine() -> Engine:
    """Get database engine with thread-safe lazy initialization.

    Allow lazy initialization of the engine. This is needed for instance in testing.
    Uses double-checked locking pattern to ensure thread safety while minimizing
    lock overhead after initialization.
    """
    global _engine  # noqa: PLW0603

    # First check without lock (fast path for already-initialized engine)
    if _engine is not None:
        return _engine

    # Acquire lock for initialization
    with _engine_lock:
        # Double-check after acquiring lock (another thread may have initialized)
        if _engine is None:
            _engine = create_engine(
                str(settings.sqlalchemy_database_uri),
                pool_size=10,
                max_overflow=20,
                pool_recycle=3600,
            )
        return _engine
