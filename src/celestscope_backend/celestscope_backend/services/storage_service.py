"""Service for managing S3 storage operations."""

from io import BytesIO
from typing import TYPE_CHECKING

import boto3
from botocore.exceptions import ClientError

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.models import Scene

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

logger = get_logger(__name__)


class StorageServiceError(Exception):
    """Base exception for storage service errors."""


class StorageService:
    """Service for managing S3 storage operations.

    This service handles S3 client initialization, file uploads/downloads,
    and signed URL generation.
    """

    def __init__(
        self,
        s3_client: "S3Client | None" = None,
        storage_bucket: str | None = None,
    ) -> None:
        """Initialize the storage service.

        Args:
            s3_client: Optional S3 client (for testing).
            storage_bucket: Optional S3 bucket name (for testing).
        """
        self._s3_client = s3_client
        self.storage_bucket = (
            storage_bucket if storage_bucket is not None else settings.STORAGE_S3_BUCKET
        )

    @property
    def s3_client(self) -> "S3Client":
        """Get or create S3 client."""
        if self._s3_client is None:
            if not settings.STORAGE_S3_ACCESS_KEY or not settings.STORAGE_S3_SECRET_KEY:
                msg = "S3 credentials not configured"
                raise StorageServiceError(msg)

            self._s3_client = boto3.client(
                "s3",
                endpoint_url=settings.STORAGE_S3_ENDPOINT,
                aws_access_key_id=settings.STORAGE_S3_ACCESS_KEY,
                aws_secret_access_key=settings.STORAGE_S3_SECRET_KEY,
            )
        return self._s3_client

    def generate_signed_url(
        self, s3_url: str | None, expiration: int = 604800
    ) -> str | None:
        """Generate a signed URL for an S3 path.

        Args:
            s3_url: S3 URL in format s3://bucket/key.
            expiration: URL expiration time in seconds (default: 7 days).

        Returns:
            Signed URL or None if URL is empty/None.

        Raises:
            StorageServiceError: If URL generation fails.
        """
        if not s3_url:
            return None

        if not s3_url.startswith("s3://"):
            msg = f"Unsupported URL format: {s3_url}"
            raise StorageServiceError(msg)

        parts = s3_url[5:].split("/", 1)
        if len(parts) != 2:  # noqa: PLR2004
            msg = f"Invalid S3 URL: {s3_url}"
            raise StorageServiceError(msg)

        try:
            bucket, key = parts
            return self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": key},
                ExpiresIn=expiration,
            )
        except Exception as e:
            logger.exception("failed to generate signed url", url=s3_url)
            raise StorageServiceError(
                f"Failed to generate signed URL for {s3_url}"
            ) from e

    def try_generate_signed_url(
        self, s3_url: str | None, expiration: int = 604800
    ) -> str | None:
        """Generate a signed URL and return None when generation fails.

        Args:
            s3_url: S3 URL in format s3://bucket/key.
            expiration: URL expiration time in seconds (default: 7 days).

        Returns:
            Signed URL or None when URL is missing/invalid or signing fails.
        """
        try:
            return self.generate_signed_url(s3_url, expiration)
        except StorageServiceError:
            return None

    def try_generate_signed_scene_url(
        self, scene: Scene, expiration: int = 604800
    ) -> str | None:
        """Generate a signed scene image URL and return None on failure.

        Args:
            scene: Scene with URL to image.
            expiration: URL expiration time in seconds (default: 7 days).

        Returns:
            Signed URL or None when scene has no URL or signing fails.
        """
        return self.try_generate_signed_url(scene.url, expiration)

    def try_generate_signed_scene_thumbnail_url(
        self, scene: Scene, expiration: int = 604800
    ) -> str | None:
        """Generate a signed scene thumbnail URL and return None on failure.

        Args:
            scene: Scene with thumbnail URL.
            expiration: URL expiration time in seconds (default: 7 days).

        Returns:
            Signed thumbnail URL or None when scene has no thumbnail URL or signing fails.
        """
        return self.try_generate_signed_url(scene.thumbnail_url, expiration)

    def upload_file(
        self,
        file_buffer: BytesIO,
        key: str,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload a file to S3 storage.

        Args:
            file_buffer: BytesIO buffer containing the file data.
            key: S3 object key path.
            content_type: MIME type of the file.

        Returns:
            S3 URL to the uploaded file.

        Raises:
            StorageServiceError: If upload fails.
        """
        try:
            file_buffer.seek(0)
            self.s3_client.put_object(
                Bucket=self.storage_bucket,
                Key=key,
                Body=file_buffer.read(),
                ContentType=content_type,
            )
        except ClientError as e:
            msg = f"Failed to upload file to S3: {e!s}"
            raise StorageServiceError(msg) from e

        return f"s3://{self.storage_bucket}/{key}"

    def download_file(self, s3_url: str) -> tuple[bytes, str]:
        """Download file from S3.

        Args:
            s3_url: S3 URL in format s3://bucket/key.

        Returns:
            Tuple of file data as bytes and MIME type (ContentType).

        Raises:
            StorageServiceError: If download fails.
        """
        if not s3_url.startswith("s3://"):
            msg = f"Unsupported URL format: {s3_url}"
            raise StorageServiceError(msg)

        parts = s3_url[5:].split("/", 1)
        if len(parts) != 2:  # noqa: PLR2004
            msg = f"Invalid S3 URL: {s3_url}"
            raise StorageServiceError(msg)

        try:
            bucket, key = parts
            response = self.s3_client.get_object(Bucket=bucket, Key=key)
            return response["Body"].read(), response["ContentType"]
        except Exception as e:
            msg = f"Failed to download file from {s3_url}"
            logger.exception("failed to download file", url=s3_url)
            raise StorageServiceError(msg) from e

    def get_storage_metrics(self) -> tuple[int, int]:
        """Get storage usage metrics.

        Returns:
            Tuple of (total_size_bytes, total_object_count).
        """
        try:
            total_size = 0
            total_objects = 0

            paginator = self.s3_client.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=self.storage_bucket):
                if "Contents" in page:
                    for obj in page["Contents"]:
                        total_size += obj["Size"]
                        total_objects += 1

        except Exception as e:
            logger.exception("failed to collect storage metrics")
            raise StorageServiceError("Failed to collect storage metrics") from e

        else:
            return total_size, total_objects
