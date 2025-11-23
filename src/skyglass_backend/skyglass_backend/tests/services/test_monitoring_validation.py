"""Tests for monitoring validation module."""

import uuid

import pytest
from pydantic import ValidationError

from skyglass_backend.models.monitoring import MonitoringCreate
from skyglass_backend.models.monitoring_type import (
    MAX_DEFINITION_LENGTH,
    MIN_DEFINITION_LENGTH,
    MonitoringType,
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
