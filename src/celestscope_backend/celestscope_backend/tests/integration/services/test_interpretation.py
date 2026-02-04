"""Integration tests for interpretation workflow with mocked data."""

from unittest.mock import Mock, patch

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from celestscope_backend.models import (
    Interpretation,
    Monitoring,
    Scene,
)
from celestscope_backend.services import InterpretationService
from celestscope_backend.services.llm.base import ImageAnalysisResult


def test_interpretation_workflow(
    db_session: Session, test_monitoring: Monitoring, test_scene: Scene
):
    """Test end-to-end interpretation workflow.

    This test verifies that:
    1. Scene can be interpreted using InterpretationService
    2. LLM response is properly parsed and stored
    3. Scene and Interpretation are correctly linked
    4. Database relationships work correctly
    """
    # Create mock LLM provider
    mock_llm_provider = Mock()
    mock_llm_provider.analyze_image.return_value = ImageAnalysisResult(
        interpretation_text="Snow cover detected in 45% of the monitored area",
        alert_triggered=True,
        confidence=0.88,
        model_name="claude-3-5-sonnet",
        prompt_version="generic-v1",
    )

    # Create InterpretationService
    interpretation_service = InterpretationService(
        llm_provider=mock_llm_provider,
    )

    # Mock S3 download
    with patch.object(
        interpretation_service,
        "_download_scene_image",
        return_value=(b"test-tiff-data", "image/png"),
    ):
        # Run interpretation
        interpretation = interpretation_service.interpret_scene(db_session, test_scene)

        # Verify interpretation was created and persisted
        assert interpretation is not None
        assert interpretation.scene_id == test_scene.id
        assert (
            interpretation.interpretation_text
            == "Snow cover detected in 45% of the monitored area"
        )
        assert interpretation.alert_triggered == True
        assert interpretation.confidence == 0.88

        # Verify we can query interpretation from database
        db_interpretation = db_session.exec(
            select(Interpretation).where(Interpretation.id == interpretation.id)
        ).first()

        assert db_interpretation is not None
        assert db_interpretation.scene_id == test_scene.id
        assert (
            db_interpretation.interpretation_text == interpretation.interpretation_text
        )

        # Verify relationships work
        assert (
            db_interpretation.scene.images[0].product_id
            == test_scene.images[0].product_id
        )
        assert (
            db_interpretation.scene.monitoring_aoi.monitoring.name
            == test_monitoring.name
        )


def test_interpretation_unique_constraint(db_session: Session, test_scene_alt: Scene):
    """Test that only one interpretation can exist per scene."""
    # Create first interpretation
    interpretation1 = Interpretation(
        scene_id=test_scene_alt.id,
        interpretation_text="Test interpretation",
        alert_triggered=False,
        confidence=0.5,
        model_name="test-model",
        prompt_version="v1",
    )
    db_session.add(interpretation1)
    db_session.commit()

    # Try to create second interpretation - should fail due to unique constraint
    interpretation2 = Interpretation(
        scene_id=test_scene_alt.id,
        interpretation_text="Second interpretation",
        alert_triggered=True,
        confidence=0.8,
        model_name="test-model",
        prompt_version="v1",
    )
    db_session.add(interpretation2)

    with pytest.raises(IntegrityError):
        db_session.commit()
