"""User handling module."""

# ruff: noqa: ANN401
import uuid
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import col, func, select

from celestscope_backend import db, utils
from celestscope_backend.api.deps import (
    CurrentUser,
    SessionDep,
    get_current_active_superuser,
)
from celestscope_backend.core.config import settings
from celestscope_backend.core.limiter import limiter
from celestscope_backend.core.logging import get_logger
from celestscope_backend.core.security import get_password_hash, verify_password
from celestscope_backend.models import (
    Image,
    Interpretation,
    Message,
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    SceneImage,
    SystemSettings,
)
from celestscope_backend.models.audit_log import AuditEventType, AuditOutcome
from celestscope_backend.models.export_audit import DataExport, ExportType
from celestscope_backend.models.export_responses import UserDataExport
from celestscope_backend.models.interpretation import InterpretationPublic
from celestscope_backend.models.monitoring import MonitoringPublic
from celestscope_backend.models.monitoring_aoi import MonitoringAOIPublic
from celestscope_backend.models.notification import NotificationPublic
from celestscope_backend.models.scene import ScenePublic
from celestscope_backend.models.user import (
    MonitoringSummary,
    UpdatePassword,
    User,
    UserCreate,
    UserMonitoringsSummary,
    UserPreferencesUpdate,
    UserPublic,
    UserRegister,
    UserRole,
    UsersPublic,
    UserStats,
    UserUpdate,
    UserUpdateMe,
)
from celestscope_backend.services.altcha import verify_captcha
from celestscope_backend.services.audit_service import AuditService

logger = get_logger(__name__)

router = APIRouter(prefix="/users", tags=["users"])

EMAIL_RATE_LIMIT_DETAIL = (
    "Email sending is temporarily unavailable. Please try again later."
)


class RegistrationStatus(Message):
    """Registration status response."""

    registration_enabled: bool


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


@router.get("/registration-status")
def get_registration_status(session: SessionDep) -> RegistrationStatus:
    """Check if user registration is enabled (public endpoint)."""
    system_settings = session.get(SystemSettings, 1)
    enabled = system_settings.registration_enabled if system_settings else True
    return RegistrationStatus(
        message="Registration is enabled" if enabled else "Registration is disabled",
        registration_enabled=enabled,
    )


@router.get(
    "/",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=UsersPublic,
)
def read_users(
    session: SessionDep,
    skip: int = 0,
    limit: int = 100,
    search: str | None = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
    sort_by: Literal["full_name", "email", "role"] = "full_name",
    sort_order: Literal["asc", "desc"] = "asc",
) -> Any:
    """Retrieve users."""
    count_statement = select(func.count()).select_from(User)
    statement = select(User)

    if search:
        search_term = f"%{search.strip()}%"
        count_statement = count_statement.where(
            col(User.email).ilike(search_term) | col(User.full_name).ilike(search_term)
        )
        statement = statement.where(
            col(User.email).ilike(search_term) | col(User.full_name).ilike(search_term)
        )

    if role is not None:
        count_statement = count_statement.where(User.role == role)
        statement = statement.where(User.role == role)

    if is_active is not None:
        count_statement = count_statement.where(User.is_active == is_active)
        statement = statement.where(User.is_active == is_active)

    count = session.exec(count_statement).one()

    statement = statement.offset(skip).limit(limit)
    if sort_by == "email":
        statement = statement.order_by(
            col(User.email).asc() if sort_order == "asc" else col(User.email).desc()
        )
    elif sort_by == "role":
        statement = statement.order_by(
            col(User.role).asc() if sort_order == "asc" else col(User.role).desc()
        )
    else:
        full_name_order_column = func.coalesce(User.full_name, "")
        statement = statement.order_by(
            full_name_order_column.asc()
            if sort_order == "asc"
            else full_name_order_column.desc()
        )
    users = session.exec(statement).all()

    return UsersPublic(
        data=[UserPublic.model_validate(user) for user in users], count=count
    )


