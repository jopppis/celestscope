"""LLM provider protocol for scene interpretation.

This module defines the abstract interface for LLM providers that can analyze
satellite imagery. Implementations can use different LLM services (Anthropic,
OpenAI, etc.) while maintaining a consistent interface.
"""

from typing import Protocol


class ImageAnalysisResult:
    """Result from image analysis by an LLM provider."""

    def __init__(
        self,
        interpretation_text: str,
        alert_triggered: bool,
        confidence: float | None = None,
        model_name: str = "",
        prompt_version: str = "",
    ) -> None:
        """Initialize the image analysis result.

        Args:
            interpretation_text: The LLM's interpretation of the image.
            alert_triggered: Whether an alert should be triggered based on the analysis.
            confidence: Confidence score (0.0-1.0) if available.
            model_name: Name of the model used for analysis.
            prompt_version: Version of the prompt template used.
        """
        self.interpretation_text = interpretation_text
        self.alert_triggered = alert_triggered
        self.confidence = confidence
        self.model_name = model_name
        self.prompt_version = prompt_version


class LLMProvider(Protocol):
    """Protocol for LLM providers that can analyze images.

    This protocol defines the interface that all LLM provider implementations
    must follow. It allows for easy swapping between different LLM services
    (Anthropic, OpenAI, etc.) without changing the rest of the application.
    """

    def analyze_image(
        self,
        image_data: bytes,
        monitoring_definition: str,
        image_metadata: dict[str, str | float | None] | None = None,
    ) -> ImageAnalysisResult:
        """Analyze a satellite image based on a monitoring definition.

        Args:
            image_data: Raw image bytes (JPEG, PNG, or other supported format).
            monitoring_definition: Natural language description of what to monitor for.
            image_metadata: Optional metadata about the image (date, location, etc.).

        Returns:
            ImageAnalysisResult containing the interpretation and alert status.

        Raises:
            Exception: If the analysis fails.
        """
        ...
