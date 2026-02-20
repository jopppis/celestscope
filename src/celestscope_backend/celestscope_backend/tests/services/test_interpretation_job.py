"""Tests for the interpretation job service."""

from unittest.mock import Mock, patch

import pytest
from sqlmodel import Session, select

from celestscope_backend.models import Interpretation, Scene
from celestscope_backend.services import (
    InterpretationJobService,
    NotificationService,
    NotificationServiceError,
)


@pytest.fixture
def interpretation_job_service() -> InterpretationJobService:
    """Create an interpretation job service with mocked dependencies."""
    storage_service = Mock()
    storage_service.try_generate_signed_scene_url = Mock(
        return_value="https://example.com/signed-url"
    )
    notification_service = NotificationService(storage_service=storage_service)

    return InterpretationJobService(
        interpretation_service=Mock(),
        notification_service=notification_service,
    )


@pytest.fixture
def mock_get_engine(db_session: Session):
    """Mock get_engine to return the test database engine."""
    with patch("celestscope_backend.services.interpretation_job.get_engine") as mock:
        mock.return_value = db_session.get_bind()
        yield mock


def test_process_uninterpreted_scenes_sends_notification_on_alert(
    interpretation_job_service: InterpretationJobService,
    db_session: Session,
    test_scene: Scene,
    mock_get_engine: Session,
):
    """Test that notifications are sent when interpretation triggers alert."""
    test_scene.processed = True
    db_session.add(test_scene)
    db_session.commit()

    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Significant changes detected.",
        alert_triggered=True,
        confidence=0.95,
    )

    interpretation_job_service.interpretation_service.interpret_scene = Mock(
        return_value=interpretation
    )
    interpretation_job_service.notification_service.schedule_ai_alert_notification = (
        Mock()
    )

    interpretation_job_service.run(db_session)

    interpretation_job_service.interpretation_service.interpret_scene.assert_called_once()
    interpretation_job_service.notification_service.schedule_ai_alert_notification.assert_called_once()


def test_process_uninterpreted_scenes_no_notification_when_no_alert(
    interpretation_job_service: InterpretationJobService,
    db_session: Session,
    test_scene_no_alert_interpretation: Scene,
    mock_get_engine: Session,
):
    """Test that no notification is sent when interpretation doesn't trigger alert."""
    interpretation = Interpretation(
        scene_id=test_scene_no_alert_interpretation.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="No significant changes detected.",
        alert_triggered=False,
        confidence=0.2,
    )

    interpretation_job_service.interpretation_service.interpret_scene = Mock(
        return_value=interpretation
    )
    interpretation_job_service.notification_service.schedule_ai_alert_notification = (
        Mock()
    )

    interpretation_job_service.run(db_session)

    interpretation_job_service.interpretation_service.interpret_scene.assert_called_once()
    interpretation_job_service.notification_service.schedule_ai_alert_notification.assert_not_called()


def test_notification_failure_does_not_rollback_interpretation(
    interpretation_job_service: InterpretationJobService,
    db_session: Session,
    test_scene: Scene,
    mock_get_engine: Session,
):
    """Test that notification failures don't rollback the interpretation."""
    test_scene.processed = True
    db_session.add(test_scene)
    db_session.commit()

    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Changes detected.",
        alert_triggered=True,
        confidence=0.8,
    )

    def mock_interpret_scene(*args, **kwargs):
        db_session.add(interpretation)
        db_session.flush()
        return interpretation

    interpretation_job_service.interpretation_service.interpret_scene = Mock(
        side_effect=mock_interpret_scene
    )
    interpretation_job_service.notification_service.schedule_ai_alert_notification = (
        Mock(side_effect=NotificationServiceError("Email failed"))
    )

    interpretation_job_service.run(db_session)

    interpretation_job_service.interpretation_service.interpret_scene.assert_called_once()
    interpretation_job_service.notification_service.schedule_ai_alert_notification.assert_called_once()

    db_interpretations = db_session.exec(
        select(Interpretation).join(Scene).where(Scene.id == test_scene.id)
    ).all()

    assert len(db_interpretations) == 1
    db_interpretation = db_interpretations[0]
    assert db_interpretation is not None
    assert db_interpretation.alert_triggered
    assert db_interpretation.notification is None
