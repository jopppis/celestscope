"""Login handling module."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import col, select

from celestscope_backend import db, utils
from celestscope_backend.api.deps import (
    CurrentUser,
    SessionDep,
    get_current_active_superuser,
)
from celestscope_backend.core import security
from celestscope_backend.core.config import settings
from celestscope_backend.core.limiter import limiter
from celestscope_backend.core.logging import get_logger
from celestscope_backend.core.security import get_password_hash
from celestscope_backend.db.user import AccountLockedError
from celestscope_backend.models import Message
from celestscope_backend.models.audit_log import AuditEventType, AuditOutcome
from celestscope_backend.models.password import NewPassword
from celestscope_backend.models.refresh_token import RefreshToken
from celestscope_backend.models.token import Token
from celestscope_backend.models.user import UserPublic
from celestscope_backend.services.audit_service import AuditService

logger = get_logger(__name__)

router = APIRouter(tags=["login"])

EMAIL_RATE_LIMIT_DETAIL = (
    "Email sending is temporarily unavailable. Please try again later."
)


def _send_email_or_rate_limit(
    *, email_to: str, subject: str, html_content: str
) -> None:
    try:
        utils.email.send_email(
            email_to=email_to,
            subject=subject,
            html_content=html_content,
        )
    except utils.email.EmailRateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=EMAIL_RATE_LIMIT_DETAIL) from exc


@router.post("/login/access-token")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def login(
    request: Request,
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    """OAuth2 compatible token login, get an access token and refresh token.

    Authenticates a user with email and password, returning a JWT access token
    and a long-lived refresh token.

    Rate limited based on LOGIN_RATE_LIMIT setting.

    Args:
        request: FastAPI request object.
        session: Database session dependency.
        form_data: OAuth2 password request form containing username (email) and password.

    Returns:
        Token: Object containing access_token (JWT) and refresh_token (opaque).

    Raises:
        HTTPException: 401 if credentials are incorrect or email is not verified.
        HTTPException: 403 if account is locked or inactive.
        HTTPException: 429 if rate limit is exceeded.
    """
    try:
        user = db.user.authenticate(
            session=session, email=form_data.username, password=form_data.password
        )
    except AccountLockedError as e:
        logger.warning("login attempt for locked account", email=form_data.username)
        # Try to get user for audit log
        locked_user = db.user.get_user_by_email(
            session=session, email=form_data.username
        )
        AuditService.log_event(
            session=session,
            event_type=AuditEventType.ACCOUNT_LOCKED,
            outcome=AuditOutcome.FAILURE,
            request=request,
            user_id=locked_user.id if locked_user else None,
            details=f"Account locked until {e.locked_until}",
        )
        remaining_minutes = (
            int((e.locked_until - datetime.now(UTC)).total_seconds() / 60) + 1
        )
        raise HTTPException(
            status_code=403,
            detail=f"Account locked due to too many failed attempts. Try again in {remaining_minutes} minutes.",
        ) from None
    if not user:
        logger.warning("failed login attempt", email=form_data.username)
        AuditService.log_event(
            session=session,
            event_type=AuditEventType.LOGIN_FAILED,
            outcome=AuditOutcome.FAILURE,
            request=request,
            details=f"Invalid credentials for {form_data.username}",
        )
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        logger.warning("login attempt for inactive user", user_id=str(user.id))
        AuditService.log_event(
            session=session,
            event_type=AuditEventType.LOGIN_FAILED,
            outcome=AuditOutcome.FAILURE,
            request=request,
            user_id=user.id,
            details="Inactive user",
        )
        raise HTTPException(status_code=403, detail="Inactive user")
    if not user.is_verified:
        logger.warning("login attempt for unverified user", user_id=str(user.id))
        AuditService.log_event(
            session=session,
            event_type=AuditEventType.LOGIN_FAILED,
            outcome=AuditOutcome.FAILURE,
            request=request,
            user_id=user.id,
            details="Email not verified",
        )
        raise HTTPException(status_code=401, detail="Email not verified")
    logger.info("user logged in successfully", user_id=str(user.id))
    AuditService.log_event(
        session=session,
        event_type=AuditEventType.LOGIN_SUCCESS,
        outcome=AuditOutcome.SUCCESS,
        request=request,
        user_id=user.id,
    )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    # Generate Refresh Token
    refresh_token = security.create_refresh_token()
    refresh_token_hash = security.get_token_hash(refresh_token)

    db_refresh_token = RefreshToken(
        token_hash=refresh_token_hash,
        user_id=user.id,
        expires_at=datetime.now(UTC)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    session.add(db_refresh_token)
    session.commit()

    return Token(
        access_token=security.create_access_token(
            user.id, expires_delta=access_token_expires
        ),
        refresh_token=refresh_token,
    )


@router.post("/login/refresh-token")
async def refresh_token(
    request: Request,
    session: SessionDep,
    token: Annotated[str, Body(embed=True, alias="refresh_token")],
) -> Token:
    """Refresh access token using a refresh token.

    Implements Refresh Token Rotation and Automatic Reuse Detection.
    - If a valid unused refresh token is presented: rotates it (marks used, issues new one).
    - If a used/revoked refresh token is presented: invalidates the entire token family (Reuse Detection).
    """
    token_hash = security.get_token_hash(token)

    # 1. Find the token in the DB
    query = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    db_token = session.exec(query).first()

    if not db_token:
        # Invalid token (doesn't exist)
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    # 2. Reuse Detection: If token is already used or revoked
    if db_token.used_at is not None or db_token.revoked_at is not None:
        logger.warning(
            "Reuse detection triggered: used/revoked token presented",
            family_id=str(db_token.family_id),
            user_id=str(db_token.user_id),
        )

        # Invalidate the entire family
        family_tokens_query = select(RefreshToken).where(
            RefreshToken.family_id == db_token.family_id,
            col(RefreshToken.revoked_at).is_(None),
        )
        family_tokens = session.exec(family_tokens_query).all()

        now = datetime.now(UTC)
        for t in family_tokens:
            t.revoked_at = now
        session.add_all(family_tokens)
        session.commit()

        # Log security event
        AuditService.log_event(
            session=session,
            event_type=AuditEventType.TOKEN_REUSE_DETECTED,
            outcome=AuditOutcome.FAILURE,
            request=request,
            user_id=db_token.user_id,
            details=f"Token family {db_token.family_id} invalidated due to reuse attempt",
        )

        raise HTTPException(
            status_code=401, detail="Refresh token reused - session invalidated"
        )

    # 3. Check Expiration
    if db_token.expires_at < datetime.now(UTC):
        raise HTTPException(status_code=401, detail="Refresh token expired")

    # 4. Token Rotation: Success path
    # Mark current token as used
    db_token.used_at = datetime.now(UTC)
    session.add(db_token)

    # Create new refresh token linked to the family
    new_refresh_token = security.create_refresh_token()
    new_refresh_token_hash = security.get_token_hash(new_refresh_token)

    new_db_token = RefreshToken(
        token_hash=new_refresh_token_hash,
        user_id=db_token.user_id,
        family_id=db_token.family_id,
        parent_token_id=db_token.id,
        expires_at=datetime.now(UTC)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    session.add(new_db_token)
    session.commit()

    # Create new access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    return Token(
        access_token=security.create_access_token(
            db_token.user_id, expires_delta=access_token_expires
        ),
        refresh_token=new_refresh_token,
    )


@router.post("/login/test-token", response_model=UserPublic)
def test_token(current_user: CurrentUser) -> CurrentUser:
    """Test access token validity and return current user information.

    Verifies that the provided JWT access token is valid and returns the
    authenticated user's public profile. Useful for checking token validity
    before making other API calls.

    Args:
        current_user: Authenticated user from JWT token dependency.

    Returns:
        UserPublic: Public profile of the authenticated user.
    """
    return current_user


@router.post("/password-recovery/{email}")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def recover_password(
    request: Request, email: str, session: SessionDep
) -> Message:
    """Initiate password recovery process by sending a reset email.

    Generates a password reset token and sends an email with reset instructions
    to the specified email address. The reset token is valid for a limited time.
    Returns same message regardless of whether user exists to prevent enumeration.
    Rate limited to prevent abuse.

    Args:
        request: FastAPI request object.
        email: Email address of the user requesting password reset.
        session: Database session dependency.

    Returns:
        Message: Generic confirmation message (same for all cases).

    Raises:
        HTTPException: 429 if rate limit is exceeded.
    """
    user = db.user.get_user_by_email(session=session, email=email)

    if user:
        password_reset_token = utils.token.generate_password_reset_token(email=email)
        email_data = utils.email.generate_reset_password_email(
            email_to=user.email, email=email, token=password_reset_token
        )
        _send_email_or_rate_limit(
            email_to=user.email,
            subject=email_data.subject,
            html_content=email_data.html_content,
        )
        AuditService.log_event(
            session=session,
            event_type=AuditEventType.PASSWORD_RESET_REQUESTED,
            outcome=AuditOutcome.SUCCESS,
            request=request,
            user_id=user.id,
        )
    return Message(
        message="If an account exists, a password recovery email has been sent"
    )


@router.post("/reset-password/")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def reset_password(
    request: Request, session: SessionDep, body: NewPassword
) -> Message:
    """Reset user password using a valid reset token.

    Validates the password reset token and updates the user's password. The token
    must be valid and not expired. Returns generic error for invalid token, non-existent
    user, or inactive user to prevent enumeration.

    Rate limited to prevent token brute force.

    Args:
        request: FastAPI request object.
        session: Database session dependency.
        body: NewPassword object containing reset token and new password.

    Returns:
        Message: Confirmation that password was updated successfully.

    Raises:
        HTTPException: 400 if token is invalid, user doesn't exist, or user is inactive.
        HTTPException: 429 if rate limit is exceeded.
    """
    email = utils.token.verify_password_reset_token(token=body.token)
    if not email:
        logger.warning("password reset attempt with invalid token")
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    user = db.user.get_user_by_email(session=session, email=email)
    if not user:
        logger.warning("password reset attempt for non-existent email", email=email)
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    if not user.is_active:
        logger.warning("password reset attempt for inactive user", user_id=str(user.id))
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    logger.info("password reset successful", user_id=str(user.id))
    hashed_password = get_password_hash(password=body.new_password)
    user.hashed_password = hashed_password
    session.add(user)
    session.commit()
    AuditService.log_event(
        session=session,
        event_type=AuditEventType.PASSWORD_CHANGED,
        outcome=AuditOutcome.SUCCESS,
        request=request,
        user_id=user.id,
        details="Password reset via token",
    )
    return Message(message="Password updated successfully")


@router.post(
    "/password-recovery-html-content/{email}",
    dependencies=[Depends(get_current_active_superuser)],
    response_class=HTMLResponse,
)
def recover_password_html_content(email: str, session: SessionDep) -> HTMLResponse:
    """Preview HTML content of password recovery email (admin only).

    Generates and returns the HTML content that would be sent in a password recovery
    email for the specified user. Useful for testing and previewing email templates.
    Requires admin/superuser privileges.

    Args:
        email: Email address to generate recovery content for.
        session: Database session dependency.

    Returns:
        HTMLResponse: HTML content of the password recovery email with subject header.

    Raises:
        HTTPException: 404 if user with email does not exist.
        HTTPException: 403 if not authenticated as admin.
    """
    user = db.user.get_user_by_email(session=session, email=email)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="The user with this username does not exist in the system.",
        )
    password_reset_token = utils.token.generate_password_reset_token(email=email)
    email_data = utils.email.generate_reset_password_email(
        email_to=user.email, email=email, token=password_reset_token
    )

    return HTMLResponse(
        content=email_data.html_content, headers={"subject:": email_data.subject}
    )


@router.post("/verify-email/{token}")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def verify_email(request: Request, token: str, session: SessionDep) -> Message:
    """Verify user email using a verification token.

    Validates the email verification token and marks the user's email as verified.
    The token must be valid and not expired. Returns generic error for invalid token
    or non-existent user to prevent enumeration.

    Rate limited to prevent token brute forcing.

    Args:
        request: FastAPI request object.
        token: Email verification token from verification link.
        session: Database session dependency.

    Returns:
        Message: Confirmation that email was verified successfully.

    Raises:
        HTTPException: 400 if token is invalid or user doesn't exist.
        HTTPException: 429 if rate limit is exceeded.
    """
    email = utils.token.verify_email_verification_token(token=token)
    if not email:
        logger.warning("email verification attempt with invalid token")
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    user = db.user.get_user_by_email(session=session, email=email)
    if not user:
        logger.warning("email verification attempt for non-existent email", email=email)
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    if user.is_verified:
        return Message(message="Email already verified")
    user.is_verified = True
    session.add(user)
    session.commit()
    logger.info("email verified", user_id=str(user.id))
    AuditService.log_event(
        session=session,
        event_type=AuditEventType.EMAIL_VERIFIED,
        outcome=AuditOutcome.SUCCESS,
        request=request,
        user_id=user.id,
    )
    return Message(message="Email verified successfully")


@router.post("/resend-verification/{email}")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def resend_verification_email(
    request: Request, email: str, session: SessionDep
) -> Message:
    """Resend verification email to user.

    Generates a new verification token and sends it to the user's email address.
    Rate limited to prevent abuse.

    Returns same message regardless of whether user exists or is verified to
    prevent email enumeration.

    Args:
        request: FastAPI request object.
        email: Email address to resend verification to.
        session: Database session dependency.

    Returns:
        Message: Generic confirmation message (same for all cases).

    Raises:
        HTTPException: 429 if rate limit is exceeded.
    """
    user = db.user.get_user_by_email(session=session, email=email)
    if user and not user.is_verified:
        token = utils.token.generate_email_verification_token(email=email)
        email_data = utils.email.generate_email_verification_email(
            email_to=email, token=token
        )
        _send_email_or_rate_limit(
            email_to=email,
            subject=email_data.subject,
            html_content=email_data.html_content,
        )
        logger.info("verification email resent", email=email)
    return Message(message="If an account exists, a verification email has been sent")
