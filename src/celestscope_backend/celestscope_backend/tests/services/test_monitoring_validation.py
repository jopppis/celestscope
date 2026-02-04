"""Tests for monitoring validation module."""

import uuid

import pytest
from pydantic import ValidationError

from celestscope_backend.models.monitoring import MonitoringCreate
from celestscope_backend.models.monitoring_type import (
    AI_MONITORING_TYPES,
    MAX_DEFINITION_LENGTH,
    MIN_DEFINITION_LENGTH,
    MonitoringType,
    is_ai_monitoring_type,
)


class TestValidateNaturalLanguageDefinition:
    """Tests for Natural Language monitoring definition validation."""

    def test_valid_definition_passes(self) -> None:
        """Test that a valid natural language definition passes validation."""
        definition = "Detect construction activity in the monitored area"
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition=definition,
        )

    def test_none_monitoring_definition_raises_error(self) -> None:
        """Test that None monitoring_definition raises validation error."""
        with pytest.raises(ValidationError, match="requires a monitoring definition"):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=MonitoringType.NATURAL_LANGUAGE,
                monitoring_definition=None,
            )

    def test_empty_string_raises_error(self) -> None:
        """Test that empty string monitoring_definition raises validation error."""
        with pytest.raises(ValidationError, match="empty or contain only whitespace"):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=MonitoringType.NATURAL_LANGUAGE,
                monitoring_definition="",
            )

    def test_whitespace_only_raises_error(self) -> None:
        """Test that whitespace-only monitoring_definition raises validation error."""
        with pytest.raises(ValidationError, match="empty or contain only whitespace"):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=MonitoringType.NATURAL_LANGUAGE,
                monitoring_definition="   \n\t   ",
            )

    def test_too_short_definition_raises_error(self) -> None:
        """Test that definition shorter than minimum length raises error."""
        short_definition = "a" * (MIN_DEFINITION_LENGTH - 1)
        with pytest.raises(
            ValidationError,
            match=f"at least {MIN_DEFINITION_LENGTH} characters",
        ):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=MonitoringType.NATURAL_LANGUAGE,
                monitoring_definition=short_definition,
            )

    def test_minimum_length_definition_passes(self) -> None:
        """Test that definition at minimum length passes validation."""
        min_definition = "a" * MIN_DEFINITION_LENGTH
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition=min_definition,
        )

    def test_too_long_definition_raises_error(self) -> None:
        """Test that definition longer than maximum length raises error."""
        long_definition = "a" * (MAX_DEFINITION_LENGTH + 1)
        with pytest.raises(
            ValidationError,
            match=f"cannot exceed {MAX_DEFINITION_LENGTH} characters",
        ):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=MonitoringType.NATURAL_LANGUAGE,
                monitoring_definition=long_definition,
            )

    def test_maximum_length_definition_passes(self) -> None:
        """Test that definition at maximum length passes validation."""
        max_definition = "a" * MAX_DEFINITION_LENGTH
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition=max_definition,
        )

    def test_definition_with_leading_trailing_whitespace(self) -> None:
        """Test that definition with whitespace is validated on trimmed length."""
        definition = "   " + ("a" * MIN_DEFINITION_LENGTH) + "   "
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition=definition,
        )


class TestValidatePredefinedTypeDefinition:
    """Tests for predefined monitoring type definition validation."""

    @pytest.mark.parametrize(
        "monitoring_type",
        [
            MonitoringType.SNOW_DETECTION,
            MonitoringType.WILDFIRE_DETECTION,
            MonitoringType.DEFORESTATION_DETECTION,
            MonitoringType.MILITARY_BUILDUP_DETECTION,
        ],
    )
    def test_none_monitoring_definition_passes(
        self, monitoring_type: MonitoringType
    ) -> None:
        """Test that None monitoring_definition passes validation for predefined types."""
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=monitoring_type,
            monitoring_definition=None,
        )

    def test_empty_string_monitoring_definition_passes(self) -> None:
        """Test that empty string monitoring_definition passes validation for predefined types."""
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.SNOW_DETECTION,
            monitoring_definition="",
        )

    def test_whitespace_only_monitoring_definition_passes(self) -> None:
        """Test that whitespace-only monitoring_definition passes for predefined types."""
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.SNOW_DETECTION,
            monitoring_definition="   ",
        )

    def test_non_empty_monitoring_definition_raises_error(self) -> None:
        """Test that non-empty monitoring_definition raises error for predefined types."""
        with pytest.raises(ValidationError, match="does not accept custom definitions"):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=MonitoringType.SNOW_DETECTION,
                monitoring_definition="Custom definition",
            )

    @pytest.mark.parametrize(
        "monitoring_type",
        [
            MonitoringType.SNOW_DETECTION,
            MonitoringType.WILDFIRE_DETECTION,
            MonitoringType.DEFORESTATION_DETECTION,
            MonitoringType.MILITARY_BUILDUP_DETECTION,
        ],
    )
    def test_all_predefined_types_reject_custom_definitions(
        self, monitoring_type: MonitoringType
    ) -> None:
        """Test that all predefined types reject custom definitions."""
        with pytest.raises(ValidationError):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=monitoring_type,
                monitoring_definition="Custom definition",
            )


