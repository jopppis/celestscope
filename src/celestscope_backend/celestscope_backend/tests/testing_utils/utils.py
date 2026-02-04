"""Test utility functions."""

import random
import string

from fastapi.testclient import TestClient

from celestscope_backend.core.config import settings


def random_lower_string() -> str:
    """Generate random lowercase string."""
    return "".join(random.choices(string.ascii_lowercase, k=32))  # noqa: S311


def random_email() -> str:
    """Generate random email address."""
    return f"{random_lower_string()}@{random_lower_string()}.com"


def get_superuser_token_headers(client: TestClient) -> dict[str, str]:
    """Get authorization headers for superuser."""
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    tokens = r.json()
    a_token = tokens["access_token"]
    return {"Authorization": f"Bearer {a_token}"}
