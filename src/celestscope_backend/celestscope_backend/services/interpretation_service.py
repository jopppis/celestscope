"""Service for interpreting satellite imagery using LLM analysis.

This module provides functionality to analyze processed satellite scenes using
an LLM provider (Anthropic, OpenAI, etc.) based on monitoring definitions.
"""

from typing import TYPE_CHECKING, cast

import boto3
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.core.metrics import (
    LLM_BUDGET_EXCEEDED_REQUESTS_TOTAL,
    LLM_REQUESTS_TOTAL,
    LLM_TOKENS_TOTAL,
)
from celestscope_backend.models import Interpretation, Scene
from celestscope_backend.models.interpretation import InterpretationCreate
from celestscope_backend.services.llm.base import AllowedMediaType, LLMProvider
from celestscope_backend.services.llm_usage_service import (
    LLMBudgetExceededError,
    check_global_budget,
    record_usage,
)
from celestscope_backend.services.monitoring_prompts import get_monitoring_prompt

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

logger = get_logger(__name__)


class InterpretationError(Exception):
    """Base exception for interpretation errors."""


class InterpretationService:
    """Service for interpreting satellite scenes using LLM analysis.

    This service handles the end-to-end workflow of analyzing a satellite scene
    using an LLM provider based on a monitoring definition, and persisting the
    results to the database.
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        s3_client: "S3Client | None" = None,
    ) -> None:
        """Initialize the interpretation service.

        Args:
            llm_provider: LLM provider for analyzing images.
            s3_client: S3 client for downloading scene images.
        """
        self.llm_provider = llm_provider
        self._s3_client = s3_client

    @property
    def s3_client(self) -> "S3Client":
        """Get or create S3 client for downloading scene files."""
        if self._s3_client is None:
            if not settings.STORAGE_S3_ACCESS_KEY or not settings.STORAGE_S3_SECRET_KEY:
                msg = "S3 credentials for accessing assets not configured"
                raise InterpretationError(msg)

            self._s3_client = boto3.client(
                "s3",
                endpoint_url=settings.STORAGE_S3_ENDPOINT,
                aws_access_key_id=settings.STORAGE_S3_ACCESS_KEY,
                aws_secret_access_key=settings.STORAGE_S3_SECRET_KEY,
            )
        return self._s3_client

    def interpret_scene(
        self,
        session: Session,
        scene: Scene,
    ) -> Interpretation:
        """Interpret a satellite scene using LLM analysis.

        Downloads the processed scene image, extracts monitoring definition from
        the associated monitoring, and sends to LLM for analysis. Results are
        persisted to the database.

        Args:
            session: Database session.
            scene: Scene to interpret.

        Returns:
            Created Interpretation record.

        Raises:
            InterpretationError: If interpretation fails.
        """
        if not session.is_modified(scene):
            session.refresh(scene)

        monitoring = scene.monitoring_aoi.monitoring

        monitoring_definition = get_monitoring_prompt(monitoring)

        # Check global budget before making LLM call
        if not check_global_budget(session):
            LLM_BUDGET_EXCEEDED_REQUESTS_TOTAL.inc()
            logger.warning(
                "llm budget exceeded, skipping interpretation",
                scene_id=str(scene.id),
                user_id=str(monitoring.user_id),
            )
            raise LLMBudgetExceededError("Monthly LLM budget exceeded")

        try:
            # Download image from S3
            image_data, media_type = self._download_scene_image(scene)

            # Prepare image metadata (use first image's acquisition time)
            image_metadata = {"Date": scene.images[0].acquisition_datetime.isoformat()}
            if scene.cloud_cover is not None:
                image_metadata["Cloud cover percentage"] = f"{scene.cloud_cover:.0f}%"

            # Call LLM provider for analysis
            result = self.llm_provider.analyze_image(
                image_data=image_data,
                monitoring_definition=monitoring_definition,
                image_metadata=image_metadata,
                media_type=cast(AllowedMediaType, media_type),
            )

            # Create interpretation record
            interpretation_create = InterpretationCreate(
                scene_id=scene.id,
                interpretation_text=result.interpretation_text,
                alert_triggered=result.alert_triggered,
                confidence=result.confidence,
                model_name=result.model_name,
                prompt_version=result.prompt_version,
            )

            interpretation = Interpretation.model_validate(interpretation_create)
            session.add(interpretation)
            session.flush()

            # Record metrics
            LLM_REQUESTS_TOTAL.labels(model=result.model_name, status="success").inc()
            LLM_TOKENS_TOTAL.labels(model=result.model_name, type="input").inc(
                result.input_tokens
            )
            LLM_TOKENS_TOTAL.labels(model=result.model_name, type="output").inc(
                result.output_tokens
            )

            # Record usage for cost tracking
            record_usage(
                session=session,
                user_id=monitoring.user_id,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                model_name=result.model_name,
                interpretation_id=interpretation.id,
            )

        except Exception as e:
            LLM_REQUESTS_TOTAL.labels(
                model=self.llm_provider.model,
                status="failure",
            ).inc()
            logger.exception(
                "failed to interpret scene",
                scene_id=str(scene.id),
                user_id=str(monitoring.user_id),
            )
            raise InterpretationError("Failed to interpret scene") from e

        return interpretation

    def _download_scene_image(self, scene: Scene) -> tuple[bytes, str]:
        """Download scene image from S3.

        Args:
            scene: Scene with URL to image.

        Returns:
            Tuple of Image data as bytes and MIME type.

        Raises:
            InterpretationError: If download fails.
        """
        if not scene.url:
            msg = f"Scene {scene.id} has no URL"
            raise InterpretationError(msg)

        if not scene.url.startswith("s3://"):
            msg = f"Unsupported scene URL format: {scene.url}"
            raise InterpretationError(msg)

        # Parse S3 URL: s3://bucket/key
        parts = scene.url[5:].split("/", 1)
        if len(parts) != 2:  # noqa: PLR2004
            msg = f"Invalid S3 URL: {scene.url}"
            raise InterpretationError(msg)

        try:
            bucket, key = parts
            response = self.s3_client.get_object(Bucket=bucket, Key=key)
            return response["Body"].read(), response["ContentType"]
        except Exception as e:
            msg = f"Failed to download scene image from {scene.url}"
            logger.exception(
                "failed to download scene image",
                scene_id=str(scene.id),
                user_id=str(scene.monitoring_aoi.monitoring.user_id),
                url=scene.url,
            )
            raise InterpretationError(msg) from e
