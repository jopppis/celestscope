"""LLM provider protocol for scene interpretation.

This module defines the abstract interface for LLM providers that can analyze
satellite imagery. Implementations can use different LLM services (Anthropic,
OpenAI, etc.) while maintaining a consistent interface.
"""

from dataclasses import dataclass
from typing import Literal, Protocol

AllowedMediaType = Literal["image/jpeg", "image/png", "image/gif", "image/webp"]


@dataclass
class ImageAnalysisResult:
    """Result from image analysis by an LLM provider."""

    interpretation_text: str
    alert_triggered: bool
    confidence: float | None = None
    model_name: str = ""
    prompt_version: str = ""
    input_tokens: int = 0
    output_tokens: int = 0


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
        image_metadata: dict[str, str] | None = None,
        media_type: AllowedMediaType = "image/png",
    ) -> ImageAnalysisResult:
        """Analyze a satellite image based on a monitoring definition.

        Args:
            image_data: Raw image bytes (JPEG, PNG, or other supported format).
            monitoring_definition: Natural language description of what to monitor for.
            image_metadata: Optional metadata about the image (date, location, etc.).
            media_type: Image MIME type.

        Returns:
            ImageAnalysisResult containing the interpretation and alert status.

        Raises:
            Exception: If the analysis fails.
        """
        ...

    @property
    def model(self) -> str:
        """Name of the model being used."""
        ...
