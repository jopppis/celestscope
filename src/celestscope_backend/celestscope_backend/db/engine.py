"""Database module."""

import threading

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import create_engine

from celestscope_backend.core.config import settings
from celestscope_backend.core.metrics import (
    DB_POOL_CHECKINS_TOTAL,
    DB_POOL_CHECKOUTS_TOTAL,
    DB_POOL_CONNECTIONS_IN_USE,
)

_engine: Engine | None = None
_engine_lock = threading.Lock()


def _on_checkout(
    dbapi_connection: object, connection_record: object, connection_proxy: object
) -> None:
    """Track connection checkout from pool."""
    DB_POOL_CONNECTIONS_IN_USE.inc()
    DB_POOL_CHECKOUTS_TOTAL.inc()


def _on_checkin(dbapi_connection: object, connection_record: object) -> None:
    """Track connection checkin to pool."""
    DB_POOL_CONNECTIONS_IN_USE.dec()
    DB_POOL_CHECKINS_TOTAL.inc()


def _register_pool_events(engine: Engine) -> None:
    """Register SQLAlchemy pool event listeners for metrics."""
    event.listen(engine.pool, "checkout", _on_checkout)
    event.listen(engine.pool, "checkin", _on_checkin)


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
                pool_pre_ping=True,
            )
            _register_pool_events(_engine)
        return _engine
