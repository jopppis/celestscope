"""Anthropic LLM provider for scene interpretation.

This module provides integration with Anthropic's Claude Vision API for analyzing
satellite imagery. It implements the LLMProvider protocol.
"""

import base64
from pathlib import Path

import anthropic
from jinja2 import Environment, FileSystemLoader
from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_exponential

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.services.llm.base import AllowedMediaType, ImageAnalysisResult

logger = get_logger(__name__)


class AnalysisResponse(BaseModel):
    """Structured response from the LLM."""

    interpretation: str = Field(
        description="Detailed interpretation of what is observed in the image"
    )
    alert: bool = Field(
        description="Whether the monitoring condition is met (true) or not (false)"
    )
    confidence: float = Field(
        description="Confidence level in the assessment, ranging from 0.0 to 1.0",
        ge=0,
        le=1.0,
    )


class AnthropicLLMError(Exception):
    """Base exception for Anthropic LLM errors."""


class AnthropicLLMProvider:
    """Anthropic Claude Vision provider for image analysis.

    This provider uses Anthropic's Claude API to analyze satellite imagery
    based on natural language monitoring definitions.
    """

    RETRY_ATTEMPTS = 3
    RETRY_MIN_WAIT = 2
    RETRY_MAX_WAIT = 10

    PROMPT_ID = "generic-v1"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> None:
        """Initialize the Anthropic LLM provider.

        Args:
            api_key: Anthropic API key.
            model: Model to use.
            max_tokens: Maximum tokens for response.

        Raises:
            AnthropicLLMError: If API key is not configured.
        """
        self.api_key = api_key if api_key is not None else settings.ANTHROPIC_API_KEY
        if not self.api_key:
            msg = "Anthropic API key not configured"
            raise AnthropicLLMError(msg)

        self._model = model if model is not None else settings.ANTHROPIC_MODEL
        self.max_tokens = (
            max_tokens if max_tokens is not None else settings.ANTHROPIC_MAX_TOKENS
        )
        self._client: anthropic.Anthropic | None = None

        template_dir = Path(__file__).parent / "templates"
        env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
        self._template = env.get_template(f"{self.PROMPT_ID}.j2")

    @property
    def model(self) -> str:
        """Name of the model being used."""
        return self._model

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
        image_metadata: dict[str, str] | None = None,
    ) -> str:
        """Build the analysis prompt for the LLM.

        Args:
            monitoring_definition: Natural language description of what to monitor.
            image_metadata: Optional metadata about the image.

        Returns:
            Formatted prompt string.
        """
        return self._template.render(
            monitoring_definition=monitoring_definition,
            image_metadata=image_metadata or {},
        )

    @retry(
        stop=stop_after_attempt(RETRY_ATTEMPTS),
        wait=wait_exponential(multiplier=1, min=RETRY_MIN_WAIT, max=RETRY_MAX_WAIT),
        reraise=True,
    )
    def analyze_image(
        self,
        image_data: bytes,
        monitoring_definition: str,
        image_metadata: dict[str, str] | None = None,
        media_type: AllowedMediaType = "image/png",
    ) -> ImageAnalysisResult:
        """Analyze a satellite image using Anthropic's Claude Vision API.

        Args:
            image_data: Raw image bytes (JPEG, PNG, WebP, or GIF).
            monitoring_definition: Natural language description of what to monitor for.
            image_metadata: Optional metadata about the image (date, location, etc.).
            media_type: MIME type of the image.

        Returns:
            ImageAnalysisResult containing the interpretation and alert status.

        Raises:
            AnthropicLLMError: If the analysis fails.
        """
        try:
            prompt = self._build_prompt(monitoring_definition, image_metadata)

            image_b64 = base64.standard_b64encode(image_data).decode("utf-8")

            response = self.client.beta.messages.parse(
                betas=[
                    "structured-outputs-2025-11-13",  # structured outputs is in beta
                ],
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
                                    "media_type": media_type,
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
                output_format=AnalysisResponse,
            )

        except anthropic.APIError as e:
            logger.exception("anthropic api error")
            raise AnthropicLLMError(f"Anthropic API error: {e!s}") from e
        except Exception as e:
            logger.exception("failed to analyze image")
            raise AnthropicLLMError(f"Failed to analyze image: {e!s}") from e

        if response.parsed_output is None:
            raise AnthropicLLMError("Invalid response from LLM")

        return ImageAnalysisResult(
            interpretation_text=response.parsed_output.interpretation,
            alert_triggered=response.parsed_output.alert,
            confidence=response.parsed_output.confidence,
            model_name=self.model,
            prompt_version=self.PROMPT_ID,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
