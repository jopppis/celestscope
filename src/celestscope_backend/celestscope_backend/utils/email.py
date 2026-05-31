"""Email utilities module."""

from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from threading import Lock
from typing import Any
from uuid import UUID

import emails
from jinja2 import Template

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.models.interpretation import Interpretation
from celestscope_backend.models.monitoring import Monitoring
from celestscope_backend.models.scene import Scene

logger = get_logger(__name__)

# Requested mail action okay, completed
SMTP_SUCCESS_CODE = 250
EMAIL_RATE_LIMIT_WINDOW = timedelta(hours=1)
_email_send_timestamps: deque[datetime] = deque()
_email_send_timestamps_lock = Lock()


class DeliveryStatus(StrEnum):
    """Notification delivery status."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class EmailRateLimitExceededError(RuntimeError):
    """Raised when the worker-local outbound email cap is exhausted."""


@dataclass
class EmailData:
    """Email data for sending emails."""

    html_content: str
    subject: str
    unsubscribe_link: str | None = None


def render_email_template(*, template_name: str, context: dict[str, Any]) -> str:
    """Render an email template with the given context."""
    template_str = (
        Path(__file__).parent.parent / "email-templates" / "build" / template_name
    ).read_text()
    return Template(template_str).render(context)


def _reserve_email_send(now: datetime | None = None) -> bool:
    """Reserve capacity for one outbound email within the worker-local cap."""
    now = now or datetime.now(UTC)
    window_start = now - EMAIL_RATE_LIMIT_WINDOW

    with _email_send_timestamps_lock:
        while _email_send_timestamps and _email_send_timestamps[0] <= window_start:
            _email_send_timestamps.popleft()

        if len(_email_send_timestamps) >= settings.EMAIL_GLOBAL_RATE_LIMIT_PER_HOUR:
            return False

        _email_send_timestamps.append(now)
        return True


def _reset_email_rate_limit() -> None:
    """Reset worker-local email rate limit state."""
    with _email_send_timestamps_lock:
        _email_send_timestamps.clear()


def send_email(
    *,
    email_to: str,
    subject: str = "",
    html_content: str = "",
    unsubscribe_link: str | None = None,
) -> DeliveryStatus:
    """Send an email.

    Args:
        email_to: Recipient email address.
        subject: Email subject.
        html_content: HTML email content.
        unsubscribe_link: Optional generic unsubscribe link for List-Unsubscribe header.
    """
    if not settings.emails_enabled:
        logger.warning("email sending is not enabled")
        return DeliveryStatus.PENDING

    if not _reserve_email_send():
        logger.warning(
            "global email rate limit exceeded",
            limit_per_hour=settings.EMAIL_GLOBAL_RATE_LIMIT_PER_HOUR,
        )
        raise EmailRateLimitExceededError("Global email rate limit exceeded")

    # Build headers dict for List-Unsubscribe (RFC 2369 and RFC 8058)
    # Email clients like Gmail and Outlook automatically detect these headers
    # and show unsubscribe buttons in their UI
    # Always use generic unsubscribe link for the header
    headers: dict[str, str] = {}
    if unsubscribe_link:
        headers["List-Unsubscribe"] = f"<{unsubscribe_link}>"
        headers["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"

    message = emails.Message(
        subject=subject,
        html=html_content,
        mail_from=(settings.EMAILS_FROM_NAME, settings.EMAILS_FROM_EMAIL),
        headers=headers if headers else None,
    )

    smtp_options = {"host": settings.SMTP_HOST, "port": settings.SMTP_PORT}
    if settings.SMTP_TLS:
        smtp_options["tls"] = True
    if settings.SMTP_USER:
        smtp_options["user"] = settings.SMTP_USER
    if settings.SMTP_PASSWORD:
        smtp_options["password"] = settings.SMTP_PASSWORD
    response = message.send(to=email_to, smtp=smtp_options)

    logger.info("send email result", status_code=response.status_code)

    return (
        DeliveryStatus.SENT
        if response.status_code == SMTP_SUCCESS_CODE
        else DeliveryStatus.FAILED
    )


def generate_test_email(email_to: str) -> EmailData:
    """Generate a test email."""
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Test email"
    html_content = render_email_template(
        template_name="test_email.html",
        context={"project_name": settings.PROJECT_NAME, "email": email_to},
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_reset_password_email(email_to: str, email: str, token: str) -> EmailData:
    """Generate a password reset email."""
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Password recovery for user {email}"
    link = f"{settings.FRONTEND_HOST}/reset-password?token={token}"
    html_content = render_email_template(
        template_name="reset_password.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "username": email,
            "email": email_to,
            "valid_hours": settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS,
            "link": link,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_email_verification_email(email_to: str, token: str) -> EmailData:
    """Generate an email verification email."""
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Verify your email"
    link = f"{settings.FRONTEND_HOST}/verify-email?token={token}"
    html_content = render_email_template(
        template_name="email_verification.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "username": email_to,
            "valid_hours": settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS,
            "link": link,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_account_already_exists_email(email_to: str, token: str) -> EmailData:
    """Generate an email for when signup is attempted with an existing email."""
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Account already exists"
    link = f"{settings.FRONTEND_HOST}/reset-password?token={token}"
    html_content = render_email_template(
        template_name="account_already_exists.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "valid_hours": settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS,
            "link": link,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_new_account_email(
    email_to: str, username: str, password: str
) -> EmailData:
    """Generate a new account email."""
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - New account for user {username}"
    html_content = render_email_template(
        template_name="new_account.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "username": username,
            "password": password,
            "email": email_to,
            "link": settings.FRONTEND_HOST,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_monitoring_alert_email(
    *,
    email_to: str,
    interpretation: Interpretation,
    signed_scene_image_url: str | None = None,
    dashboard_link: str | None = None,
    unsubscribe_link: str | None = None,
    monitoring_unsubscribe_link: str | None = None,
) -> EmailData:
    """Generate a monitoring alert email."""
    project_name = settings.PROJECT_NAME
    subject = (
        f"{project_name} - Alert: {interpretation.scene.monitoring_aoi.monitoring.name}"
    )

    context: dict[str, Any] = {
        "project_name": project_name,
        "monitoring_name": interpretation.scene.monitoring_aoi.monitoring.name,
        "interpretation_text": interpretation.interpretation_text,
        "acquisition_date": interpretation.scene.images[0]
        .acquisition_datetime.date()
        .isoformat(),
    }

    if interpretation.confidence is not None:
        context["confidence"] = round(interpretation.confidence * 100)

    if interpretation.scene.cloud_cover is not None:
        context["cloud_cover"] = round(interpretation.scene.cloud_cover)

    if signed_scene_image_url:
        context["scene_image_url"] = signed_scene_image_url

    if dashboard_link:
        context["dashboard_link"] = dashboard_link

    if unsubscribe_link:
        context["unsubscribe_link"] = unsubscribe_link

    if monitoring_unsubscribe_link:
        context["monitoring_unsubscribe_link"] = monitoring_unsubscribe_link

    html_content = render_email_template(
        template_name="monitoring_alert.html",
        context=context,
    )
    return EmailData(
        html_content=html_content,
        subject=subject,
        unsubscribe_link=unsubscribe_link,
    )


def generate_image_only_alert_email(
    *,
    email_to: str,
    scene: Scene,
    monitoring: Monitoring,
    signed_scene_image_url: str | None = None,
    dashboard_link: str | None = None,
    unsubscribe_link: str | None = None,
    monitoring_unsubscribe_link: str | None = None,
) -> EmailData:
    """Generate an image-only alert email (no AI analysis)."""
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - New Image: {monitoring.name}"

    context: dict[str, Any] = {
        "project_name": project_name,
        "monitoring_name": monitoring.name,
        "acquisition_date": scene.images[0].acquisition_datetime.date().isoformat(),
    }

    if scene.cloud_cover is not None:
        context["cloud_cover"] = round(scene.cloud_cover)

    if signed_scene_image_url:
        context["scene_image_url"] = signed_scene_image_url

    if dashboard_link:
        context["dashboard_link"] = dashboard_link

    if unsubscribe_link:
        context["unsubscribe_link"] = unsubscribe_link

    if monitoring_unsubscribe_link:
        context["monitoring_unsubscribe_link"] = monitoring_unsubscribe_link

    html_content = render_email_template(
        template_name="image_only_alert.html",
        context=context,
    )
    return EmailData(
        html_content=html_content,
        subject=subject,
        unsubscribe_link=unsubscribe_link,
    )


def generate_notification_digest_email(
    *,
    email_to: str,
    interpretations: list[Interpretation],
    scenes: list[Scene],
    signed_scene_urls: dict[UUID, str | None],
    dashboard_link: str | None = None,
    unsubscribe_link: str | None = None,
) -> EmailData:
    """Generate a digest email with multiple alerts."""
    project_name = settings.PROJECT_NAME

    alerts = []
    for interpretation, scene in zip(interpretations, scenes, strict=True):
        alert_data: dict[str, Any] = {
            "monitoring_name": scene.monitoring_aoi.monitoring.name,
            "aoi_name": scene.monitoring_aoi.name,
            "scene_link": f"{settings.FRONTEND_HOST}/dashboard/scenes/{scene.id}",
        }

        if scene.acquisition_datetime:
            alert_data["acquisition_date"] = (
                scene.acquisition_datetime.date().isoformat()
            )

        scene_url = signed_scene_urls.get(scene.id)
        if scene_url:
            alert_data["scene_image_url"] = scene_url

        alert_data["interpretation_text"] = interpretation.interpretation_text

        # Only include confidence for AI notifications (not image-only)
        if (
            not interpretation.is_image_notification
            and interpretation.confidence is not None
        ):
            alert_data["confidence"] = str(round(interpretation.confidence * 100))

        if scene.cloud_cover is not None:
            alert_data["cloud_cover"] = str(round(scene.cloud_cover))

        alerts.append(alert_data)

    alert_count = len(alerts)
    subject = f"{project_name} - {alert_count} Alert{'s' if alert_count != 1 else ''} from Your Monitorings"

    context: dict[str, Any] = {
        "project_name": project_name,
        "alert_count": alert_count,
        "alerts": alerts,
    }

    if dashboard_link:
        context["dashboard_link"] = dashboard_link

    if unsubscribe_link:
        context["unsubscribe_link"] = unsubscribe_link

    html_content = render_email_template(
        template_name="notification_digest.html",
        context=context,
    )
    return EmailData(
        html_content=html_content,
        subject=subject,
        unsubscribe_link=unsubscribe_link,
    )


def generate_monitoring_confirmation_email(
    *,
    email_to: str,
    monitoring: Monitoring,
    dashboard_link: str | None = None,
) -> EmailData:
    """Generate a monitoring confirmation email."""
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Monitoring Activated: {monitoring.name}"

    context: dict[str, Any] = {
        "project_name": project_name,
        "monitoring_name": monitoring.name,
        "monitoring_type": monitoring.monitoring_type_title,
    }

    if monitoring.description:
        context["monitoring_description"] = monitoring.description

    if monitoring.monitoring_definition:
        context["monitoring_definition"] = monitoring.monitoring_definition

    if dashboard_link:
        context["dashboard_link"] = dashboard_link

    html_content = render_email_template(
        template_name="monitoring_confirmation.html",
        context=context,
    )
    return EmailData(html_content=html_content, subject=subject)
