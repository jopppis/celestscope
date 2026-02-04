"""Predefined monitoring prompts for specific detection types.

This module contains fixed monitoring definitions for predefined monitoring types.
These prompts are used by the interpretation service for specialized detection tasks.
"""

from celestscope_backend.models import Monitoring, MonitoringType

PREDEFINED_PROMPTS = {
    MonitoringType.SNOW_DETECTION: "Detect whether there is snow or ice cover visible in the monitored area. Look for white coverage on the ground, frozen water bodies, or snow-covered vegetation.",
    MonitoringType.WILDFIRE_DETECTION: "Detect signs of active wildfires, smoke plumes, fire damage, or burned areas in the monitored area. Look for smoke, fire, charred vegetation, or recently burned ground.",
    MonitoringType.DEFORESTATION_DETECTION: "Detect forest clearing, logging operations, or significant vegetation loss in the monitored area. Look for cleared land, logging roads, tree removal, or areas of missing forest cover.",
    MonitoringType.MILITARY_BUILDUP_DETECTION: "Detect military vehicles, equipment, encampments, or troop concentrations in the monitored area. Look for military vehicles, tents, equipment staging areas, or organized formations.",
}


class PrompotGenerationError(Exception):
    """Base exception for prompt generation."""


def get_monitoring_prompt(monitoring: Monitoring) -> str:
    """Get the monitoring prompt for a given monitoring type.

    For predefined types, returns the fixed prompt from PREDEFINED_PROMPTS.

    For natural Language prompots, returns the user-provided monitoring_definition.

    Returns:
        The monitoring prompt to use for interpretation.

    Raises:
        PrompotGenerationError: If the prompt cannot be generated.
    """
    if monitoring.monitoring_type == MonitoringType.NATURAL_LANGUAGE:
        if not monitoring.monitoring_definition:
            msg = "Natural Language monitoring type requires monitoring_definition"
            raise PrompotGenerationError(msg)
        return monitoring.monitoring_definition

    if monitoring.monitoring_type in PREDEFINED_PROMPTS:
        return PREDEFINED_PROMPTS[monitoring.monitoring_type]

    msg = f"Unknown monitoring type: {monitoring.monitoring_type}"
    raise PrompotGenerationError(msg)
