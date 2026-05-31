"""Tests for email utilities."""

from unittest.mock import MagicMock, patch

import pytest
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Scene,
)
from celestscope_backend.models.scene_image import SceneImage
from celestscope_backend.tests.testing_utils.constants import (
    TEST_GEOMETRY,
)
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)
from celestscope_backend.utils import email


@pytest.fixture(autouse=True)
def reset_email_rate_limit() -> None:
    """Reset worker-local email rate limit state between tests."""
    email._reset_email_rate_limit()


def test_render_email_template() -> None:
    """Test rendering an email template with context."""
    context = {
        "project_name": "TestProject",
        "email": "test@example.com",
    }
    html_content = email.render_email_template(
        template_name="test_email.html", context=context
    )
    assert html_content is not None
    assert isinstance(html_content, str)
    assert len(html_content) > 0
    # Verify context variables are in the rendered template
    assert "TestProject" in html_content
    assert "test@example.com" in html_content


def test_render_email_template_with_context_variables() -> None:
    """Test that template rendering substitutes context variables correctly."""
    username = random_lower_string()
    password_value = random_lower_string()
    context = {
        "project_name": settings.PROJECT_NAME,
        "username": username,
        "password": password_value,
        "email": "test@example.com",
        "link": settings.FRONTEND_HOST,
    }
    html_content = email.render_email_template(
        template_name="new_account.html", context=context
    )
    assert settings.PROJECT_NAME in html_content
    assert username in html_content
    assert password_value in html_content
    assert settings.FRONTEND_HOST in html_content


def test_render_email_template_missing_template() -> None:
    """Test that rendering fails gracefully with missing template."""
    with pytest.raises(FileNotFoundError):
        email.render_email_template(
            template_name="nonexistent_template.html",
            context={"test": "value"},
        )


def test_generate_test_email() -> None:
    """Test generating a test email."""
    email_to = random_email()
    email_data = email.generate_test_email(email_to=email_to)

    assert email_data is not None
    assert isinstance(email_data, email.EmailData)
    assert email_data.subject == f"{settings.PROJECT_NAME} - Test email"
    assert email_data.html_content is not None
    assert len(email_data.html_content) > 0
    assert email_to in email_data.html_content
    assert settings.PROJECT_NAME in email_data.html_content


def test_generate_reset_password_email() -> None:
    """Test generating a password reset email."""
    email_to = random_email()
    user_email = random_email()
    token = "test-reset-token"

    email_data = email.generate_reset_password_email(
        email_to=email_to, email=user_email, token=token
    )

    assert email_data is not None
    assert isinstance(email_data, email.EmailData)
    expected_subject = (
        f"{settings.PROJECT_NAME} - Password recovery for user {user_email}"
    )
    assert email_data.subject == expected_subject
    assert email_data.html_content is not None
    assert len(email_data.html_content) > 0

    # Verify the reset link is correctly formatted
    expected_link = f"{settings.FRONTEND_HOST}/reset-password?token={token}"
    assert expected_link in email_data.html_content

    # Verify context variables are present
    assert user_email in email_data.html_content
    assert settings.PROJECT_NAME in email_data.html_content
    assert str(settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS) in email_data.html_content


def test_generate_new_account_email() -> None:
    """Test generating a new account email."""
    email_to = random_email()
    username = random_email()
    password = random_lower_string()

    email_data = email.generate_new_account_email(
        email_to=email_to, username=username, password=password
    )

    assert email_data is not None
    assert isinstance(email_data, email.EmailData)
    expected_subject = f"{settings.PROJECT_NAME} - New account for user {username}"
    assert email_data.subject == expected_subject
    assert email_data.html_content is not None
    assert len(email_data.html_content) > 0

    # Verify context variables are present in the rendered template
    assert username in email_data.html_content
    assert password in email_data.html_content
    assert settings.PROJECT_NAME in email_data.html_content
    assert settings.FRONTEND_HOST in email_data.html_content


def test_send_email_disabled() -> None:
    """Test that send_email returns early when emails are disabled."""
    email_to = random_email()
    # emails_enabled is False when SMTP_HOST is None
    with patch("celestscope_backend.core.config.settings.SMTP_HOST", None):
        # Should not raise an exception, just log and return
        email.send_email(
            email_to=email_to,
            subject="Test Subject",
            html_content="<p>Test content</p>",
        )
        # If we get here without exception, the test passes


