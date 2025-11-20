"""Scene processing service for processing and storing satellite imagery.

This module provides functionality to process scenes from COG (Cloud Optimized
GeoTIFF) imagery using windowed reads based on monitoring AOI geometries. Scenes
are stored in S3-compatible object storage (Hetzner).
"""

import uuid
from typing import cast

import boto3
import planetary_computer
import rasterio
import rasterio.windows
from botocore.exceptions import ClientError
from geoalchemy2.shape import from_shape
from mypy_boto3_s3 import S3Client
from pyproj import Transformer
from rasterio.io import MemoryFile
from shapely import box
from shapely.geometry import Polygon
from shapely.ops import transform
from tenacity import retry, stop_after_attempt, wait_exponential

from skyglass_backend.constants import CRS_WGS_84, MAX_PIXELS_S2, SCENE_BUFFER_METERS
from skyglass_backend.core.config import settings
from skyglass_backend.models import Scene
from skyglass_backend.utils.projections import buffer_geom_in_meters


class SceneProcessingError(Exception):
    """Base exception for scene processing errors."""


class S3StorageError(Exception):
    """Exception for S3 storage errors."""


class SceneProcessingService:
    """Service for processing and storing satellite imagery scenes.

    This service processes scenes from COG imagery using windowed reads
    and stores them in S3-compatible object storage.
    """

    def __init__(
        self, s3_client: S3Client | None = None, storage_bucket: str | None = None
    ) -> None:
        """Initialize the scene processing service."""
        self._storage_s3_client = s3_client
        self.storage_bucket = (
            storage_bucket if storage_bucket is not None else settings.STORAGE_S3_BUCKET
        )

    @property
    def storage_s3_client(self) -> S3Client:
        """Get or create S3 client for storing scene files.

        Raises:
            S3StorageError: If S3 credentials are not configured.
        """
        if self._storage_s3_client is None:
            if not settings.STORAGE_S3_ACCESS_KEY or not settings.STORAGE_S3_SECRET_KEY:
                msg = "S3 credentials for storing assets not configured"
                raise S3StorageError(msg)

            self._storage_s3_client = boto3.client(
                "s3",
                endpoint_url=settings.STORAGE_S3_ENDPOINT,
                aws_access_key_id=settings.STORAGE_S3_ACCESS_KEY,
                aws_secret_access_key=settings.STORAGE_S3_SECRET_KEY,
            )
        return self._storage_s3_client

    @staticmethod
    def sign_planetary_computer_url(url: str) -> str:
        """Sign Planetary Computer url.

        The assets in Planetary Computer require authentication for access. Sign
        an url to Planetary Computer asset so that it can be accessed.
        """
        return cast(str, planetary_computer.sign(url))

    def _buffer_geometry(
        self, geometry: Polygon, buffer_meters: float = SCENE_BUFFER_METERS
    ) -> Polygon:
        """Buffer a geometry by a specified distance in meters."""
        return buffer_geom_in_meters(
            geometry, crs=CRS_WGS_84, distance_meters=buffer_meters
        )

    def _validate_window(self, window: rasterio.windows.Window) -> None:
        """Validate a window before reading to avoid large reads."""
        if window.width * window.height > MAX_PIXELS_S2:
            raise SceneProcessingError(
                f"Scene too large: {window.width}x{window.height} pixels"
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def process_scene(
        self,
        scene: Scene,
    ) -> None:
        """Process a scene from COG imagery for a monitoring AOI.

        Updates the scene in the database with processed information and marks it as processed.

        Raises:
            SceneProcessingError: If processing fails.
        """
        buffered_geom = self._buffer_geometry(scene.monitoring_aoi.geometry_shape)
        bbox = box(*buffered_geom.bounds)

        signed_url = self.sign_planetary_computer_url(scene.image.url)

        try:
            with rasterio.open(signed_url) as src:
                to_utm = Transformer.from_crs(
                    CRS_WGS_84, src.crs, always_xy=True
                ).transform

                bbox_raster_crs = transform(to_utm, bbox)

                window = rasterio.windows.from_bounds(
                    *bbox_raster_crs.bounds, transform=src.transform
                )

                self._validate_window(window)

                data = src.read(window=window, boundless=True)

                window_transform = src.window_transform(window)

                profile = src.profile.copy()
                profile.update(
                    {
                        "height": window.height,
                        "width": window.width,
                        "transform": window_transform,
                    }
                )

            with MemoryFile() as memfile:
                with memfile.open(**profile) as dataset:
                    dataset.write(data)
                # dataset closed, memfile still open
                s3_path = self._generate_s3_path(scene.id)
                s3_url = self._upload_to_s3(memfile, s3_path)

            cloud_cover = None

            # Update scene in database
            scene.url = s3_url
            scene.geometry = cast(str, from_shape(bbox, srid=4326))
            scene.cloud_cover = cloud_cover
            scene.processed = True

        except Exception as e:
            msg = f"Failed to process scene: {e!s}"
            raise SceneProcessingError(msg) from e

    def _generate_s3_path(self, scene_id: uuid.UUID) -> str:
        """Generate S3 storage path for a scene."""
        return f"scenes/{scene_id}.tif"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def _upload_to_s3(self, memfile: MemoryFile, s3_path: str) -> str:
        """Upload a file to S3 storage.

        Args:
            memfile: Rasterio MemoryFile containing the scene data.
            s3_path: S3 object key path.

        Returns:
            S3 URL to the uploaded file.

        Raises:
            S3StorageError: If upload fails.
        """
        try:
            memfile.seek(0)
            self.storage_s3_client.put_object(
                Bucket=self.storage_bucket,
                Key=s3_path,
                Body=memfile.read(),
                ContentType="image/tiff",
            )

        except ClientError as e:
            msg = f"Failed to upload scene to S3: {e!s}"
            raise S3StorageError(msg) from e

        return f"s3://{self.storage_bucket}/{s3_path}"
