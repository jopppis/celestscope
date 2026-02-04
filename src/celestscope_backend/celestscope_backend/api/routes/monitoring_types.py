"""Monitoring types API endpoints."""

from fastapi import APIRouter, HTTPException

from celestscope_backend.models.monitoring_type import (
    MonitoringType,
    MonitoringTypePublic,
    MonitoringTypesPublic,
    is_ai_monitoring_type,
)
from celestscope_backend.services.monitoring_prompts import PREDEFINED_PROMPTS

router = APIRouter(prefix="/monitoring-types", tags=["monitoring-types"])


def get_monitoring_type_info(monitoring_type: MonitoringType) -> MonitoringTypePublic:
    """Get public information about a monitoring type."""
    type_names = {
        MonitoringType.NATURAL_LANGUAGE: "Natural Language",
        MonitoringType.SNOW_DETECTION: "Snow Detection",
        MonitoringType.WILDFIRE_DETECTION: "Wildfire Detection",
        MonitoringType.DEFORESTATION_DETECTION: "Deforestation Detection",
        MonitoringType.MILITARY_BUILDUP_DETECTION: "Military Buildup Detection",
        MonitoringType.IMAGE_ONLY: "Image Only",
    }

    type_descriptions = {
        MonitoringType.NATURAL_LANGUAGE: "Define custom monitoring criteria using natural language. You can describe what you want to monitor in your own words.",
        MonitoringType.IMAGE_ONLY: "Receive satellite images without AI analysis. Cloud cover filtering applies.",
        **{mt: PREDEFINED_PROMPTS[mt] for mt in PREDEFINED_PROMPTS},
    }

    return MonitoringTypePublic(
        type=monitoring_type.value,
        name=type_names[monitoring_type],
        description=type_descriptions[monitoring_type],
        requires_definition=monitoring_type == MonitoringType.NATURAL_LANGUAGE,
        is_ai=is_ai_monitoring_type(monitoring_type),
    )


@router.get("/")
def list_monitoring_types() -> MonitoringTypesPublic:
    """List all available monitoring types with their descriptions.

    Returns a list of all predefined monitoring types that users can choose
    from when creating a new monitoring. Each type includes its name, description,
    and whether it requires a custom monitoring definition.

    Returns:
        MonitoringTypesPublic: List of all available monitoring types
    """
    types = [get_monitoring_type_info(mt) for mt in MonitoringType]
    return MonitoringTypesPublic(data=types, count=len(types))


@router.get("/{monitoring_type}")
def get_monitoring_type(monitoring_type: str) -> MonitoringTypePublic:
    """Get detailed information for a specific monitoring type.

    Retrieves the full description and configuration requirements for a specific
    monitoring type.

    Args:
        monitoring_type: Monitoring type identifier (e.g., 'natural_language', 'snow_detection').

    Returns:
        MonitoringTypePublic: Detailed information about the monitoring type including:
            - type: Internal type identifier
            - name: Human-readable name
            - description: Full description of what this monitoring type detects
            - requires_definition: Whether user must provide custom definition

    Raises:
        HTTPException: 404 if monitoring type does not exist.
    """
    try:
        mt = MonitoringType(monitoring_type)
    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=f"Monitoring type '{monitoring_type}' not found",
        ) from e

    return get_monitoring_type_info(mt)