def test_send_email_with_tls() -> None:
    """Test sending email with TLS enabled."""
    email_to = random_email()
    subject = "Test Subject"
    html_content = "<p>Test content</p>"

    mock_message = MagicMock()
    mock_send_response = MagicMock()
    mock_message.send.return_value = mock_send_response

    with (
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.test.com"),
        patch("celestscope_backend.core.config.settings.SMTP_PORT", 587),
        patch("celestscope_backend.core.config.settings.SMTP_TLS", True),
        patch("celestscope_backend.core.config.settings.SMTP_USER", "user@test.com"),
        patch("celestscope_backend.core.config.settings.SMTP_PASSWORD", "password"),
        patch(
            "celestscope_backend.core.config.settings.EMAILS_FROM_EMAIL",
            "from@test.com",
        ),
        patch("emails.Message", return_value=mock_message) as mock_message_class,
    ):
        email.send_email(
            email_to=email_to,
            subject=subject,
            html_content=html_content,
        )

        # Verify Message was created with correct parameters
        mock_message_class.assert_called_once_with(
            subject=subject,
            html=html_content,
            mail_from=(settings.EMAILS_FROM_NAME, settings.EMAILS_FROM_EMAIL),
            headers=None,
        )

        # Verify send was called with correct SMTP options
        mock_message.send.assert_called_once()
        call_kwargs = mock_message.send.call_args.kwargs
        assert call_kwargs["to"] == email_to
        smtp_options = call_kwargs["smtp"]
        assert smtp_options["host"] == "smtp.test.com"
        assert smtp_options["port"] == 587
        assert smtp_options["tls"]
        assert smtp_options["user"] == "user@test.com"
        assert smtp_options["password"] == "password"
        assert "ssl" not in smtp_options


def test_send_email_returns_failed_when_global_rate_limit_is_exceeded() -> None:
    """Test that send_email blocks sends after the worker-local hourly cap."""
    mock_message = MagicMock()
    mock_send_response = MagicMock(status_code=email.SMTP_SUCCESS_CODE)
    mock_message.send.return_value = mock_send_response

    with (
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.test.com"),
        patch(
            "celestscope_backend.core.config.settings.EMAILS_FROM_EMAIL",
            "from@test.com",
        ),
        patch(
            "celestscope_backend.core.config.settings.EMAIL_GLOBAL_RATE_LIMIT_PER_HOUR",
            1,
        ),
        patch("emails.Message", return_value=mock_message),
    ):
        email.send_email(
            email_to=random_email(),
            subject="First",
            html_content="<p>First</p>",
        )
        delivery_status = email.send_email(
            email_to=random_email(),
            subject="Second",
            html_content="<p>Second</p>",
        )

    assert delivery_status == email.DeliveryStatus.FAILED
    mock_message.send.assert_called_once()


def test_send_email_with_auth() -> None:
    """Test sending email with SMTP authentication."""
    email_to = random_email()
    subject = "Test Subject"
    html_content = "<p>Test content</p>"

    mock_message = MagicMock()
    mock_send_response = MagicMock()
    mock_message.send.return_value = mock_send_response

    smtp_user = "auth_user@test.com"
    smtp_password = "secure_password"

    with (
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.test.com"),
        patch("celestscope_backend.core.config.settings.SMTP_PORT", 587),
        patch("celestscope_backend.core.config.settings.SMTP_TLS", False),
        patch("celestscope_backend.core.config.settings.SMTP_USER", smtp_user),
        patch("celestscope_backend.core.config.settings.SMTP_PASSWORD", smtp_password),
        patch(
            "celestscope_backend.core.config.settings.EMAILS_FROM_EMAIL",
            "from@test.com",
        ),
        patch("emails.Message", return_value=mock_message),
    ):
        email.send_email(
            email_to=email_to,
            subject=subject,
            html_content=html_content,
        )

        # Verify authentication credentials were passed
        mock_message.send.assert_called_once()
        call_kwargs = mock_message.send.call_args.kwargs
        smtp_options = call_kwargs["smtp"]
        assert smtp_options["user"] == smtp_user
        assert smtp_options["password"] == smtp_password


def test_send_email_without_auth() -> None:
    """Test sending email without SMTP authentication."""
    email_to = random_email()
    subject = "Test Subject"
    html_content = "<p>Test content</p>"

    mock_message = MagicMock()
    mock_send_response = MagicMock()
    mock_message.send.return_value = mock_send_response

    with (
        patch("celestscope_backend.core.config.settings.SMTP_HOST", "smtp.test.com"),
        patch("celestscope_backend.core.config.settings.SMTP_PORT", 25),
        patch("celestscope_backend.core.config.settings.SMTP_TLS", False),
        patch("celestscope_backend.core.config.settings.SMTP_USER", None),
        patch("celestscope_backend.core.config.settings.SMTP_PASSWORD", None),
        patch(
            "celestscope_backend.core.config.settings.EMAILS_FROM_EMAIL",
            "from@test.com",
        ),
        patch("emails.Message", return_value=mock_message),
    ):
        email.send_email(
            email_to=email_to,
            subject=subject,
            html_content=html_content,
        )

        # Verify no authentication credentials in SMTP options
        mock_message.send.assert_called_once()
        call_kwargs = mock_message.send.call_args.kwargs
        smtp_options = call_kwargs["smtp"]
        assert "user" not in smtp_options
        assert "password" not in smtp_options
        assert smtp_options["host"] == "smtp.test.com"
        assert smtp_options["port"] == 25


