"""Security tests for authentication mechanisms.

Tests for JWT token security, token tampering, and authentication bypass scenarios.
"""

import base64
import json
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.core import security
from celestscope_backend.core.config import settings
from celestscope_backend.db.user import create_user
from celestscope_backend.models.user import UserCreate, UserRole
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


class TestJWTTokenSecurity:
    """Tests for JWT token manipulation and tampering."""

    def test_expired_token_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that expired JWT tokens are rejected."""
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

        # Create an expired token
        expired_token = security.create_access_token(
            subject=user.id,
            expires_delta=timedelta(seconds=-1),  # Already expired
        )

        headers = {"Authorization": f"Bearer {expired_token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 403
        assert "validate credentials" in r.json()["detail"].lower()

    def test_tampered_token_signature_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that tokens with modified signatures are rejected."""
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

        # Create a valid token
        valid_token = security.create_access_token(
            subject=user.id,
            expires_delta=timedelta(minutes=30),
        )

        # Tamper with the signature (last part of JWT)
        parts = valid_token.split(".")
        assert len(parts) == 3
        # Modify the signature
        tampered_signature = base64.urlsafe_b64encode(b"tampered").decode().rstrip("=")
        tampered_token = f"{parts[0]}.{parts[1]}.{tampered_signature}"

        headers = {"Authorization": f"Bearer {tampered_token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 403
        assert "validate credentials" in r.json()["detail"].lower()

    def test_tampered_token_payload_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that tokens with modified payloads are rejected."""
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

        # Create a valid token
        valid_token = security.create_access_token(
            subject=user.id,
            expires_delta=timedelta(minutes=30),
        )

        # Decode, modify, and re-encode the payload
        parts = valid_token.split(".")
        assert len(parts) == 3

        # Decode payload (add padding if needed)
        payload_b64 = parts[1]
        padding = 4 - len(payload_b64) % 4
        if padding != 4:
            payload_b64 += "=" * padding
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))

        # Modify the subject to a different user ID
        payload["sub"] = str(uuid.uuid4())

        # Re-encode (this won't have a valid signature)
        modified_payload = (
            base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        )
        tampered_token = f"{parts[0]}.{modified_payload}.{parts[2]}"

        headers = {"Authorization": f"Bearer {tampered_token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 403
        assert "validate credentials" in r.json()["detail"].lower()

    def test_token_with_different_secret_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that tokens signed with a different secret are rejected."""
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

        # Create token with a different secret
        expire = datetime.now(UTC) + timedelta(minutes=30)
        to_encode = {"exp": expire, "sub": str(user.id)}
        wrong_secret_token = jwt.encode(
            to_encode, "wrong_secret_key", algorithm=security.ALGORITHM
        )

        headers = {"Authorization": f"Bearer {wrong_secret_token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 403
        assert "validate credentials" in r.json()["detail"].lower()

    def test_token_with_none_algorithm_rejected(self, client: TestClient) -> None:
        """Test that tokens using 'none' algorithm are rejected.

        This tests for the JWT 'none' algorithm attack where an attacker
        modifies the algorithm to 'none' to bypass signature verification.
        """
        # Craft a token with 'none' algorithm
        header = {"alg": "none", "typ": "JWT"}
        payload = {
            "exp": (datetime.now(UTC) + timedelta(hours=1)).timestamp(),
            "sub": str(uuid.uuid4()),
        }

        header_b64 = (
            base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
        )
        payload_b64 = (
            base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        )
        none_token = f"{header_b64}.{payload_b64}."

        headers = {"Authorization": f"Bearer {none_token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 403
        assert "validate credentials" in r.json()["detail"].lower()

    def test_token_with_wrong_algorithm_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that tokens using unexpected algorithms are rejected."""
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

        # Create token with different algorithm (HS384 instead of HS256)
        expire = datetime.now(UTC) + timedelta(minutes=30)
        to_encode = {"exp": expire, "sub": str(user.id)}
        wrong_algo_token = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS384")

        headers = {"Authorization": f"Bearer {wrong_algo_token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 403
        assert "validate credentials" in r.json()["detail"].lower()

    def test_malformed_token_format_rejected(self, client: TestClient) -> None:
        """Test that malformed tokens are rejected."""
        malformed_tokens = [
            "not.a.valid.jwt.token",  # Too many parts
            "invalid_token",  # No parts
            "two.parts",  # Only two parts
            "",  # Empty
            "Bearer ",  # Just bearer prefix
        ]

        for token in malformed_tokens:
            headers = {"Authorization": f"Bearer {token}"}
            r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)
            assert r.status_code in [403, 422], f"Token '{token}' should be rejected"

    def test_token_for_nonexistent_user_rejected(self, client: TestClient) -> None:
        """Test that tokens for non-existent users are rejected."""
        # Create token for a non-existent user ID
        fake_user_id = uuid.uuid4()
        token = security.create_access_token(
            subject=fake_user_id,
            expires_delta=timedelta(minutes=30),
        )

        headers = {"Authorization": f"Bearer {token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 404
        assert "not found" in r.json()["detail"].lower()

    def test_token_for_inactive_user_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that tokens for inactive users are rejected."""
        email = random_email()
        password = random_lower_string()
        user_create = UserCreate(
            email=email,
            password=password,
            is_active=False,  # Inactive user
            is_verified=True,
            role=UserRole.FREE,
        )
        user = create_user(session=db_session, user_create=user_create)

        token = security.create_access_token(
            subject=user.id,
            expires_delta=timedelta(minutes=30),
        )

        headers = {"Authorization": f"Bearer {token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 400
        assert "inactive" in r.json()["detail"].lower()

    def test_token_for_unverified_user_rejected(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that tokens for unverified users are rejected."""
        email = random_email()
        password = random_lower_string()
        user_create = UserCreate(
            email=email,
            password=password,
            is_active=True,
            is_verified=False,  # Unverified user
            role=UserRole.FREE,
        )
        user = create_user(session=db_session, user_create=user_create)

        token = security.create_access_token(
            subject=user.id,
            expires_delta=timedelta(minutes=30),
        )

        headers = {"Authorization": f"Bearer {token}"}
        r = client.post(f"{settings.API_V1_STR}/login/test-token", headers=headers)

        assert r.status_code == 400
        assert "verified" in r.json()["detail"].lower()


class TestMissingAuthentication:
    """Tests for endpoints without authentication."""

    def test_protected_endpoint_without_token(self, client: TestClient) -> None:
        """Test that protected endpoints require authentication."""
        protected_endpoints = [
            ("GET", f"{settings.API_V1_STR}/users/me"),
            ("GET", f"{settings.API_V1_STR}/monitorings/"),
            ("GET", f"{settings.API_V1_STR}/notifications/"),
            ("GET", f"{settings.API_V1_STR}/scenes"),
            ("POST", f"{settings.API_V1_STR}/login/test-token"),
        ]

        for method, endpoint in protected_endpoints:
            r = client.get(endpoint) if method == "GET" else client.post(endpoint)

            assert r.status_code == 401, f"{method} {endpoint} should require auth"

    def test_admin_endpoint_without_token(self, client: TestClient) -> None:
        """Test that admin endpoints require authentication."""
        admin_endpoints = [
            f"{settings.API_V1_STR}/admin/monitorings/",
            f"{settings.API_V1_STR}/admin/scenes/",
            f"{settings.API_V1_STR}/admin/interpretations/",
            f"{settings.API_V1_STR}/admin/stats",
        ]

        for endpoint in admin_endpoints:
            r = client.get(endpoint)
            assert r.status_code == 401, f"{endpoint} should require auth"


class TestPasswordSecurity:
    """Tests for password handling security."""

    def test_password_not_in_response(
        self, client: TestClient, db_session: Session
    ) -> None:
        """Test that passwords are never returned in API responses."""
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

        # Login
        login_data = {"username": email, "password": password}
        r = client.post(f"{settings.API_V1_STR}/login/access-token", data=login_data)
        assert r.status_code == 200
        response_text = r.text

        # Verify password and hash are not in response
        assert password not in response_text
        assert "hashed_password" not in response_text

        # Also check user endpoint
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        r = client.get(f"{settings.API_V1_STR}/users/me", headers=headers)
        response_text = r.text

        assert password not in response_text
        assert "hashed_password" not in response_text
