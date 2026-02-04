"""Set initial data for the database."""

from sqlmodel import Session

from celestscope_backend.core.logging import configure_logging, get_logger
from celestscope_backend.db import get_engine, init

configure_logging()
logger = get_logger(__name__)


def initialize_database() -> None:
    """Initialize the database with initial data."""
    with Session(get_engine()) as session:
        init.init_db(session)


def main() -> None:
    """Main entry point."""
    logger.info("creating initial data")
    initialize_database()
    logger.info("initial data created")


if __name__ == "__main__":
    main()