def test_generate_monitoring_alert_email(
    db_session: Session, test_scene: Scene
) -> None:
    """Test generating a monitoring alert email."""
    email_to = random_email()
    monitoring_name = "Test Monitoring"
    scene_image_url = "https://example.com/scene.jpg"
    dashboard_link = f"{settings.FRONTEND_HOST}/dashboard/monitorings/123"

    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Significant changes detected.",
        alert_triggered=True,
        confidence=0.95,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    email_data = email.generate_monitoring_alert_email(
        email_to=email_to,
        interpretation=interpretation,
        signed_scene_image_url=scene_image_url,
        dashboard_link=dashboard_link,
    )

    assert email_data is not None
    assert isinstance(email_data, email.EmailData)
    assert email_data.subject == f"{settings.PROJECT_NAME} - Alert: {monitoring_name}"
    assert email_data.html_content is not None
    assert len(email_data.html_content) > 0

    assert monitoring_name in email_data.html_content
    assert "Significant changes detected." in email_data.html_content
    assert (
        interpretation.scene.images[0].acquisition_datetime.date().isoformat()
        in email_data.html_content
    )
    assert str(round(test_scene.cloud_cover)) in email_data.html_content
    assert "95%" in email_data.html_content
    assert scene_image_url in email_data.html_content
    assert dashboard_link in email_data.html_content


def test_generate_monitoring_alert_email_minimal(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> None:
    """Test generating a monitoring alert email with minimal fields."""
    email_to = random_email()
    interpretation_text = "Detected changes in the area"

    scene = Scene(
        datatake_id="test-datatake-minimal",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/scene_123.tif",
        geometry=TEST_GEOMETRY,
        processed=False,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)

    interpretation = Interpretation(
        scene_id=scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text=interpretation_text,
        alert_triggered=True,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    email_data = email.generate_monitoring_alert_email(
        email_to=email_to,
        interpretation=interpretation,
    )

    assert email_data is not None
    assert isinstance(email_data, email.EmailData)
    assert (
        email_data.subject
        == f"{settings.PROJECT_NAME} - Alert: {scene.monitoring_aoi.monitoring.name}"
    )
    assert scene.monitoring_aoi.monitoring.name in email_data.html_content
    assert interpretation_text in email_data.html_content
    assert (
        scene.images[0].acquisition_datetime.date().isoformat()
        in email_data.html_content
    )


def test_generate_monitoring_confirmation_email() -> None:
    """Test generating a monitoring confirmation email."""
    email_to = random_email()
    dashboard_link = f"{settings.FRONTEND_HOST}/dashboard/monitorings/123"

    monitoring = Monitoring(
        user_id="fake-user-id",
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Test Monitoring",
        description="Monitor snow levels in the Alps",
        active=True,
        monitoring_definition="Detect when snow cover exceeds 50%",
    )

    email_data = email.generate_monitoring_confirmation_email(
        email_to=email_to,
        monitoring=monitoring,
        dashboard_link=dashboard_link,
    )

    assert email_data is not None
    assert isinstance(email_data, email.EmailData)
    assert (
        email_data.subject
        == f"{settings.PROJECT_NAME} - Monitoring Activated: {monitoring.name}"
    )
    assert email_data.html_content is not None
    assert len(email_data.html_content) > 0

    assert monitoring.name in email_data.html_content
    assert monitoring.monitoring_type_title in email_data.html_content
    assert monitoring.description in email_data.html_content
    assert monitoring.monitoring_definition in email_data.html_content
    assert dashboard_link in email_data.html_content


def test_generate_monitoring_confirmation_email_minimal() -> None:
    """Test generating a monitoring confirmation email with minimal fields."""
    email_to = random_email()

    monitoring = Monitoring(
        user_id="fake-user-id",
        monitoring_type=MonitoringType.DEFORESTATION_DETECTION,
        name="Test Monitoring",
        active=True,
    )

    email_data = email.generate_monitoring_confirmation_email(
        email_to=email_to,
        monitoring=monitoring,
    )

    assert email_data is not None
    assert isinstance(email_data, email.EmailData)
    assert (
        email_data.subject
        == f"{settings.PROJECT_NAME} - Monitoring Activated: Test Monitoring"
    )
    assert monitoring.name in email_data.html_content
    assert monitoring.monitoring_type_title in email_data.html_content
