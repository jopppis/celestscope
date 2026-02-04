"""Test refresh token."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from celestscope_backend.core import security
from celestscope_backend.core.config import settings
from celestscope_backend.db.user import create_user
from celestscope_backend.models.refresh_token import RefreshToken
from celestscope_backend.models.user import UserCreate, UserRole
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


def test_get_access_token_returns_refresh_token(client: TestClient) -> None:
    """Test login returns both access and refresh tokens."""
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    tokens = r.json()
    assert r.status_code == 200
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    assert tokens["refresh_token"]


def test_refresh_token_rotation(client: TestClient, db_session: Session) -> None:
    """Test valid refresh token rotates and returns new tokens."""
    # 1. Create user and login
    email = random_email()
    password = random_lower_string()
    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    create_user(session=db_session, user_create=user_create)

    login_data = {"username": email, "password": password}
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    first_refresh_token = r.json()["refresh_token"]

    # 2. Use refresh token
    r_refresh = client.post(
        f"{settings.API_V1_STR}/login/refresh-token",
        json={"refresh_token": first_refresh_token},
    )
    assert r_refresh.status_code == 200
    new_tokens = r_refresh.json()
    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"]
    assert new_tokens["refresh_token"] != first_refresh_token

    # 3. Verify database state
    # Old token should be marked used
    old_hash = security.get_token_hash(first_refresh_token)
    old_db_token = db_session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == old_hash)
    ).first()
    assert old_db_token.used_at is not None

    # New token should exist and link to family
    new_hash = security.get_token_hash(new_tokens["refresh_token"])
    new_db_token = db_session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == new_hash)
    ).first()
    assert new_db_token.used_at is None
    assert new_db_token.family_id == old_db_token.family_id
    assert new_db_token.parent_token_id == old_db_token.id


def test_refresh_token_reuse_detection(client: TestClient, db_session: Session) -> None:
    """Test detecting reused old token invalidates family."""
    # 1. Create user and login
    email = random_email()
    password = random_lower_string()
    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    create_user(session=db_session, user_create=user_create)

    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    token_a = r.json()["refresh_token"]

    # 2. Rotate token A -> B
    r = client.post(
        f"{settings.API_V1_STR}/login/refresh-token", json={"refresh_token": token_a}
    )
    token_b = r.json()["refresh_token"]

    # 3. Rotate token B -> C (Family grows)
    r = client.post(
        f"{settings.API_V1_STR}/login/refresh-token", json={"refresh_token": token_b}
    )
    token_c = r.json()["refresh_token"]

    # 4. Attacker tries to reuse Token A (which is already used)
    r_reuse = client.post(
        f"{settings.API_V1_STR}/login/refresh-token", json={"refresh_token": token_a}
    )
    assert r_reuse.status_code == 401
    assert "invalidated" in r_reuse.json()["detail"]

    # 5. Verify ENTIRE family is revoked
    # Token C (the latest valid one) should now be revoked
    c_hash = security.get_token_hash(token_c)
    c_db_token = db_session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == c_hash)
    ).first()
    assert c_db_token.revoked_at is not None

    # 6. Legitimate user trying to use Token C fails
    r_legit = client.post(
        f"{settings.API_V1_STR}/login/refresh-token", json={"refresh_token": token_c}
    )
    assert r_legit.status_code == 401
    assert "invalidated" in r_legit.json()["detail"]


def test_refresh_token_expired(client: TestClient, db_session: Session) -> None:
    """Test expired refresh token is rejected."""
    # 1. Create user and login
    email = random_email()
    password = random_lower_string()
    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    # 2. Manually create an expired token
    refresh_token = security.create_refresh_token()
    refresh_token_hash = security.get_token_hash(refresh_token)

    db_token = RefreshToken(
        token_hash=refresh_token_hash,
        user_id=user.id,
        expires_at=datetime.now(UTC) - timedelta(days=1),  # Expired yesterday
    )
    db_session.add(db_token)
    db_session.commit()

    # 3. Try to use it
    r = client.post(
        f"{settings.API_V1_STR}/login/refresh-token",
        json={"refresh_token": refresh_token},
    )
    assert r.status_code == 401
    assert r.json()["detail"] == "Refresh token expired"


def test_refresh_token_invalid_string(client: TestClient) -> None:
    """Test garbage string rejected."""
    r = client.post(
        f"{settings.API_V1_STR}/login/refresh-token",
        json={"refresh_token": "invalid_token_string"},
    )
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid refresh token"