@router.post(
    "/", dependencies=[Depends(get_current_active_superuser)], response_model=UserPublic
)
def create_user(*, session: SessionDep, user_in: UserCreate) -> Any:
    """Create new user."""
    user = db.user.get_user_by_email(session=session, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists in the system.",
        )

    user = db.user.create_user(session=session, user_create=user_in)
    if settings.emails_enabled and user_in.email:
        email_data = utils.email.generate_new_account_email(
            email_to=user_in.email, username=user_in.email, password=user_in.password
        )
        _send_email_or_rate_limit(
            email_to=user_in.email,
            subject=email_data.subject,
            html_content=email_data.html_content,
        )
    return user


@router.patch("/me", response_model=UserPublic)
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def update_user_me(
    request: Request,
    *,
    session: SessionDep,
    user_in: UserUpdateMe,
    current_user: CurrentUser,
) -> Any:
    """Update own user."""
    if user_in.email:
        existing_user = db.user.get_user_by_email(session=session, email=user_in.email)
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(
                status_code=409, detail="User with this email already exists"
            )
    user_data = user_in.model_dump(exclude_unset=True)
    current_user.sqlmodel_update(user_data)
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    logger.info(
        "user updated profile",
        fields=list(user_data.keys()),
    )
    return current_user


@router.patch("/me/password", response_model=Message)
def update_password_me(
    *, session: SessionDep, body: UpdatePassword, current_user: CurrentUser
) -> Any:
    """Update own password."""
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect password")
    if body.current_password == body.new_password:
        raise HTTPException(
            status_code=400, detail="New password cannot be the same as the current one"
        )
    hashed_password = get_password_hash(body.new_password)
    current_user.hashed_password = hashed_password
    session.add(current_user)
    session.commit()
    logger.info("user updated password")
    AuditService.log_event(
        session=session,
        event_type=AuditEventType.PASSWORD_CHANGED,
        outcome=AuditOutcome.SUCCESS,
        user_id=current_user.id,
        details="Password changed via settings",
    )
    return Message(message="Password updated successfully")


@router.get("/me", response_model=UserPublic)
def read_user_me(current_user: CurrentUser) -> Any:
    """Get profile information for the authenticated user.

    Returns the current user's public profile including email, role, preferences,
    and account status. Requires valid authentication token.

    Args:
        current_user: Authenticated user from JWT token.

    Returns:
        UserPublic: Current user's profile information.
    """
    return current_user


@router.delete("/me", response_model=Message)
def delete_user_me(session: SessionDep, current_user: CurrentUser) -> Any:
    """Delete own user."""
    if current_user.is_admin:
        raise HTTPException(
            status_code=403, detail="Admin users are not allowed to delete themselves"
        )
    logger.info(
        "user deleted account",
        email=current_user.email,
    )
    session.delete(current_user)
    session.commit()
    return Message(message="User deleted successfully")


