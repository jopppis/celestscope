"""Pytest configuration and fixtures."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlmodel import Session
from testcontainers.postgres import PostgresContainer

from skyglass_backend.core.config import settings
from skyglass_backend.core.db import get_engine, init_db
from skyglass_backend.main import skyglass_backend
from skyglass_backend.tests.utils.user import authentication_token_from_email
from skyglass_backend.tests.utils.utils import get_superuser_token_headers

postgres = PostgresContainer("postgres:17")


@pytest.fixture(scope="session", autouse=True)
def db_session() -> Generator[Session]:
    postgres.start()

    # Update settings to point to test database
    settings.POSTGRES_SERVER = postgres.get_container_host_ip()
    settings.POSTGRES_PORT = postgres.get_exposed_port(5432)
    settings.POSTGRES_USER = postgres.username
    settings.POSTGRES_PASSWORD = postgres.password
    settings.POSTGRES_DB = postgres.dbname

    # add initial superuser for tests
    settings.FIRST_SUPERUSER = "superuser@skyglass.com"
    settings.FIRST_SUPERUSER_PASSWORD = "secrettestpw"  # noqa: S105
    settings.SECRET_KEY = "secrettestkey"  # noqa: S105

    # Run Alembic migrations to create tables and triggers
    engine = get_engine()
    alembic_cfg = Config(str(Path(__file__).parents[4] / "alembic.ini"))
    alembic_cfg.set_main_option(
        "script_location", str(Path(__file__).parents[1] / "alembic")
    )
    command.upgrade(alembic_cfg, "head")

    # Create initial data (superuser)
    with Session(engine) as session:
        init_db(session)
        yield session

    postgres.stop()


@pytest.fixture(scope="module")
def client() -> Generator[TestClient]:
    with TestClient(skyglass_backend) as c:
        yield c


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture(scope="module")
def normal_user_token_headers(
    client: TestClient, db_session: Session
) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=settings.EMAIL_TEST_USER, db_session=db_session
    )
