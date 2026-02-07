"""Tests for InterpretationService."""

from unittest.mock import Mock, patch

import pytest
from sqlmodel import Session

from celestscope_backend.models import (
    Image,
    Monitoring,
    MonitoringAOI,
    Scene,
    User,
)
from celestscope_backend.models.scene_image import SceneImage
from celestscope_backend.services import InterpretationError, InterpretationService
from celestscope_backend.services.llm.base import ImageAnalysisResult


@pytest.fixture
def mock_llm_provider():
    """Create a mock LLM provider."""
    provider = Mock()
    provider.analyze_image.return_value = ImageAnalysisResult(
        interpretation_text="Snow detected in northern section",
        alert_triggered=True,
        confidence=0.92,
        model_name="claude-3-5-sonnet",
        prompt_version="generic-v1",
    )
    return provider


@pytest.fixture
def interpretation_service(mock_llm_provider):
    """Create an InterpretationService with mock LLM provider."""
    return InterpretationService(
        llm_provider=mock_llm_provider,
    )


def test_interpret_scene_success(
    interpretation_service,
    db_session: Session,
    test_monitoring: Monitoring,
    test_scene: User,
):
    """Test successful scene interpretation."""
    # Mock S3 download
    with patch.object(
        interpretation_service,
        "_download_scene_image",
        return_value=(b"fake-image-data", "image/fake"),
    ):
        interpretation = interpretation_service.interpret_scene(db_session, test_scene)

    # Verify interpretation was created
    assert interpretation.scene_id == test_scene.id
    assert interpretation.interpretation_text == "Snow detected in northern section"
    assert interpretation.alert_triggered == True
    assert interpretation.confidence == 0.92
    assert interpretation.model_name == "claude-3-5-sonnet"
    assert interpretation.prompt_version == "generic-v1"

    # Verify LLM provider was called with correct parameters
    interpretation_service.llm_provider.analyze_image.assert_called_once()
    call_args = interpretation_service.llm_provider.analyze_image.call_args
    assert call_args.kwargs["image_data"] == b"fake-image-data"
    assert (
        call_args.kwargs["monitoring_definition"]
        == test_monitoring.monitoring_definition
    )
    assert call_args.kwargs["media_type"] == "image/fake"


def test_interpret_scene_without_url(
    interpretation_service,
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_image: Image,
):
    """Test interpretation fails when scene has no URL."""
    scene = Scene(
        datatake_id="test-datatake-no-url",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url=None,  # No URL
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    with pytest.raises(InterpretationError, match="Failed to interpret scene"):
        interpretation_service.interpret_scene(db_session, scene)


def test_interpret_scene_invalid_s3_url(
    interpretation_service,
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_image: Image,
):
    """Test interpretation fails with invalid S3 URL."""
    scene = Scene(
        datatake_id="test-datatake-invalid-url",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="invalid-url",  # Invalid S3 URL
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    with pytest.raises(InterpretationError, match="Failed to interpret scene"):
        interpretation_service.interpret_scene(db_session, scene)


def test_interpret_scene_s3_download_error(
    interpretation_service,
    db_session: Session,
    test_scene: Scene,
):
    """Test interpretation fails when S3 download fails."""
    with (
        patch.object(
            interpretation_service,
            "_download_scene_image",
            side_effect=InterpretationError("Download failed"),
        ),
        pytest.raises(InterpretationError, match="Failed to interpret scene"),
    ):
        interpretation_service.interpret_scene(db_session, test_scene)


def test_interpret_scene_llm_error(
    interpretation_service,
    db_session: Session,
    test_scene: Scene,
):
    """Test interpretation fails when LLM provider fails."""
    # Make LLM provider fail
    interpretation_service.llm_provider.analyze_image.side_effect = ValueError(
        "API error"
    )

    with (
        patch.object(
            interpretation_service,
            "_download_scene_image",
            return_value=(b"fake-image-data", "image/fake"),
        ),
        pytest.raises(InterpretationError, match="Failed to interpret scene"),
    ):
        interpretation_service.interpret_scene(db_session, test_scene)


def test_interpret_scene_budget_exceeded(
    interpretation_service,
    db_session: Session,
    test_scene: Scene,
):
    """Test interpretation fails when global LLM budget is exceeded."""
    from celestscope_backend.services.llm_usage_service import LLMBudgetExceededError

    with (
        patch(
            "celestscope_backend.services.interpretation_service.check_global_budget",
            return_value=False,
        ),
        pytest.raises(LLMBudgetExceededError, match="Monthly LLM budget exceeded"),
    ):
        interpretation_service.interpret_scene(db_session, test_scene)

    # LLM provider should not be called when budget exceeded
    interpretation_service.llm_provider.analyze_image.assert_not_called()
