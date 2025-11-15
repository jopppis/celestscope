"""Scene download service for fetching and storing satellite imagery.

This module provides functionality to download scenes from COG (Cloud Optimized GeoTIFF)
imagery using windowed reads based on monitoring AOI geometries. Scenes are stored in
S3-compatible object storage (Hetzner).
"""

import uuid
from typing import Any

import boto3
from botocore.exceptions import ClientError
from rasterio.io import MemoryFile
from rasterio.mask import mask
from shapely import wkt
from shapely.geometry import Polygon, mapping
from tenacity import retry, stop_after_attempt, wait_exponential

from skyglass_backend.constants import SCENE_BUFFER_METERS
from skyglass_backend.core.config import settings


class SceneDownloadError(Exception):
    """Base exception for scene download errors."""


class S3StorageError(Exception):
    """Exception for S3 storage errors."""


class SceneDownloadService:
    """Service for downloading and storing satellite imagery scenes.

    This service downloads scenes from COG imagery using windowed reads
    and stores them in S3-compatible object storage.
    """

    def __init__(
        self,
        s3_endpoint_url: str | None = None,
        s3_access_key_id: str | None = None,
        s3_secret_access_key: str | None = None,
        s3_bucket_name: str | None = None,
        s3_region: str | None = None,
    ) -> None:
        """Initialize the scene download service.

        Args:
            s3_endpoint_url: S3 endpoint URL (defaults to settings).
            s3_access_key_id: S3 access key ID (defaults to settings).
            s3_secret_access_key: S3 secret access key (defaults to settings).
            s3_bucket_name: S3 bucket name (defaults to settings).
            s3_region: S3 region (defaults to settings).
        """
        self.s3_endpoint_url = s3_endpoint_url or settings.S3_ENDPOINT_URL
        self.s3_access_key_id = s3_access_key_id or settings.S3_ACCESS_KEY_ID
        self.s3_secret_access_key = (
            s3_secret_access_key or settings.S3_SECRET_ACCESS_KEY
        )
        self.s3_bucket_name = s3_bucket_name or settings.S3_BUCKET_NAME
        self.s3_region = s3_region or settings.S3_REGION
        self._s3_client: Any | None = None

    @property
    def s3_client(self) -> Any:
        """Get or create S3 client.

        Returns:
            Boto3 S3 client.

        Raises:
            S3StorageError: If S3 credentials are not configured.
        """
        if self._s3_client is None:
            if not self.s3_access_key_id or not self.s3_secret_access_key:
                msg = "S3 credentials not configured"
                raise S3StorageError(msg)

            self._s3_client = boto3.client(
                "s3",
                endpoint_url=self.s3_endpoint_url,
                aws_access_key_id=self.s3_access_key_id,
                aws_secret_access_key=self.s3_secret_access_key,
                region_name=self.s3_region,
            )
        return self._s3_client

    def _buffer_geometry(
        self, geometry_wkt: str, buffer_meters: float = SCENE_BUFFER_METERS
    ) -> Polygon:
        """Buffer a geometry by a specified distance in meters.

        Args:
            geometry_wkt: WKT string of the geometry.
            buffer_meters: Buffer distance in meters.

        Returns:
            Buffered polygon geometry.
        """
        import math

        geom = wkt.loads(geometry_wkt)

        lat = geom.centroid.y
        meters_per_degree_lat = 111320
        meters_per_degree_lon = 111320 * math.cos(math.radians(lat))

        buffer_degrees_lat = buffer_meters / meters_per_degree_lat
        buffer_degrees_lon = buffer_meters / meters_per_degree_lon
        buffer_degrees = (buffer_degrees_lat + buffer_degrees_lon) / 2

        buffered = geom.buffer(buffer_degrees)

        if isinstance(buffered, Polygon):
            return buffered
        msg = f"Expected Polygon after buffering, got {type(buffered)}"
        raise SceneDownloadError(msg)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def download_scene(
        self,
        image_url: str,
        aoi_geometry_wkt: str,
        monitoring_aoi_id: uuid.UUID,
        image_id: uuid.UUID,
    ) -> tuple[str, str, float | None]:
        """Download a scene from COG imagery for a monitoring AOI.

        Args:
            image_url: URL to the COG image.
            aoi_geometry_wkt: WKT string of the monitoring AOI geometry.
            monitoring_aoi_id: UUID of the monitoring AOI.
            image_id: UUID of the image.

        Returns:
            Tuple of (s3_url, scene_geometry_wkt, cloud_cover_percentage).

        Raises:
            SceneDownloadError: If download fails.
        """
        try:
            buffered_geom = self._buffer_geometry(aoi_geometry_wkt)

            with rasterio.open(image_url) as src:
                geom_dict = mapping(buffered_geom)

                out_image, out_transform = mask(
                    src, [geom_dict], crop=True, all_touched=True
                )

                out_meta = src.meta.copy()
                out_meta.update(
                    {
                        "driver": "GTiff",
                        "height": out_image.shape[1],
                        "width": out_image.shape[2],
                        "transform": out_transform,
                        "compress": "lzw",
                    }
                )

                with MemoryFile() as memfile:
                    with memfile.open(**out_meta) as dst:
                        dst.write(out_image)

                    s3_path = self._generate_s3_path(monitoring_aoi_id, image_id)
                    s3_url = self._upload_to_s3(memfile, s3_path)

            scene_geometry_wkt = buffered_geom.wkt
            cloud_cover = None

            return s3_url, scene_geometry_wkt, cloud_cover

        except Exception as e:
            msg = f"Failed to download scene: {e!s}"
            raise SceneDownloadError(msg) from e

    def _generate_s3_path(
        self, monitoring_aoi_id: uuid.UUID, image_id: uuid.UUID
    ) -> str:
        """Generate S3 storage path for a scene.

        Args:
            monitoring_aoi_id: UUID of the monitoring AOI.
            image_id: UUID of the image.

        Returns:
            S3 object key path.
        """
        return f"scenes/{monitoring_aoi_id}/{image_id}.tif"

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
            self.s3_client.put_object(
                Bucket=self.s3_bucket_name,
                Key=s3_path,
                Body=memfile.read(),
                ContentType="image/tiff",
            )

            s3_url = f"s3://{self.s3_bucket_name}/{s3_path}"
            return s3_url

        except ClientError as e:
            msg = f"Failed to upload scene to S3: {e!s}"
            raise S3StorageError(msg) from e

    def generate_signed_url(
        self, s3_path: str, expiration: int = 3600
    ) -> str:
        """Generate a signed URL for accessing a scene in S3.

        Args:
            s3_path: S3 object key path (can be full s3:// URL or just the key).
            expiration: URL expiration time in seconds (default 1 hour).

        Returns:
            Signed URL for accessing the scene.

        Raises:
            S3StorageError: If URL generation fails.
        """
        try:
            if s3_path.startswith("s3://"):
                s3_path = s3_path.replace(f"s3://{self.s3_bucket_name}/", "")

            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.s3_bucket_name, "Key": s3_path},
                ExpiresIn=expiration,
            )
            return url

        except ClientError as e:
            msg = f"Failed to generate signed URL: {e!s}"
            raise S3StorageError(msg) from e