@router.get("/me/stats", response_model=UserStats)
def get_user_stats(session: SessionDep, current_user: CurrentUser) -> Any:
    """Get usage statistics for the authenticated user.

    Returns counts of monitorings, scenes, alerts, and notifications for the user.

    Args:
        session: Database session dependency.
        current_user: Authenticated user.

    Returns:
        UserStats: User activity statistics including counts of monitorings, scenes, alerts, and notifications.
    """
    total_monitorings = session.exec(
        select(func.count())
        .select_from(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    ).one()

    active_monitorings = session.exec(
        select(func.count())
        .select_from(Monitoring)
        .where(Monitoring.user_id == current_user.id, Monitoring.active == True)
    ).one()

    total_scenes_stmt = (
        select(func.count())
        .select_from(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id, Scene.skipped == False)
    )
    total_scenes = session.exec(total_scenes_stmt).one()

    total_alerts_stmt = (
        select(func.count())
        .select_from(Interpretation)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(
            Monitoring.user_id == current_user.id,
            Interpretation.alert_triggered == True,
        )
    )
    total_alerts = session.exec(total_alerts_stmt).one()

    total_notifications_stmt = (
        select(func.count())
        .select_from(Notification)
        .join(Interpretation)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    total_notifications = session.exec(total_notifications_stmt).one()

    return UserStats(
        total_monitorings=total_monitorings,
        active_monitorings=active_monitorings,
        total_scenes=total_scenes,
        total_alerts=total_alerts,
        total_notifications=total_notifications,
    )


@router.get("/me/satellite-platforms")
def get_satellite_platforms(
    session: SessionDep, current_user: CurrentUser
) -> list[str]:
    """Get satellite platforms available in current user's scenes."""
    statement = (
        select(col(Image.satellite_platform))
        .select_from(Image)
        .join(SceneImage)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
        .distinct()
        .where(col(Image.satellite_platform).isnot(None))
        .order_by(col(Image.satellite_platform).asc())
    )
    platforms = session.exec(statement).all()
    return [platform for platform in platforms if platform is not None]


@router.get("/me/monitorings/summary", response_model=UserMonitoringsSummary)
def get_user_monitorings_summary(session: SessionDep, current_user: CurrentUser) -> Any:
    """Get summary of all user monitorings with statistics."""
    # Define subqueries for counts and dates to avoid N+1 problem
    scene_count_subquery = (
        select(func.count(col(Scene.id)))
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == Monitoring.id, Scene.skipped == False)
        .scalar_subquery()
    )

    alert_count_subquery = (
        select(func.count(col(Interpretation.id)))
        .join(Scene)
        .join(MonitoringAOI)
        .where(
            MonitoringAOI.monitoring_id == Monitoring.id,
            Interpretation.alert_triggered == True,
        )
        .scalar_subquery()
    )

    last_scene_date_subquery = (
        select(func.max(Scene.created_at))
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == Monitoring.id)
        .scalar_subquery()
    )

    last_alert_date_subquery = (
        select(func.max(Interpretation.created_at))
        .join(Scene)
        .join(MonitoringAOI)
        .where(
            MonitoringAOI.monitoring_id == Monitoring.id,
            Interpretation.alert_triggered == True,
        )
        .scalar_subquery()
    )

    statement = (
        select(  # type: ignore[call-overload]
            Monitoring,
            scene_count_subquery.label("scene_count"),
            alert_count_subquery.label("alert_count"),
            last_scene_date_subquery.label("last_scene_date"),
            last_alert_date_subquery.label("last_alert_date"),
        )
        .where(col(Monitoring.user_id) == current_user.id)
        .order_by(col(Monitoring.created_at).desc())
    )
    results = session.exec(statement).all()

    summaries = []
    # SQLModel returns a list of tuples when selecting multiple things
    for (
        monitoring,
        scene_count,
        alert_count,
        last_scene_date,
        last_alert_date,
    ) in results:
        summaries.append(
            MonitoringSummary(
                id=monitoring.id,
                name=monitoring.name,
                active=monitoring.active,
                monitoring_type=monitoring.monitoring_type.value,
                scene_count=scene_count or 0,
                alert_count=alert_count or 0,
                last_scene_date=last_scene_date,
                last_alert_date=last_alert_date,
            )
        )

    return UserMonitoringsSummary(data=summaries, count=len(summaries))


@router.post("/signup")
@limiter.limit(settings.LOGIN_RATE_LIMIT)
async def register_user(
    request: Request, session: SessionDep, user_in: UserRegister
) -> Message:
    """Register a new user account (public endpoint, no authentication required).

    Creates a new user with the FREE tier by default. Email must be unique and
    password must meet security requirements. A verification email is sent to
    the user's email address. Rate limited to prevent registration spam.

    Returns same message regardless of whether email exists to prevent enumeration.
    If email exists, sends a different email notifying the user.

    Args:
        request: FastAPI request object.
        session: Database session dependency.
        user_in: User registration data (email, password, full_name).

    Returns:
        Message: Generic confirmation to check email (same for all cases).
    """
    system_settings = session.get(SystemSettings, 1)
    if system_settings and not system_settings.registration_enabled:
        raise HTTPException(
            status_code=403,
            detail="Registration is currently disabled",
        )

    # Verify CAPTCHA before processing registration
    is_valid, error = verify_captcha(user_in.altcha_payload or "")
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=error or "CAPTCHA verification failed",
        )

    existing_user = db.user.get_user_by_email(session=session, email=user_in.email)
    if existing_user:
        if settings.emails_enabled:
            token = utils.token.generate_password_reset_token(existing_user.email)
            email_data = utils.email.generate_account_already_exists_email(
                email_to=existing_user.email,
                token=token,
            )
            _send_email_or_rate_limit(
                email_to=existing_user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
            )
            logger.info("account exists email sent", email=existing_user.email)
    else:
        user_create = UserCreate.model_validate(user_in)
        user = db.user.create_user(session=session, user_create=user_create)
        AuditService.log_event(
            session=session,
            event_type=AuditEventType.USER_REGISTERED,
            outcome=AuditOutcome.SUCCESS,
            request=request,
            user_id=user.id,
        )
        if settings.emails_enabled:
            token = utils.token.generate_email_verification_token(email=user.email)
            email_data = utils.email.generate_email_verification_email(
                email_to=user.email, token=token
            )
            _send_email_or_rate_limit(
                email_to=user.email,
                subject=email_data.subject,
                html_content=email_data.html_content,
            )
            logger.info("verification email sent", email=user.email)
    return Message(message="Please check your email to verify your account")


