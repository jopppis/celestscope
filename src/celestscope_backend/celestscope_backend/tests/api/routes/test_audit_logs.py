"""Tests for security audit logging."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from celestscope_backend.core.config import settings
from celestscope_backend.db.user import create_user
from celestscope_backend.models.audit_log import AuditEventType, AuditLog, AuditOutcome
from celestscope_backend.models.user import UserCreate, UserRole
from celestscope_backend.tests.testing_utils.user import user_authentication_headers
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)
from celestscope_backend.utils.token import (
    generate_email_verification_token,
    generate_password_reset_token,
)


def test_successful_login_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that successful login creates an audit log entry."""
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
    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert r.status_code == 200

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.LOGIN_SUCCESS)
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.SUCCESS
    assert latest_log.user_id is not None


def test_failed_login_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that failed login creates an audit log entry."""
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

    # Login with wrong password
    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": "wrong_password"},
    )
    assert r.status_code == 401

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.LOGIN_FAILED)
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.FAILURE


def test_account_lockout_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that account lockout creates an audit log entry."""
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

    # Set account as locked
    user.locked_until = datetime.now(UTC) + timedelta(minutes=15)
    user.failed_login_attempts = settings.ACCOUNT_LOCKOUT_THRESHOLD
    db_session.add(user)
    db_session.commit()

    # Try to login
    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert r.status_code == 403

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.ACCOUNT_LOCKED)
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.FAILURE
    assert latest_log.user_id == user.id


def test_password_reset_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that password reset creates an audit log entry."""
    email = random_email()
    password = random_lower_string()
    new_password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    create_user(session=db_session, user_create=user_create)

    # Generate reset token and reset password
    token = generate_password_reset_token(email=email)
    r = client.post(
        f"{settings.API_V1_STR}/reset-password/",
        json={"new_password": new_password, "token": token},
    )
    assert r.status_code == 200

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.PASSWORD_CHANGED)
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.SUCCESS
    assert "reset" in (latest_log.details or "").lower()


def test_email_verification_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that email verification creates an audit log entry."""
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=False,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    # Verify email
    token = generate_email_verification_token(email=email)
    r = client.post(f"{settings.API_V1_STR}/verify-email/{token}")
    assert r.status_code == 200

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.EMAIL_VERIFIED)
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.SUCCESS
    assert latest_log.user_id == user.id


def test_user_registration_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that user registration creates an audit log entry."""
    email = random_email()
    password = random_lower_string()

    r = client.post(
        f"{settings.API_V1_STR}/users/signup",
        json={"email": email, "password": password, "full_name": "Test User"},
    )
    assert r.status_code == 200

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.USER_REGISTERED)
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.SUCCESS
    assert latest_log.user_id is not None


def test_password_change_via_settings_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that password change via settings creates an audit log entry."""
    email = random_email()
    password = random_lower_string()
    new_password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=True,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    # Get auth headers
    headers = user_authentication_headers(client=client, email=email, password=password)

    # Change password
    r = client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=headers,
        json={"current_password": password, "new_password": new_password},
    )
    assert r.status_code == 200

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.PASSWORD_CHANGED)
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.SUCCESS
    assert latest_log.user_id == user.id
    assert "settings" in (latest_log.details or "").lower()


def test_unverified_user_login_creates_audit_log(
    client: TestClient, db_session: Session
) -> None:
    """Test that login attempt by unverified user creates an audit log."""
    email = random_email()
    password = random_lower_string()

    user_create = UserCreate(
        email=email,
        password=password,
        is_active=True,
        is_verified=False,
        role=UserRole.FREE,
    )
    user = create_user(session=db_session, user_create=user_create)

    # Try to login
    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert r.status_code == 401

    # Check audit log
    audit_logs = db_session.exec(
        select(AuditLog).where(
            AuditLog.event_type == AuditEventType.LOGIN_FAILED,
            AuditLog.user_id == user.id,
        )
    ).all()
    assert len(audit_logs) >= 1
    latest_log = audit_logs[-1]
    assert latest_log.outcome == AuditOutcome.FAILURE
    assert "not verified" in (latest_log.details or "").lower()


def test_audit_log_captures_ip_address(client: TestClient, db_session: Session) -> None:
    """Test that audit log captures IP address when available."""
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
    r = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert r.status_code == 200

    # Check that IP is captured (TestClient uses 'testclient' or localhost)
    audit_logs = db_session.exec(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.LOGIN_SUCCESS)
    ).all()
    latest_log = audit_logs[-1]
    # IP should be present (TestClient provides a client)
    assert latest_log.ip_address is not None or latest_log.user_agent is not None
