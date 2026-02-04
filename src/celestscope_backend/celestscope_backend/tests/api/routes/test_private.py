"""Tests for private API routes."""

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from celestscope_backend.core.config import settings
from celestscope_backend.models.user import User


def test_create_user(client: TestClient, db_session: Session) -> None:
    r = client.post(
        f"{settings.API_V1_STR}/private/users/",
        json={
            "email": "pollo@listo.com",
            "password": "password123",
            "full_name": "Pollo Listo",
        },
    )

    assert r.status_code == 200

    data = r.json()

    user = db_session.exec(select(User).where(User.id == data["id"])).first()

    assert user
    assert user.email == "pollo@listo.com"
    assert user.full_name == "Pollo Listo"