@router.get("/{user_id}", response_model=UserPublic)
def read_user_by_id(
    user_id: uuid.UUID, session: SessionDep, current_user: CurrentUser
) -> User | None:
    """Get a specific user by id."""
    user = session.get(User, user_id)
    if user == current_user:
        return user
    if not current_user.is_admin:
        raise HTTPException(
            status_code=403,
            detail="The user doesn't have enough privileges",
        )
    return user


@router.patch(
    "/{user_id}",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=UserPublic,
)
def update_user(
    *,
    session: SessionDep,
    user_id: uuid.UUID,
    user_in: UserUpdate,
) -> User:
    """Update a user."""
    db_user = session.get(User, user_id)
    if not db_user:
        raise HTTPException(
            status_code=404,
            detail="The user with this id does not exist in the system",
        )
    if user_in.email:
        existing_user = db.user.get_user_by_email(session=session, email=user_in.email)
        if existing_user and existing_user.id != user_id:
            raise HTTPException(
                status_code=409, detail="User with this email already exists"
            )

    return db.user.update_user(session=session, db_user=db_user, user_in=user_in)


@router.delete("/{user_id}", dependencies=[Depends(get_current_active_superuser)])
def delete_user(
    session: SessionDep, current_user: CurrentUser, user_id: uuid.UUID
) -> Message:
    """Delete a user."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user == current_user:
        raise HTTPException(
            status_code=403, detail="Admin users are not allowed to delete themselves"
        )
    session.delete(user)
    session.commit()
    return Message(message="User deleted successfully")


@router.patch("/me/preferences", response_model=UserPublic)
def update_user_preferences(
    *,
    session: SessionDep,
    preferences: UserPreferencesUpdate,
    current_user: CurrentUser,
) -> Any:
    """Update user notification preferences."""
    user_data = preferences.model_dump(exclude_unset=True)
    current_user.sqlmodel_update(user_data)
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return current_user


@router.post("/unsubscribe/{token}")
def unsubscribe_user(token: str, session: SessionDep) -> Message:
    """Unsubscribe user from all email notifications using a token.

    Args:
        token: Unsubscribe token from email link.
        session: Database session dependency.

    Returns:
        Message: Confirmation that user was unsubscribed.

    Raises:
        HTTPException: 400 if token is invalid.
        HTTPException: 404 if user does not exist.
    """
    user_id = utils.token.verify_unsubscribe_token(token=token)
    if not user_id:
        logger.warning("unsubscribe attempt with invalid token")
        raise HTTPException(status_code=400, detail="Invalid unsubscribe token")
    user = session.get(User, user_id)
    if not user:
        logger.warning(
            "unsubscribe attempt for non-existent user", user_id=str(user_id)
        )
        raise HTTPException(
            status_code=404,
            detail="The user does not exist in the system.",
        )
    user.email_notifications_enabled = False
    session.add(user)
    session.commit()
    logger.info("user unsubscribed from all email notifications", user_id=str(user_id))
    return Message(message="You have been unsubscribed from all email notifications")


@router.post("/monitorings/unsubscribe/{token}")
def unsubscribe_monitoring(token: str, session: SessionDep) -> Message:
    """Unsubscribe user from email notifications for a specific monitoring using a token.

    Args:
        token: Monitoring unsubscribe token from email link.
        session: Database session dependency.

    Returns:
        Message: Confirmation that user was unsubscribed from the monitoring.

    Raises:
        HTTPException: 400 if token is invalid.
        HTTPException: 404 if user or monitoring does not exist.
    """
    result = utils.token.verify_monitoring_unsubscribe_token(token=token)
    if not result:
        logger.warning("monitoring unsubscribe attempt with invalid token")
        raise HTTPException(status_code=400, detail="Invalid unsubscribe token")
    user_id, monitoring_id = result
    user = session.get(User, user_id)
    if not user:
        logger.warning(
            "monitoring unsubscribe attempt for non-existent user",
            user_id=str(user_id),
        )
        raise HTTPException(
            status_code=404,
            detail="The user does not exist in the system.",
        )
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        logger.warning(
            "monitoring unsubscribe attempt for non-existent monitoring",
            monitoring_id=str(monitoring_id),
        )
        raise HTTPException(
            status_code=404,
            detail="The monitoring does not exist in the system.",
        )
    if monitoring.user_id != user_id:
        logger.warning(
            "monitoring unsubscribe attempt for monitoring owned by different user",
            monitoring_id=str(monitoring_id),
            token_user_id=str(user_id),
        )
        raise HTTPException(status_code=400, detail="Invalid unsubscribe token")
    monitoring.email_notifications_enabled = False
    session.add(monitoring)
    session.commit()
    logger.info(
        "user unsubscribed from email notifications for monitoring",
        user_id=str(user_id),
        monitoring_id=str(monitoring_id),
    )
    return Message(
        message=f"You have been unsubscribed from email notifications for monitoring '{monitoring.name}'"
    )


@router.get("/me/export")
def export_user_data(session: SessionDep, current_user: CurrentUser) -> UserDataExport:
    """Export all user data for GDPR compliance and data portability.

    Exports complete user data including profile, all monitorings, AOIs, scenes,
    interpretations, and notifications in structured format. Provides a comprehensive
    data export for user data rights requests (GDPR).

    Returns:
        UserDataExport: Complete user data export with all related entities and export metadata.
    """
    monitorings_stmt = select(Monitoring).where(Monitoring.user_id == current_user.id)
    monitorings = session.exec(monitorings_stmt).all()
    monitoring_ids = [m.id for m in monitorings]

    aois_stmt = select(MonitoringAOI).where(
        col(MonitoringAOI.monitoring_id).in_(monitoring_ids)
    )
    aois = session.exec(aois_stmt).all()
    aoi_ids = [a.id for a in aois]

    scenes_stmt = select(Scene).where(col(Scene.monitoring_aoi_id).in_(aoi_ids))
    scenes = session.exec(scenes_stmt).all()
    scene_ids = [s.id for s in scenes]

    interpretations_stmt = select(Interpretation).where(
        col(Interpretation.scene_id).in_(scene_ids)
    )
    interpretations = session.exec(interpretations_stmt).all()
    interpretation_ids = [i.id for i in interpretations]

    notifications_stmt = select(Notification).where(
        col(Notification.interpretation_id).in_(interpretation_ids)
    )
    notifications = session.exec(notifications_stmt).all()

    data_export = DataExport(
        user_id=current_user.id,
        export_type=ExportType.USER_FULL,
        monitorings_count=len(monitorings),
        aois_count=len(aois),
        scenes_count=len(scenes),
        interpretations_count=len(interpretations),
        notifications_count=len(notifications),
    )
    session.add(data_export)
    session.commit()
    session.refresh(data_export)

    logger.info(
        "user data export created",
        export_id=str(data_export.id),
    )

    return UserDataExport(
        user=UserPublic.model_validate(current_user),
        monitorings=[MonitoringPublic.model_validate(m) for m in monitorings],
        aois=[MonitoringAOIPublic.model_validate(a) for a in aois],
        scenes=[ScenePublic.model_validate(s) for s in scenes],
        interpretations=[
            InterpretationPublic.model_validate(i) for i in interpretations
        ],
        notifications=[NotificationPublic.model_validate(n) for n in notifications],
        export_timestamp=data_export.created_at,
        export_id=data_export.id,
    )
