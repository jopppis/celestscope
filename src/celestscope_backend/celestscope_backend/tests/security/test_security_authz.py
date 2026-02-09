"""Security tests for authorization mechanisms.

Tests for IDOR vulnerabilities, privilege escalation, and authorization bypass scenarios.
"""

import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.db.user import create_user
from celestscope_backend.models import Monitoring, MonitoringType, User
from celestscope_backend.models.user import UserCreate, UserRole
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


def create_test_user_with_token(
    client: TestClient, db_session: Session, is_admin: bool = False
) -> tuple[User, dict[str, str]]:
    """Helper to create a user and get auth token."""
    email = random_email()
    password = random_lower_string()
    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.ADMIN if is_admin else UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)
    headers = authentication_token_from_email(
        client=client, email=email, db_session=db_session
    )
    return user, headers


class TestIDORVulnerabilities:
    """Tests for Insecure Direct Object Reference vulnerabilities."""

    def test_cannot_access_other_users_monitoring(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that users cannot access other users' monitorings by ID."""
        # Create victim user and their monitoring
        victim, _ = create_test_user_with_token(client, db_session)
        victim_monitoring = Monitoring(
            user_id=victim.id,
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            name="Victim Monitoring",
            active=True,
            monitoring_definition="Test monitoring",
        )
        db_session.add(victim_monitoring)
        db_session.commit()
        db_session.refresh(victim_monitoring)

        # Create attacker user
        _, attacker_headers = create_test_user_with_token(client, db_session)

        # Attempt to access victim's monitoring
        r = client.get(
            f"{settings.API_V1_STR}/monitorings/{victim_monitoring.id}",
            headers=attacker_headers,
        )
        assert r.status_code == 403

    def test_cannot_update_other_users_monitoring(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that users cannot update other users' monitorings."""
        victim, _ = create_test_user_with_token(client, db_session)
        victim_monitoring = Monitoring(
            user_id=victim.id,
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            name="Victim Monitoring",
            active=True,
            monitoring_definition="Test monitoring",
        )
        db_session.add(victim_monitoring)
        db_session.commit()
        db_session.refresh(victim_monitoring)

        _, attacker_headers = create_test_user_with_token(client, db_session)

        # Attempt to update victim's monitoring
        r = client.patch(
            f"{settings.API_V1_STR}/monitorings/{victim_monitoring.id}",
            headers=attacker_headers,
            json={"name": "Hacked by attacker"},
        )
        assert r.status_code == 403

        # Verify monitoring was not modified
        db_session.refresh(victim_monitoring)
        assert victim_monitoring.name == "Victim Monitoring"

    def test_cannot_delete_other_users_monitoring(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that users cannot delete other users' monitorings."""
        victim, _ = create_test_user_with_token(client, db_session)
        victim_monitoring = Monitoring(
            user_id=victim.id,
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            name="Victim Monitoring",
            active=True,
            monitoring_definition="Test monitoring",
        )
        db_session.add(victim_monitoring)
        db_session.commit()
        db_session.refresh(victim_monitoring)
        monitoring_id = victim_monitoring.id

        _, attacker_headers = create_test_user_with_token(client, db_session)

        # Attempt to delete victim's monitoring
        r = client.delete(
            f"{settings.API_V1_STR}/monitorings/{monitoring_id}",
            headers=attacker_headers,
        )
        assert r.status_code == 403

        # Verify monitoring still exists
        db_session.refresh(victim_monitoring)
        assert victim_monitoring.id == monitoring_id

    def test_cannot_access_other_users_via_user_id_param(
        self, client: TestClient, db_session: Session, superuser_token_headers: dict
    ) -> None:
        """Test that specifying another user's ID doesn't grant access."""
        victim, _ = create_test_user_with_token(client, db_session)
        _, attacker_headers = create_test_user_with_token(client, db_session)

        # Attempt to get victim's user details (non-admin)
        r = client.get(
            f"{settings.API_V1_STR}/users/{victim.id}",
            headers=attacker_headers,
        )
        # Should be forbidden or not found for non-admins
        assert r.status_code in [403, 404]


class TestPrivilegeEscalation:
    """Tests for privilege escalation vulnerabilities."""

    def test_cannot_set_admin_via_update(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that users cannot make themselves admin via update."""
        user, headers = create_test_user_with_token(client, db_session)

        # Attempt to set is_admin via user update
        r = client.patch(
            f"{settings.API_V1_STR}/users/me",
            headers=headers,
            json={"is_admin": True},
        )

        # The is_admin field should be ignored or rejected
        if r.status_code == 200:
            # If update succeeded, verify admin wasn't granted
            db_session.refresh(user)
            assert user.is_admin == False
        else:
            # Field should be rejected
            assert r.status_code in [400, 422]

    def test_cannot_set_superuser_via_signup(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that registration cannot create admin users."""
        data = {
            "email": random_email(),
            "password": random_lower_string(),
            "full_name": "Fake Admin",
            "is_admin": True,
            "is_superuser": True,
            "captcha_payload": "test",
        }
        r = client.post(f"{settings.API_V1_STR}/users/signup", json=data)

        # If signup succeeded, verify user is not admin
        if r.status_code == 200:
            # Check response doesn't indicate admin
            response = r.json()
            assert response.get("is_admin") is not True
            assert response.get("is_superuser") is not True

    def test_cannot_change_user_role_without_admin(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that non-admins cannot change user roles."""
        user, headers = create_test_user_with_token(client, db_session)

        # Attempt to change role to premium
        r = client.patch(
            f"{settings.API_V1_STR}/users/me",
            headers=headers,
            json={"role": "PREMIUM"},
        )

        # Role change should be ignored or rejected
        if r.status_code == 200:
            db_session.refresh(user)
            assert user.role == UserRole.FREE
        else:
            assert r.status_code in [400, 422]


class TestAdminEndpointProtection:
    """Tests for admin endpoint protection."""

    def test_admin_endpoints_forbidden_for_regular_users(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that regular users cannot access admin endpoints."""
        _, headers = create_test_user_with_token(client, db_session, is_admin=False)

        admin_endpoints = [
            ("GET", f"{settings.API_V1_STR}/admin/monitorings/"),
            ("GET", f"{settings.API_V1_STR}/admin/scenes/"),
            ("GET", f"{settings.API_V1_STR}/admin/interpretations/"),
            ("GET", f"{settings.API_V1_STR}/admin/notifications/"),
            ("GET", f"{settings.API_V1_STR}/admin/stats"),
            ("GET", f"{settings.API_V1_STR}/admin/scheduler/jobs"),
            ("GET", f"{settings.API_V1_STR}/users/"),  # List all users
        ]

        for method, endpoint in admin_endpoints:
            if method == "GET":
                r = client.get(endpoint, headers=headers)
            else:
                r = client.post(endpoint, headers=headers)

            assert r.status_code == 403, f"{method} {endpoint} should be admin-only"

    def test_admin_can_access_admin_endpoints(
        self, client: TestClient, superuser_token_headers: dict
    ) -> None:
        """Test that admins can access admin endpoints."""
        r = client.get(
            f"{settings.API_V1_STR}/admin/stats",
            headers=superuser_token_headers,
        )
        assert r.status_code == 200


class TestResourceEnumeration:
    """Tests for user enumeration prevention."""

    def test_login_same_response_for_invalid_email(self, client: TestClient) -> None:
        """Test that login returns same error for invalid vs valid emails."""
        # Invalid email
        r1 = client.post(
            f"{settings.API_V1_STR}/login/access-token",
            data={"username": "nonexistent@example.com", "password": "wrongpassword"},
        )

        # Valid email, wrong password (using superuser)
        r2 = client.post(
            f"{settings.API_V1_STR}/login/access-token",
            data={"username": settings.FIRST_SUPERUSER, "password": "wrongpassword"},
        )

        # Both should return 401 with similar messages
        assert r1.status_code == 401
        assert r2.status_code == 401
        assert r1.json() == r2.json()

    def test_password_reset_same_response(self, client: TestClient) -> None:
        """Test that password reset returns same response for any email."""
        # Non-existent email
        r1 = client.post(
            f"{settings.API_V1_STR}/password-recovery/nonexistent@example.com"
        )

        # Existing email (superuser)
        r2 = client.post(
            f"{settings.API_V1_STR}/password-recovery/{settings.FIRST_SUPERUSER}"
        )

        # Both should return 200 with same message
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert r1.json() == r2.json()


class TestUUIDValidation:
    """Tests for UUID parameter validation to prevent injection."""

    def test_invalid_uuid_rejected_in_path(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that invalid UUIDs in path parameters are rejected."""
        _, headers = create_test_user_with_token(client, db_session)

        invalid_uuids = [
            "not-a-uuid",
            "12345",
            "'; DROP TABLE users; --",
            "../../../etc/passwd",
            "<script>alert('xss')</script>",
        ]

        for invalid_id in invalid_uuids:
            r = client.get(
                f"{settings.API_V1_STR}/monitorings/{invalid_id}",
                headers=headers,
            )
            # FastAPI may return 422 (validation) or 404 (not found due to path parsing)
            assert r.status_code in [404, 422], (
                f"Invalid UUID '{invalid_id}' should be rejected, got {r.status_code}"
            )

    def test_random_uuid_returns_404(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that valid but non-existent UUIDs return 404."""
        _, headers = create_test_user_with_token(client, db_session)

        random_id = uuid.uuid4()
        r = client.get(
            f"{settings.API_V1_STR}/monitorings/{random_id}",
            headers=headers,
        )
        assert r.status_code == 404
