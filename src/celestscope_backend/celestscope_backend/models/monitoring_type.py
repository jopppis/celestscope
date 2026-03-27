"""Monitoring type models and validation."""

from enum import StrEnum

from sqlmodel import SQLModel

MIN_DEFINITION_LENGTH = 3
MAX_DEFINITION_LENGTH = 1000


class MonitoringValidationError(ValueError):
    """Raised when monitoring validation fails."""


class MonitoringType(StrEnum):
    """Types of monitoring available."""

    NATURAL_LANGUAGE = "natural_language"
    SNOW_DETECTION = "snow_detection"
    WILDFIRE_DETECTION = "wildfire_detection"
    DEFORESTATION_DETECTION = "deforestation_detection"
    MILITARY_BUILDUP_DETECTION = "military_buildup_detection"
    IMAGE_ONLY = "image_only"


AI_MONITORING_TYPES = [
    monitoring_type
    for monitoring_type in MonitoringType
    if monitoring_type != MonitoringType.IMAGE_ONLY
]


def is_ai_monitoring_type(monitoring_type: MonitoringType) -> bool:
    """Check if a monitoring type uses AI analysis."""
    return monitoring_type in AI_MONITORING_TYPES


def validate_monitoring_definition(
    monitoring_type: MonitoringType,
    monitoring_definition: str | None,
    *,
    allow_none: bool = False,
) -> None:
    """Validate that monitoring type and monitoring_definition are compatible.

    Args:
        monitoring_type: The monitoring type
        monitoring_definition: The monitoring definition
        allow_none: Whether None monitoring_definition is allowed for natural language (for updates)

    Raises:
        MonitoringValidationError: If validation fails
    """
    if monitoring_type == MonitoringType.NATURAL_LANGUAGE:
        if monitoring_definition is None:
            if not allow_none:
                msg = (
                    "Natural Language monitoring type requires a monitoring definition"
                )
                raise MonitoringValidationError(msg)
            return

        trimmed = monitoring_definition.strip()
        if not trimmed:
            msg = "Natural Language monitoring definition cannot be empty or contain only whitespace"
            raise MonitoringValidationError(msg)

        if len(trimmed) < MIN_DEFINITION_LENGTH:
            msg = f"Natural Language monitoring definition must be at least {MIN_DEFINITION_LENGTH} characters"
            raise MonitoringValidationError(msg)

        if len(trimmed) > MAX_DEFINITION_LENGTH:
            msg = f"Natural Language monitoring definition cannot exceed {MAX_DEFINITION_LENGTH} characters"
            raise MonitoringValidationError(msg)
    elif monitoring_definition is not None and monitoring_definition.strip():
        msg = f"{monitoring_type.value} monitoring type does not accept custom definitions"
        raise MonitoringValidationError(msg)


class MonitoringTypePublic(SQLModel):
    """Monitoring type public API response model."""

    type: str
    name: str
    description: str
    requires_definition: bool
    is_ai: bool


class MonitoringTypesPublic(SQLModel):
    """Monitoring types list response model."""

    data: list[MonitoringTypePublic]
    count: int
