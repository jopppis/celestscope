"""Anthropic LLM provider for scene interpretation.

This module provides integration with Anthropic's Claude Vision API for analyzing
satellite imagery. It implements the LLMProvider protocol to allow easy swapping
with other LLM providers.
"""

import base64
import logging
from typing import Any

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from skyglass_backend.core.config import settings
from skyglass_backend.services.llm_provider import ImageAnalysisResult

logger = logging.getLogger(__name__)


class AnthropicLLMError(Exception):
    """Base exception for Anthropic LLM errors."""


class AnthropicLLMProvider:
    """Anthropic Claude Vision provider for image analysis.

    This provider uses Anthropic's Claude API to analyze satellite imagery
    based on natural language monitoring definitions.
    """

    DEFAULT_MODEL = "claude-3-5-sonnet-20241022"
    DEFAULT_MAX_TOKENS = 1024
    PROMPT_VERSION = "v1"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> None:
        """Initialize the Anthropic LLM provider.

        Args:
            api_key: Anthropic API key. If None, uses settings.ANTHROPIC_API_KEY.
            model: Model to use. Defaults to DEFAULT_MODEL.
            max_tokens: Maximum tokens for response. Defaults to DEFAULT_MAX_TOKENS.

        Raises:
            AnthropicLLMError: If API key is not configured.
        """
        self.api_key = api_key or settings.ANTHROPIC_API_KEY
        if not self.api_key:
            msg = "Anthropic API key not configured"
            raise AnthropicLLMError(msg)

        self.model = model or self.DEFAULT_MODEL
        self.max_tokens = max_tokens or self.DEFAULT_MAX_TOKENS
        self._client: anthropic.Anthropic | None = None

    @property
    def client(self) -> anthropic.Anthropic:
        """Get or create the Anthropic client.

        Returns:
            Initialized Anthropic client.
        """
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=self.api_key)
        return self._client

    def _build_prompt(
        self,
        monitoring_definition: str,
        image_metadata: dict[str, str | float | None] | None = None,
    ) -> str:
        """Build the analysis prompt for the LLM.

        Args:
            monitoring_definition: Natural language description of what to monitor.
            image_metadata: Optional metadata about the image.

        Returns:
            Formatted prompt string.
        """
        prompt_parts = [
            "You are analyzing a satellite image to monitor for specific conditions.",
            f"\nMonitoring Definition: {monitoring_definition}",
        ]

        if image_metadata:
            prompt_parts.append("\nImage Metadata:")
            for key, value in image_metadata.items():
                if value is not None:
                    prompt_parts.append(f"- {key}: {value}")

        prompt_parts.extend([
            "\nAnalyze the image and provide:",
            "1. A detailed interpretation of what you observe",
            "2. Whether the monitoring condition is met (YES/NO)",
            "3. Your confidence level (0.0-1.0) in this assessment",
            "\nFormat your response as:",
            "INTERPRETATION: [your detailed interpretation]",
            "ALERT: [YES or NO]",
            "CONFIDENCE: [0.0-1.0]",
        ])

        return "\n".join(prompt_parts)

    def _parse_response(self, response_text: str) -> dict[str, Any]:
        """Parse the LLM response into structured data.

        Args:
            response_text: Raw response text from the LLM.

        Returns:
            Dictionary with interpretation, alert_triggered, and confidence.

        Raises:
            AnthropicLLMError: If response parsing fails.
        """
        lines = response_text.strip().split("\n")
        result: dict[str, Any] = {
            "interpretation_text": "",
            "alert_triggered": False,
            "confidence": None,
        }

        for line in lines:
            line = line.strip()
            if line.startswith("INTERPRETATION:"):
                result["interpretation_text"] = line.split(":", 1)[1].strip()
            elif line.startswith("ALERT:"):
                alert_value = line.split(":", 1)[1].strip().upper()
                result["alert_triggered"] = alert_value == "YES"
            elif line.startswith("CONFIDENCE:"):
                try:
                    confidence_str = line.split(":", 1)[1].strip()
                    result["confidence"] = float(confidence_str)
                except ValueError:
                    logger.warning("Failed to parse confidence value: %s", confidence_str)

        if not result["interpretation_text"]:
            result["interpretation_text"] = response_text

        return result

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def analyze_image(
        self,
        image_data: bytes,
        monitoring_definition: str,
        image_metadata: dict[str, str | float | None] | None = None,
    ) -> ImageAnalysisResult:
        """Analyze a satellite image using Anthropic's Claude Vision API.

        Args:
            image_data: Raw image bytes (JPEG, PNG, WebP, or GIF).
            monitoring_definition: Natural language description of what to monitor for.
            image_metadata: Optional metadata about the image (date, location, etc.).

        Returns:
            ImageAnalysisResult containing the interpretation and alert status.

        Raises:
            AnthropicLLMError: If the analysis fails.
        """
        try:
            prompt = self._build_prompt(monitoring_definition, image_metadata)

            image_b64 = base64.standard_b64encode(image_data).decode("utf-8")

            message = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": image_b64,
                                },
                            },
                            {
                                "type": "text",
                                "text": prompt,
                            },
                        ],
                    }
                ],
            )

            response_text = message.content[0].text  # type: ignore[union-attr]
            parsed = self._parse_response(response_text)

            logger.info(
                "Image analysis completed. Alert triggered: %s",
                parsed["alert_triggered"],
            )

            return ImageAnalysisResult(
                interpretation_text=parsed["interpretation_text"],
                alert_triggered=parsed["alert_triggered"],
                confidence=parsed["confidence"],
                model_name=self.model,
            )

        except anthropic.APIError as e:
            msg = f"Anthropic API error: {e!s}"
            logger.exception(msg)
            raise AnthropicLLMError(msg) from e
        except Exception as e:
            msg = f"Failed to analyze image: {e!s}"
            logger.exception(msg)
            raise AnthropicLLMError(msg) from e
