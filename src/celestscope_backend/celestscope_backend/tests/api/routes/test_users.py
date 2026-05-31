"""Tests for user API routes."""

import uuid
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, func, select

from celestscope_backend import db
from celestscope_backend.core.config import settings
from celestscope_backend.core.security import verify_password
from celestscope_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Notification,
    Scene,
    SceneImage,
)
from celestscope_backend.models.export_audit import DataExport, ExportType
from celestscope_backend.models.user import User, UserCreate, UserRole
from celestscope_backend.tests.testing_utils.constants import (
    EMAIL_TEST_USER,
    TEST_GEOMETRY,
)
from celestscope_backend.tests.testing_utils.user import (
    authentication_token_from_email,
)
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


def test_get_users_superuser_me(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.get(f"{settings.API_V1_STR}/users/me", headers=superuser_token_headers)
    current_user = r.json()
    assert current_user
    assert current_user["is_active"]
    assert current_user["role"] == UserRole.ADMIN.value
    assert current_user["email"] == settings.FIRST_SUPERUSER


def test_get_users_normal_user_me(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    r = client.get(f"{settings.API_V1_STR}/users/me", headers=normal_user_token_headers)
    current_user = r.json()
    assert current_user
    assert current_user["is_active"]
    assert current_user["role"] == UserRole.FREE.value
    assert current_user["email"] == EMAIL_TEST_USER


def _create_scene_with_platform_for_user(
    db_session: Session, *, user_id: uuid.UUID, satellite_platform: str
) -> None:
    monitoring = Monitoring(
        user_id=user_id,
        monitoring_type=MonitoringType.IMAGE_ONLY,
        name=f"Platform Monitoring {random_lower_string()}",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        name=f"Platform AOI {random_lower_string()}",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    scene = Scene(
        datatake_id=f"PLATFORM-DATAKE-{random_lower_string()}",
        monitoring_aoi_id=aoi.id,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()

    image = Image(
        product_id=f"PLATFORM-IMAGE-{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/platform_image.tif",
        satellite_platform=satellite_platform,
    )
    db_session.add(image)
    db_session.flush()

    db_session.add(SceneImage(scene_id=scene.id, image_id=image.id))
    db_session.commit()


def _create_user_scene_with_platform(
    db_session: Session, *, satellite_platform: str
) -> None:
    user = db.user.get_user_by_email(session=db_session, email=EMAIL_TEST_USER)
    assert user is not None
    _create_scene_with_platform_for_user(
        db_session, user_id=user.id, satellite_platform=satellite_platform
    )


def test_get_satellite_platforms_returns_sorted_unique_values(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test user satellite platform list is unique and sorted."""
    _create_user_scene_with_platform(db_session, satellite_platform="sentinel-2b")
    _create_user_scene_with_platform(db_session, satellite_platform="landsat-8")

    response = client.get(
        f"{settings.API_V1_STR}/users/me/satellite-platforms",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    assert response.json() == ["landsat-8", "sentinel-2b"]


def test_get_satellite_platforms_includes_unlinked_images(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test user satellite platform list excludes images not linked to user scenes."""
    _create_user_scene_with_platform(db_session, satellite_platform="sentinel-2b")

    image = Image(
        product_id=f"GLOBAL-PLATFORM-{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/global_platform.tif",
        satellite_platform="radarsat-2",
    )
    db_session.add(image)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/users/me/satellite-platforms",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    assert "sentinel-2b" in response.json()
    assert "radarsat-2" not in response.json()


def test_get_satellite_platforms_excludes_other_users_platforms(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test user satellite platform list excludes platforms from other users."""
    user = db.user.get_user_by_email(session=db_session, email=EMAIL_TEST_USER)
    assert user is not None

    _create_scene_with_platform_for_user(
        db_session, user_id=user.id, satellite_platform="sentinel-2b"
    )

    other_user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
        is_verified=True,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    _create_scene_with_platform_for_user(
        db_session, user_id=other_user.id, satellite_platform="other-user-platform"
    )

    response = client.get(
        f"{settings.API_V1_STR}/users/me/satellite-platforms",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    assert "sentinel-2b" in response.json()
    assert "other-user-platform" not in response.json()


def test_create_user_new_email(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    with (
        patch(
            "celestscope_backend.api.routes.users.utils.email.send_email",
            return_value=None,
        ),
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch(
            "celestscope_backend.core.config.settings.SMTP_USER", "admin@example.com"
        ),
    ):
        username = random_email()
        password = random_lower_string()
        data = {"email": username, "password": password}
        r = client.post(
            f"{settings.API_V1_STR}/users/",
            headers=superuser_token_headers,
            json=data,
        )
        assert 200 <= r.status_code < 300
        created_user = r.json()
        user = db.user.get_user_by_email(session=db_session, email=username)
        assert user
        assert user.email == created_user["email"]


def test_get_existing_user(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = db.user.create_user(session=db_session, user_create=user_in)
    user_id = user.id
    r = client.get(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=superuser_token_headers,
    )
    assert 200 <= r.status_code < 300
    api_user = r.json()
    existing_user = db.user.get_user_by_email(session=db_session, email=username)
    assert existing_user
    assert existing_user.email == api_user["email"]


def test_get_existing_user_current_user(
    client: TestClient, db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password, is_verified=True)
    user = db.user.create_user(session=db_session, user_create=user_in)
    user_id = user.id

    login_data = {
        "username": username,
        "password": password,
    }
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    tokens = r.json()
    a_token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}

    r = client.get(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=headers,
    )
    assert 200 <= r.status_code < 300
    api_user = r.json()
    existing_user = db.user.get_user_by_email(session=db_session, email=username)
    assert existing_user
    assert existing_user.email == api_user["email"]


def test_get_existing_user_permissions_error(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    r = client.get(
        f"{settings.API_V1_STR}/users/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403
    assert r.json() == {"detail": "The user doesn't have enough privileges"}


def test_create_user_existing_username(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    db.user.create_user(session=db_session, user_create=user_in)
    data = {"email": username, "password": password}
    r = client.post(
        f"{settings.API_V1_STR}/users/",
        headers=superuser_token_headers,
        json=data,
    )
    created_user = r.json()
    assert r.status_code == 400
    assert "_id" not in created_user


def test_create_user_by_normal_user(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    username = random_email()
    password = random_lower_string()
    data = {"email": username, "password": password}
    r = client.post(
        f"{settings.API_V1_STR}/users/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 403


def test_retrieve_users(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    db.user.create_user(session=db_session, user_create=user_in)

    username2 = random_email()
    password2 = random_lower_string()
    user_in2 = UserCreate(email=username2, password=password2)
    db.user.create_user(session=db_session, user_create=user_in2)

    r = client.get(f"{settings.API_V1_STR}/users/", headers=superuser_token_headers)
    all_users = r.json()

    assert len(all_users["data"]) > 1
    assert "count" in all_users
    for item in all_users["data"]:
        assert "email" in item


def _create_users_for_list_filters(db_session: Session) -> tuple[str, dict[str, User]]:
    token = random_lower_string()
    user_creates = {
        "alpha_free_active": UserCreate(
            email=f"{token}-alpha@example.com",
            password=random_lower_string(),
            role=UserRole.FREE,
            full_name=f"Filter {token} Alpha",
            is_active=True,
        ),
        "bravo_admin_active": UserCreate(
            email=f"{token}-bravo@example.com",
            password=random_lower_string(),
            role=UserRole.ADMIN,
            full_name=f"Filter {token} Bravo",
            is_active=True,
        ),
        "charlie_admin_inactive": UserCreate(
            email=f"{token}-charlie@example.com",
            password=random_lower_string(),
            role=UserRole.ADMIN,
            full_name=f"Filter {token} Charlie",
            is_active=False,
        ),
    }
    created_users = {
        key: db.user.create_user(session=db_session, user_create=user_create)
        for key, user_create in user_creates.items()
    }
    return token, created_users


def test_retrieve_users_filter_by_search(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test users listing filtered by search term."""
    token, created_users = _create_users_for_list_filters(db_session)

    search_response = client.get(
        f"{settings.API_V1_STR}/users/?search={token}-alpha",
        headers=superuser_token_headers,
    )
    assert search_response.status_code == 200
    search_data = search_response.json()
    assert search_data["count"] == 1
    assert search_data["data"][0]["id"] == str(created_users["alpha_free_active"].id)


def test_retrieve_users_filter_by_role(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test users listing filtered by role."""
    token, created_users = _create_users_for_list_filters(db_session)

    role_response = client.get(
        f"{settings.API_V1_STR}/users/?search={token}&role=ADMIN",
        headers=superuser_token_headers,
    )
    assert role_response.status_code == 200
    role_data = role_response.json()
    assert role_data["count"] == 2
    assert all(user["role"] == "ADMIN" for user in role_data["data"])
    assert {user["id"] for user in role_data["data"]} == {
        str(created_users["bravo_admin_active"].id),
        str(created_users["charlie_admin_inactive"].id),
    }


def test_retrieve_users_filter_by_is_active(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test users listing filtered by active status."""
    token, created_users = _create_users_for_list_filters(db_session)

    status_response = client.get(
        f"{settings.API_V1_STR}/users/?search={token}&is_active=false",
        headers=superuser_token_headers,
    )
    assert status_response.status_code == 200
    status_data = status_response.json()
    assert status_data["count"] == 1
    assert all(not user["is_active"] for user in status_data["data"])
    assert status_data["data"][0]["id"] == str(
        created_users["charlie_admin_inactive"].id
    )


def test_retrieve_users_sort_by_full_name(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test users listing sorted by full name."""
    token, _ = _create_users_for_list_filters(db_session)

    sort_response = client.get(
        f"{settings.API_V1_STR}/users/?search={token}&sort_by=full_name&sort_order=asc",
        headers=superuser_token_headers,
    )
    assert sort_response.status_code == 200
    sort_data = sort_response.json()
    names = [user["full_name"] for user in sort_data["data"]]
    assert names == [
        f"Filter {token} Alpha",
        f"Filter {token} Bravo",
        f"Filter {token} Charlie",
    ]


def test_update_user_me(
    client: TestClient, normal_user_token_headers: dict[str, str], db_session: Session
) -> None:
    full_name = "Updated Name"
    email = random_email()
    data = {"full_name": full_name, "email": email}
    r = client.patch(
        f"{settings.API_V1_STR}/users/me",
        headers=normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 200
    updated_user = r.json()
    assert updated_user["email"] == email
    assert updated_user["full_name"] == full_name

    user_query = select(User).where(User.email == email)
    user_db = db_session.exec(user_query).first()
    assert user_db
    assert user_db.email == email
    assert user_db.full_name == full_name


def test_update_password_me(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    new_password = random_lower_string()
    data = {
        "current_password": settings.FIRST_SUPERUSER_PASSWORD,
        "new_password": new_password,
    }
    r = client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    updated_user = r.json()
    assert updated_user["message"] == "Password updated successfully"

    user_query = select(User).where(User.email == settings.FIRST_SUPERUSER)
    user_db = db_session.exec(user_query).first()
    assert user_db
    assert user_db.email == settings.FIRST_SUPERUSER
    assert verify_password(new_password, user_db.hashed_password)

    # Revert to the old password to keep consistency in test
    old_data = {
        "current_password": new_password,
        "new_password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=superuser_token_headers,
        json=old_data,
    )
    db_session.refresh(user_db)

    assert r.status_code == 200
    assert verify_password(settings.FIRST_SUPERUSER_PASSWORD, user_db.hashed_password)


def test_update_password_me_incorrect_password(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    new_password = random_lower_string()
    data = {"current_password": new_password, "new_password": new_password}
    r = client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 400
    updated_user = r.json()
    assert updated_user["detail"] == "Incorrect password"


def test_update_user_me_email_exists(
    client: TestClient, normal_user_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = db.user.create_user(session=db_session, user_create=user_in)

    data = {"email": user.email}
    r = client.patch(
        f"{settings.API_V1_STR}/users/me",
        headers=normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "User with this email already exists"


def test_update_password_me_same_password_error(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {
        "current_password": settings.FIRST_SUPERUSER_PASSWORD,
        "new_password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 400
    updated_user = r.json()
    assert (
        updated_user["detail"] == "New password cannot be the same as the current one"
    )


def test_register_user(client: TestClient, db_session: Session) -> None:
    username = random_email()
    password = random_lower_string()
    full_name = random_lower_string()
    data = {"email": username, "password": password, "full_name": full_name}
    r = client.post(
        f"{settings.API_V1_STR}/users/signup",
        json=data,
    )
    assert r.status_code == 200
    response = r.json()
    assert response["message"] == "Please check your email to verify your account"

    user_query = select(User).where(User.email == username)
    user_db = db_session.exec(user_query).first()
    assert user_db
    assert user_db.email == username
    assert user_db.full_name == full_name
    assert user_db.is_verified is False
    assert verify_password(password, user_db.hashed_password)


def test_register_user_returns_error_when_email_cap_exceeded(
    client: TestClient,
) -> None:
    """Email cap failures are surfaced to users."""
    data = {
        "email": random_email(),
        "password": random_lower_string(),
        "full_name": random_lower_string(),
    }

    with (
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch(
            "celestscope_backend.core.config.settings.EMAILS_FROM_EMAIL",
            "from@example.com",
        ),
        patch(
            "celestscope_backend.core.config.settings.EMAIL_GLOBAL_RATE_LIMIT_PER_HOUR",
            0,
        ),
    ):
        r = client.post(f"{settings.API_V1_STR}/users/signup", json=data)

    assert r.status_code == 429
    assert r.json()["detail"] == (
        "Email sending is temporarily unavailable. Please try again later."
    )


def test_register_user_already_exists_returns_same_message(client: TestClient) -> None:
    """Existing users get same response to prevent email enumeration."""
    password = random_lower_string()
    full_name = random_lower_string()
    data = {
        "email": settings.FIRST_SUPERUSER,
        "password": password,
        "full_name": full_name,
    }
    r = client.post(
        f"{settings.API_V1_STR}/users/signup",
        json=data,
    )
    assert r.status_code == 200
    assert r.json()["message"] == "Please check your email to verify your account"


def test_signup_rate_limit_exceeded(client: TestClient) -> None:
    """Test rate limiting on signup endpoint."""
    for i in range(6):
        data = {
            "email": f"test{i}@example.com",
            "password": "testpassword123",
            "full_name": "Test User",
        }
        r = client.post(f"{settings.API_V1_STR}/users/signup", json=data)
        if i < 5:
            assert r.status_code == 200, f"Request {i + 1} failed with {r.status_code}"
        else:
            assert r.status_code == 429, (
                f"Expected 429 on request {i + 1}, got {r.status_code}"
            )


def test_register_user_registration_disabled(
    client: TestClient, db_session: Session
) -> None:
    """Test that registration returns 403 when disabled."""
    from celestscope_backend.models import SystemSettings

    system_settings = db_session.get(SystemSettings, 1)
    assert system_settings is not None
    system_settings.registration_enabled = False
    db_session.add(system_settings)
    db_session.commit()

    try:
        username = random_email()
        password = random_lower_string()
        data = {"email": username, "password": password, "full_name": "Test User"}
        r = client.post(f"{settings.API_V1_STR}/users/signup", json=data)
        assert r.status_code == 403
        assert r.json()["detail"] == "Registration is currently disabled"
    finally:
        system_settings.registration_enabled = True
        db_session.add(system_settings)
        db_session.commit()


def test_get_registration_status_enabled(
    client: TestClient, db_session: Session
) -> None:
    """Test registration status endpoint when enabled."""
    r = client.get(f"{settings.API_V1_STR}/users/registration-status")
    assert r.status_code == 200
    data = r.json()
    assert data["registration_enabled"] is True
    assert data["message"] == "Registration is enabled"


def test_get_registration_status_disabled(
    client: TestClient, db_session: Session
) -> None:
    """Test registration status endpoint when disabled."""
    from celestscope_backend.models import SystemSettings

    system_settings = db_session.get(SystemSettings, 1)
    assert system_settings is not None
    system_settings.registration_enabled = False
    db_session.add(system_settings)
    db_session.commit()

    try:
        r = client.get(f"{settings.API_V1_STR}/users/registration-status")
        assert r.status_code == 200
        data = r.json()
        assert data["registration_enabled"] is False
        assert data["message"] == "Registration is disabled"
    finally:
        system_settings.registration_enabled = True
        db_session.add(system_settings)
        db_session.commit()


def test_update_user(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = db.user.create_user(session=db_session, user_create=user_in)

    data = {"full_name": "Updated_full_name"}
    r = client.patch(
        f"{settings.API_V1_STR}/users/{user.id}",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    updated_user = r.json()

    assert updated_user["full_name"] == "Updated_full_name"

    user_query = select(User).where(User.email == username)
    user_db = db_session.exec(user_query).first()
    db_session.refresh(user_db)
    assert user_db
    assert user_db.full_name == "Updated_full_name"


def test_update_user_not_exists(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    data = {"full_name": "Updated_full_name"}
    r = client.patch(
        f"{settings.API_V1_STR}/users/{uuid.uuid4()}",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "The user with this id does not exist in the system"


def test_update_user_email_exists(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = db.user.create_user(session=db_session, user_create=user_in)

    username2 = random_email()
    password2 = random_lower_string()
    user_in2 = UserCreate(email=username2, password=password2)
    user2 = db.user.create_user(session=db_session, user_create=user_in2)

    data = {"email": user2.email}
    r = client.patch(
        f"{settings.API_V1_STR}/users/{user.id}",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "User with this email already exists"


def test_delete_user_me(client: TestClient, db_session: Session) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password, is_verified=True)
    user = db.user.create_user(session=db_session, user_create=user_in)
    user_id = user.id

    login_data = {
        "username": username,
        "password": password,
    }
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
    tokens = r.json()
    a_token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}

    r = client.delete(
        f"{settings.API_V1_STR}/users/me",
        headers=headers,
    )
    assert r.status_code == 200
    deleted_user = r.json()
    assert deleted_user["message"] == "User deleted successfully"
    result = db_session.exec(select(User).where(User.id == user_id)).first()
    assert result is None

    user_query = select(User).where(User.id == user_id)
    user_db = db_session.exec(user_query).first()
    assert user_db is None


def test_delete_user_me_as_superuser(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.delete(
        f"{settings.API_V1_STR}/users/me",
        headers=superuser_token_headers,
    )
    assert r.status_code == 403
    response = r.json()
    assert response["detail"] == "Admin users are not allowed to delete themselves"


def test_delete_user_super_user(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = db.user.create_user(session=db_session, user_create=user_in)
    user_id = user.id
    r = client.delete(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    deleted_user = r.json()
    assert deleted_user["message"] == "User deleted successfully"
    result = db_session.exec(select(User).where(User.id == user_id)).first()
    assert result is None


def test_delete_user_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    r = client.delete(
        f"{settings.API_V1_STR}/users/{uuid.uuid4()}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "User not found"


def test_delete_user_current_super_user_error(
    client: TestClient, superuser_token_headers: dict[str, str], db_session: Session
) -> None:
    super_user = db.user.get_user_by_email(
        session=db_session, email=settings.FIRST_SUPERUSER
    )
    assert super_user
    user_id = super_user.id

    r = client.delete(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=superuser_token_headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Admin users are not allowed to delete themselves"


def test_delete_user_without_privileges(
    client: TestClient, normal_user_token_headers: dict[str, str], db_session: Session
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = db.user.create_user(session=db_session, user_create=user_in)

    r = client.delete(
        f"{settings.API_V1_STR}/users/{user.id}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "The user doesn't have enough privileges"


def test_user_timestamps_in_api_response(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test that created_at and updated_at appear in API responses."""
    r = client.get(f"{settings.API_V1_STR}/users/me", headers=normal_user_token_headers)
    assert r.status_code == 200
    user_data = r.json()
    assert "created_at" in user_data
    assert "updated_at" in user_data
    assert user_data["created_at"] is not None
    assert user_data["updated_at"] is not None


@pytest.mark.parametrize(
    ("update_data", "expected_values"),
    [
        (
            {
                "email_notifications_enabled": False,
                "email_notification_frequency": "DAILY_DIGEST",
            },
            {
                "email_notifications_enabled": False,
                "email_notification_frequency": "DAILY_DIGEST",
            },
        ),
        (
            {"email_notifications_enabled": True},
            {"email_notifications_enabled": True},
        ),
        (
            {"email_notification_frequency": "WEEKLY_DIGEST"},
            {"email_notification_frequency": "WEEKLY_DIGEST"},
        ),
    ],
)
def test_update_user_preferences(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
    update_data: dict,
    expected_values: dict,
) -> None:
    """Test updating user notification preferences."""
    from celestscope_backend.models.user import EmailNotificationFrequency

    r = client.patch(
        f"{settings.API_V1_STR}/users/me/preferences",
        headers=normal_user_token_headers,
        json=update_data,
    )
    assert r.status_code == 200
    updated_user = r.json()

    for key, expected_value in expected_values.items():
        assert updated_user[key] == expected_value

    user_query = select(User).where(User.email == EMAIL_TEST_USER)
    user_db = db_session.exec(user_query).first()
    db_session.refresh(user_db)
    assert user_db

    for key, expected_value in expected_values.items():
        if key == "email_notification_frequency":
            assert (
                user_db.email_notification_frequency
                == EmailNotificationFrequency[expected_value]
            )
        else:
            assert getattr(user_db, key) == expected_value


def test_unsubscribe_user(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test unsubscribing a user from all email notifications."""
    from celestscope_backend.utils import token as token_utils

    # Ensure user has email notifications enabled
    test_user.email_notifications_enabled = True
    db_session.add(test_user)
    db_session.commit()

    unsubscribe_token = token_utils.generate_unsubscribe_token(test_user.id)
    r = client.post(
        f"{settings.API_V1_STR}/users/unsubscribe/{unsubscribe_token}",
    )
    assert r.status_code == 200
    assert "unsubscribed" in r.json()["message"].lower()

    # Verify user's email notifications are disabled
    db_session.refresh(test_user)
    assert test_user.email_notifications_enabled is False


def test_unsubscribe_user_invalid_token(client: TestClient) -> None:
    """Test unsubscribing with an invalid token."""
    invalid_token = "invalid.token.here"
    r = client.post(f"{settings.API_V1_STR}/users/unsubscribe/{invalid_token}")
    assert r.status_code == 400
    assert "invalid" in r.json()["detail"].lower()


def test_unsubscribe_monitoring(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test unsubscribing from a specific monitoring's email notifications."""
    from celestscope_backend.utils import token as token_utils

    # Ensure monitoring has email notifications enabled
    test_monitoring.email_notifications_enabled = True
    db_session.add(test_monitoring)
    db_session.commit()

    unsubscribe_token = token_utils.generate_monitoring_unsubscribe_token(
        test_user.id, test_monitoring.id
    )
    r = client.post(
        f"{settings.API_V1_STR}/users/monitorings/unsubscribe/{unsubscribe_token}",
    )
    assert r.status_code == 200
    assert "unsubscribed" in r.json()["message"].lower()
    assert test_monitoring.name in r.json()["message"]

    # Verify monitoring's email notifications are disabled
    db_session.refresh(test_monitoring)
    assert test_monitoring.email_notifications_enabled == False


def test_unsubscribe_monitoring_invalid_token(client: TestClient) -> None:
    """Test unsubscribing from monitoring with an invalid token."""
    invalid_token = "invalid.token.here"
    r = client.post(
        f"{settings.API_V1_STR}/users/monitorings/unsubscribe/{invalid_token}"
    )
    assert r.status_code == 400
    assert "invalid" in r.json()["detail"].lower()


def test_unsubscribe_monitoring_nonexistent_monitoring(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test unsubscribing from a non-existent monitoring."""
    import uuid

    from celestscope_backend.utils import token as token_utils

    nonexistent_monitoring_id = uuid.uuid4()
    unsubscribe_token = token_utils.generate_monitoring_unsubscribe_token(
        test_user.id, nonexistent_monitoring_id
    )
    r = client.post(
        f"{settings.API_V1_STR}/users/monitorings/unsubscribe/{unsubscribe_token}",
    )
    assert r.status_code == 404
    assert "monitoring" in r.json()["detail"].lower()


def test_get_user_stats_empty(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test getting user statistics with no data."""
    r = client.get(
        f"{settings.API_V1_STR}/users/me/stats",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    stats = r.json()
    assert stats["total_monitorings"] == 0
    assert stats["active_monitorings"] == 0
    assert stats["total_scenes"] == 0
    assert stats["total_alerts"] == 0
    assert stats["total_notifications"] == 0


def test_get_user_stats_with_data(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: object,
    test_inactive_monitoring: object,
    test_notification: object,
) -> None:
    """Test getting user statistics with data."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/users/me/stats",
        headers=headers,
    )
    assert r.status_code == 200
    stats = r.json()
    assert stats["total_monitorings"] == 2
    assert stats["active_monitorings"] == 1
    assert stats["total_scenes"] == 1
    assert stats["total_alerts"] == 1
    assert stats["total_notifications"] == 1


def test_get_user_stats_with_multiple_data(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: object,
    test_monitoring_alt: object,
    test_notification: object,
    test_notification_alt: object,
) -> None:
    """Test getting user statistics with multiple records."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/users/me/stats",
        headers=headers,
    )
    assert r.status_code == 200
    stats = r.json()
    assert stats["total_monitorings"] == 2
    assert stats["active_monitorings"] == 2
    assert stats["total_scenes"] == 2
    assert stats["total_alerts"] == 2
    assert stats["total_notifications"] == 2


def test_get_user_monitorings_summary_empty(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test getting user monitorings summary with no data."""
    r = client.get(
        f"{settings.API_V1_STR}/users/me/monitorings/summary",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    summary = r.json()
    assert summary["count"] == 0
    assert len(summary["data"]) == 0


def test_get_user_monitorings_summary_with_data(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: object,
    test_inactive_monitoring: object,
    test_interpretation: object,
) -> None:
    """Test getting user monitorings summary with data."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/users/me/monitorings/summary",
        headers=headers,
    )
    assert r.status_code == 200
    summary = r.json()
    assert summary["count"] == 2
    assert len(summary["data"]) == 2

    active_monitoring = next(
        (m for m in summary["data"] if m["name"] == "Test Monitoring"), None
    )
    assert active_monitoring is not None
    assert active_monitoring["active"] == True
    assert active_monitoring["scene_count"] == 1
    assert active_monitoring["alert_count"] == 1
    assert active_monitoring["last_scene_date"] is not None
    assert active_monitoring["last_alert_date"] is not None

    inactive_monitoring = next(
        (m for m in summary["data"] if m["name"] == "Inactive Test Monitoring"), None
    )
    assert inactive_monitoring is not None
    assert inactive_monitoring["active"] == False
    assert inactive_monitoring["scene_count"] == 0
    assert inactive_monitoring["alert_count"] == 0
    assert inactive_monitoring["last_scene_date"] is None
    assert inactive_monitoring["last_alert_date"] is None


def test_get_user_monitorings_summary_with_multiple_data(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_interpretation: object,
    test_interpretation_alt: object,
) -> None:
    """Test getting user monitorings summary with multiple records."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/users/me/monitorings/summary",
        headers=headers,
    )
    assert r.status_code == 200
    summary = r.json()
    assert summary["count"] == 2
    assert len(summary["data"]) == 2

    first_monitoring = next(
        (m for m in summary["data"] if m["name"] == "Test Monitoring"), None
    )
    assert first_monitoring is not None
    assert first_monitoring["scene_count"] == 1
    assert first_monitoring["alert_count"] == 1

    second_monitoring = next(
        (m for m in summary["data"] if m["name"] == "Test Monitoring Alt"), None
    )
    assert second_monitoring is not None
    assert second_monitoring["scene_count"] == 1
    assert second_monitoring["alert_count"] == 1


def test_export_user_data_empty(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test exporting user data with no monitorings."""
    r = client.get(
        f"{settings.API_V1_STR}/users/me/export",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    export_data = r.json()

    assert "user" in export_data
    assert export_data["user"]["email"] == EMAIL_TEST_USER
    assert export_data["monitorings"] == []
    assert export_data["aois"] == []
    assert export_data["scenes"] == []
    assert export_data["interpretations"] == []
    assert export_data["notifications"] == []
    assert "export_timestamp" in export_data
    assert "export_id" in export_data


def test_export_user_data_with_all_data(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    test_scene: Scene,
    test_interpretation: Interpretation,
    test_notification: Notification,
) -> None:
    """Test exporting complete user data."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/users/me/export",
        headers=headers,
    )
    assert r.status_code == 200
    export_data = r.json()

    assert export_data["user"]["email"] == test_user.email
    assert len(export_data["monitorings"]) == 1
    assert export_data["monitorings"][0]["id"] == str(test_monitoring.id)

    assert len(export_data["aois"]) == 1
    assert export_data["aois"][0]["id"] == str(test_monitoring_aoi.id)

    assert len(export_data["scenes"]) == 1
    assert export_data["scenes"][0]["id"] == str(test_scene.id)

    assert len(export_data["interpretations"]) == 1
    assert export_data["interpretations"][0]["id"] == str(test_interpretation.id)

    assert len(export_data["notifications"]) == 1
    assert export_data["notifications"][0]["id"] == str(test_notification.id)

    assert "export_timestamp" in export_data
    assert "export_id" in export_data


def test_export_user_data_with_multiple_monitorings(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_notification: Notification,
    test_notification_alt: Notification,
) -> None:
    """Test exporting user data with multiple monitorings and related data."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/users/me/export",
        headers=headers,
    )
    assert r.status_code == 200
    export_data = r.json()

    assert len(export_data["monitorings"]) == 2
    assert len(export_data["aois"]) == 2
    assert len(export_data["scenes"]) == 2
    assert len(export_data["interpretations"]) == 2
    assert len(export_data["notifications"]) == 2


def test_export_creates_audit_record(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_notification: Notification,
) -> None:
    """Test that exporting user data creates an audit record."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    export_count_before = db_session.exec(
        select(func.count()).select_from(DataExport)
    ).one()

    r = client.get(
        f"{settings.API_V1_STR}/users/me/export",
        headers=headers,
    )
    assert r.status_code == 200
    export_data = r.json()

    export_count_after = db_session.exec(
        select(func.count()).select_from(DataExport)
    ).one()
    assert export_count_after == export_count_before + 1

    data_export = db_session.exec(
        select(DataExport)
        .where(DataExport.user_id == test_user.id)
        .order_by(DataExport.created_at.desc())
    ).first()
    assert data_export is not None
    assert data_export.export_type == ExportType.USER_FULL
    assert data_export.user_id == test_user.id
    assert data_export.monitoring_id is None
    assert data_export.monitorings_count == 1
    assert data_export.aois_count == 1
    assert data_export.scenes_count == 1
    assert data_export.interpretations_count == 1
    assert data_export.notifications_count == 1

    assert str(data_export.id) == export_data["export_id"]