class TestValidationExamples:
    """Test validation with realistic examples."""

    @pytest.mark.parametrize(
        "definition",
        [
            "Detect construction activity including excavation and heavy machinery",
            "Alert if agricultural crops show signs of stress or disease",
            "Monitor water levels and alert if the reservoir is below 50% capacity",
            "Detect new roads or infrastructure development in the area",
            "Alert if there are signs of landslides or soil erosion on the hillside",
        ],
    )
    def test_realistic_natural_language_definitions(self, definition: str) -> None:
        """Test that realistic natural language definitions pass validation."""
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition=definition,
        )

    def test_long_detailed_definition(self) -> None:
        """Test that a long, detailed definition passes validation."""
        definition = (
            "Monitor the construction site for any activity. Alert if you observe: "
            "1) Heavy machinery such as excavators, bulldozers, or cranes, "
            "2) New foundations or building structures, "
            "3) Material stockpiles including concrete, steel, or lumber, "
            "4) Newly cleared or leveled ground, "
            "5) Construction vehicles or worker presence. "
            "Provide detailed information about what type of activity is observed "
            "and the approximate scale of the construction."
        )
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition=definition,
        )


class TestImageOnlyMonitoringType:
    """Tests for IMAGE_ONLY monitoring type validation."""

    def test_image_only_with_none_definition_passes(self) -> None:
        """Test that IMAGE_ONLY with no definition passes validation."""
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.IMAGE_ONLY,
            monitoring_definition=None,
        )

    def test_image_only_with_empty_definition_passes(self) -> None:
        """Test that IMAGE_ONLY with empty definition passes validation."""
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.IMAGE_ONLY,
            monitoring_definition="",
        )

    def test_image_only_with_whitespace_definition_passes(self) -> None:
        """Test that IMAGE_ONLY with whitespace-only definition passes validation."""
        MonitoringCreate(
            user_id=uuid.uuid4(),
            name="Test",
            monitoring_type=MonitoringType.IMAGE_ONLY,
            monitoring_definition="   ",
        )

    def test_image_only_with_custom_definition_raises_error(self) -> None:
        """Test that IMAGE_ONLY rejects custom definitions."""
        with pytest.raises(ValidationError, match="does not accept custom definitions"):
            MonitoringCreate(
                user_id=uuid.uuid4(),
                name="Test",
                monitoring_type=MonitoringType.IMAGE_ONLY,
                monitoring_definition="Custom definition",
            )


class TestAIMonitoringTypeHelpers:
    """Tests for AI monitoring type helper functions."""

    def test_ai_monitoring_types_excludes_image_only(self) -> None:
        """Test that AI_MONITORING_TYPES does not include IMAGE_ONLY."""
        assert MonitoringType.IMAGE_ONLY not in AI_MONITORING_TYPES

    def test_ai_monitoring_types_includes_all_ai_types(self) -> None:
        """Test that AI_MONITORING_TYPES includes all AI monitoring types."""
        expected_ai_types = {
            MonitoringType.NATURAL_LANGUAGE,
            MonitoringType.SNOW_DETECTION,
            MonitoringType.WILDFIRE_DETECTION,
            MonitoringType.DEFORESTATION_DETECTION,
            MonitoringType.MILITARY_BUILDUP_DETECTION,
        }
        assert set(AI_MONITORING_TYPES) == expected_ai_types

    def test_is_ai_monitoring_type_returns_true_for_ai_types(self) -> None:
        """Test that is_ai_monitoring_type returns True for AI types."""
        assert is_ai_monitoring_type(MonitoringType.NATURAL_LANGUAGE) is True
        assert is_ai_monitoring_type(MonitoringType.SNOW_DETECTION) is True
        assert is_ai_monitoring_type(MonitoringType.WILDFIRE_DETECTION) is True
        assert is_ai_monitoring_type(MonitoringType.DEFORESTATION_DETECTION) is True
        assert is_ai_monitoring_type(MonitoringType.MILITARY_BUILDUP_DETECTION) is True

    def test_is_ai_monitoring_type_returns_false_for_image_only(self) -> None:
        """Test that is_ai_monitoring_type returns False for IMAGE_ONLY."""
        assert is_ai_monitoring_type(MonitoringType.IMAGE_ONLY) is False

    def test_ai_monitoring_types_is_subset_of_all_types(self) -> None:
        """Test that AI_MONITORING_TYPES is a subset of all MonitoringType values."""
        all_types = set(MonitoringType)
        assert set(AI_MONITORING_TYPES).issubset(all_types)

    def test_all_types_are_either_ai_or_image_only(self) -> None:
        """Test that every MonitoringType is either AI or IMAGE_ONLY."""
        for monitoring_type in MonitoringType:
            if monitoring_type == MonitoringType.IMAGE_ONLY:
                assert is_ai_monitoring_type(monitoring_type) is False
            else:
                assert is_ai_monitoring_type(monitoring_type) is True
