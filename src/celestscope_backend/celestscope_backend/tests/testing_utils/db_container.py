"""Pytest configuration and fixtures."""

import docker
from testcontainers.postgres import PostgresContainer

from celestscope_backend.core.config import settings

# Configuration
POSTGRES_IMAGE = "postgis/postgis:18-3.6@sha256:d081cbea8d605b2c5b70c213bc58ffd5f300aa3095410fae9bbc77279e09bcab"
CONTAINER_NAME = "celestscope-testing-postgres-persistent"


class PersistentPostgresContainer:
    """Persistent DB container for testing.

    Tests normally run with Postgres container on Testcontainers but for
    development Testcontainers is very slow due to long container startup time.
    Speed up the testing in development by keeping the DB container running all
    the time.

    This should not be used on CI.

    This class is a wrapper that mimics PostgresContainer interface but uses a
    persistent Docker container. Testcontainers for Java has an experimental
    `withReuse` parameter which should accomplish the same thing when it lands
    to Python.
    """

    def __init__(self, image: str, container_name: str):
        """Initialize persistent postgres container."""
        self.image = image
        self.container_name = container_name
        self.client = docker.from_env()
        self.container = None
        self.username = "test"
        self.password = "test"
        self.dbname = "test"

    def start(self):
        """Start or reuse existing container."""
        # Check if container already exists
        try:
            self.container = self.client.containers.get(self.container_name)
            if self.container.status != "running":
                self.container.start()
                self._wait_for_ready(extra_wait_at_end=False)
        except docker.errors.NotFound:
            # Create new container
            self.container = self.client.containers.run(
                self.image,
                name=self.container_name,
                ports={"5432/tcp": None},  # Random host port
                environment={
                    "POSTGRES_USER": self.username,
                    "POSTGRES_PASSWORD": self.password,
                    "POSTGRES_DB": self.dbname,
                },
                detach=True,
                remove=False,
            )
            self._wait_for_ready(True)

    def _wait_for_ready(self, extra_wait_at_end: bool):
        """Wait for PostgreSQL to be ready to accept connections."""
        import time

        max_attempts = 30
        for _ in range(max_attempts):
            result = self.container.exec_run(
                f"pg_isready -U {self.username} -d {self.dbname}"
            )
            if result.exit_code == 0:
                if extra_wait_at_end:
                    # wait a second before proceeding to avoid issues
                    time.sleep(5)
                return
            time.sleep(1)
        raise TimeoutError("PostgreSQL did not become ready in time")

    def get_container_host_ip(self) -> str:
        """Get the host IP (localhost for Docker containers)."""
        return "localhost"

    def get_exposed_port(self, port: int) -> int:
        """Get the exposed host port for the given container port."""
        self.container.reload()
        port_bindings = self.container.attrs["NetworkSettings"]["Ports"]
        return int(port_bindings[f"{port}/tcp"][0]["HostPort"])

    def stop(self):
        """Don't actually stop the container - leave it running for reuse."""
        pass  # Intentionally do nothing


# Choose the appropriate container based on environment
if settings.USE_PERSISTENT_TEST_DB_CONTAINER:
    postgres = PersistentPostgresContainer(POSTGRES_IMAGE, CONTAINER_NAME)
else:
    postgres = PostgresContainer(POSTGRES_IMAGE)
