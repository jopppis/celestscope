"""Set initial data for the database."""

import logging

from sqlmodel import Session

from skyglass_backend.core.db import get_engine, init_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init() -> None:
    """Initialize the database with initial data."""
    with Session(get_engine()) as session:
        init_db(session)


def main() -> None:
    """Main entry point."""
    logger.info("Creating initial data")
    init()
    logger.info("Initial data created")


if __name__ == "__main__":
    main()
