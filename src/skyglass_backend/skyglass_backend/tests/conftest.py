"""Pytest configuration and fixtures."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlmodel import Session
from testcontainers.postgres import PostgresContainer

from skyglass_backend.core.config import settings
from skyglass_backend.db import get_engine, init
from skyglass_backend.main import skyglass_backend
from skyglass_backend.tests.testing_utils.user import authentication_token_from_email
from skyglass_backend.tests.testing_utils.utils import get_superuser_token_headers

postgres = PostgresContainer("postgis/postgis:18-3.6")


@pytest.fixture(scope="session", autouse=True)
def _database_setup() -> Generator[None]:
    """Session-scoped fixture to set up the test database once."""
    postgres.start()

    # Update settings to point to test database
    settings.POSTGRES_SERVER = postgres.get_container_host_ip()
    settings.POSTGRES_PORT = postgres.get_exposed_port(5432)
    settings.POSTGRES_USER = postgres.username
    settings.POSTGRES_PASSWORD = postgres.password
    settings.POSTGRES_DB = postgres.dbname

    # add initial superuser for tests
    settings.FIRST_SUPERUSER = "superuser@skyglass.com"
    settings.FIRST_SUPERUSER_PASSWORD = "secrettestpw"
    settings.SECRET_KEY = "secrettestkey"

    # Run Alembic migrations to create tables and triggers
    engine = get_engine()
    alembic_cfg = Config(str(Path(__file__).parents[4] / "alembic.ini"))
    alembic_cfg.set_main_option(
        "script_location", str(Path(__file__).parents[1] / "alembic")
    )
    command.upgrade(alembic_cfg, "head")

    # Create initial data (superuser)
    with Session(engine) as session:
        init.init_db(session)

    yield

    postgres.stop()


def _clean_tables(existing_session: Session) -> None:
    """Truncate non-user tables.

    This ensures each database test starts with a clean slate,
    preventing test pollution from committed data in other tests.

    Exceptions to deletion are users, alembic_version and spatial_ref_sys.
    """
    result = existing_session.exec(
        text("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
            AND tablename NOT IN ('users', 'alembic_version', 'spatial_ref_sys')
        """)
    )
    tables = [row[0] for row in result]

    if tables:
        tables_str = ", ".join(tables)
        existing_session.exec(text(f"TRUNCATE TABLE {tables_str} CASCADE"))
        existing_session.commit()


@pytest.fixture
def db_session(_database_setup: None) -> Generator[Session]:
    """Function-scoped fixture that provides a fresh session for each test."""
    engine = get_engine()
    with Session(engine) as session:
        yield session
        session.rollback()  # Rollback any uncommitted changes
        _clean_tables(session)


@pytest.fixture(scope="module")
def client() -> Generator[TestClient]:
    with TestClient(skyglass_backend) as c:
        yield c


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture
def normal_user_token_headers(
    client: TestClient, db_session: Session
) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=settings.EMAIL_TEST_USER, db_session=db_session
    )
