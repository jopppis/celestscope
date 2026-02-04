"""Pre-start script for the backend."""

import logging

from sqlalchemy import Engine
from sqlmodel import Session, select
from tenacity import after_log, before_log, retry, stop_after_attempt, wait_fixed

from celestscope_backend.core.logging import configure_logging, get_logger
from celestscope_backend.db import get_engine

configure_logging()
logger = get_logger(__name__)
stdlib_logger = logging.getLogger(__name__)

max_tries = 60 * 5  # 5 minutes
wait_seconds = 1


@retry(
    stop=stop_after_attempt(max_tries),
    wait=wait_fixed(wait_seconds),
    before=before_log(stdlib_logger, logging.INFO),
    after=after_log(stdlib_logger, logging.WARN),
)
def init(db_engine: Engine) -> None:
    """Wait for the database to be ready."""
    try:
        with Session(db_engine) as session:
            # Try to create session to check if DB is awake
            session.exec(select(1))
    except Exception:
        logger.exception("database startup error")
        raise


def main() -> None:
    """Main entry point."""
    logger.info("initializing service")
    init(get_engine())
    logger.info("service finished initializing")


if __name__ == "__main__":
    main()
