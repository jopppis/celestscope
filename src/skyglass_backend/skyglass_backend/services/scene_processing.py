"""Scene processing service for processing and storing satellite imagery.

This module provides functionality to process scenes from COG (Cloud Optimized
GeoTIFF) imagery using windowed reads based on monitoring AOI geometries. Scenes
are stored in S3-compatible object storage (Hetzner).
"""

import logging
import uuid
from io import BytesIO
from typing import Any, cast

import boto3
import numpy as np
import planetary_computer
import rasterio
import rasterio.features
import rasterio.windows
from botocore.exceptions import ClientError
from geoalchemy2.shape import from_shape
from mypy_boto3_s3 import S3Client
from PIL import Image
from pyproj import Transformer
from rasterio.io import MemoryFile
from scipy import ndimage
from shapely import box
from shapely.geometry import Polygon
from shapely.ops import transform
from sqlmodel import Session
from tenacity import retry, stop_after_attempt, wait_exponential

from skyglass_backend.constants import CRS_WGS_84, MAX_PIXELS_S2, SCENE_BUFFER_METERS
from skyglass_backend.core.config import settings
from skyglass_backend.models import Monitoring, Scene
from skyglass_backend.utils.projections import buffer_geom_in_meters

logger = logging.getLogger(__name__)

RGB_BAND_COUNT = 3

SCL_DATA_MASK = {
    0: "NO_DATA",
    1: "SATURATED_DEFECTIVE",
    # 3: "CLOUD_SHADOW",
    7: "CLOUD_LOW_PROBA / UNCLASSIFIED",
    8: "CLOUD_MEDIUM_PROBA",
    9: "CLOUD_HIGH_PROBA",
    10: "THIN_CIRRUS",
}


SCL_CLOUD_MASK = {
    # 1: "SATURATED_DEFECTIVE",
    # 3: "CLOUD_SHADOW",
    7: "CLOUD_LOW_PROBA / UNCLASSIFIED",
    8: "CLOUD_MEDIUM_PROBA",
    9: "CLOUD_HIGH_PROBA",
    10: "THIN_CIRRUS",
}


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

    def _fetch_raster(
        self, scene: Scene, bbox: Polygon
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Fetch raster data from COG imagery for a scene.

        Args:
            scene: The scene to fetch raster data for.
            bbox: The bbox to fetch raster for.

        Returns:
            Tuple of (raster data array, rasterio profile).

        Raises:
            SceneProcessingError: If fetching fails.
        """
        logger.info("Fetching raster data for scene %s", scene.id)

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

        except Exception as e:
            msg = f"Failed to fetch raster data: {e!s}"
            raise SceneProcessingError(msg) from e
        else:
            return data, profile

    def _get_scene_cloud_data_cover(
        self, scene: Scene, bbox: Polygon
    ) -> tuple[float | None, float | None]:
        """Get scene cloud cover from SCL layer.

        Args:
            scene: The scene to fetch cloud cover data for.
            bbox: The bbox to fetch cloud cover for.

        Returns:
            Tuple of (cloud cover as a percentage (0-100), data cover as a percentage (0-100)).
        """
        if scene.image.scl_url is None:
            return None, None

        signed_url = self.sign_planetary_computer_url(scene.image.scl_url)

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

                not_nodata_count = np.sum(data != 0)

                cloud_mask = np.isin(data, list(SCL_CLOUD_MASK.keys()))
                cloud_count = np.sum(cloud_mask)
                cloud_cover = (cloud_count / not_nodata_count) * 100

                data_mask = np.isin(data, list(SCL_DATA_MASK.keys()))
                data_count = np.sum(data_mask)
                data_coverage = (
                    1 - (data_count / (data.shape[1] * data.shape[2]))
                ) * 100

        except Exception:
            logger.exception("Failed to get scene cloud cover")
            return None, None
        else:
            return cloud_cover, data_coverage

    def _improve_aoi_boundary_visibility(
        self, boundary_mask: np.ndarray, raster_height: int, raster_width: int
    ) -> np.ndarray:
        """Improve visibility of AOI boundary mask.

        Dilate the boundary to make it visible on larger images.
        """
        boundary_width = int(min((raster_height, raster_width)) * 0.003)
        if boundary_width == 0:
            return boundary_mask

        return ndimage.binary_dilation(boundary_mask, iterations=boundary_width).astype(
            np.uint8
        )

    def _draw_aoi_boundary(
        self,
        rgb_data: np.ndarray,
        aoi_geometry: Polygon,
        profile: dict[str, Any],
        color: tuple[int, int, int] = (255, 0, 255),
    ) -> np.ndarray:
        """Draw AOI boundary on RGB raster data.

        Args:
            rgb_data: RGB raster data in (bands, rows, cols) format.
            aoi_geometry: The AOI geometry to highlight (in WGS84).
            profile: Rasterio profile.
            color: RGB color tuple for the boundary line.
            width: Width of the boundary line in pixels.

        Returns:
            RGB data with drawn boundary.
        """
        to_raster_crs = Transformer.from_crs(
            CRS_WGS_84, profile["crs"], always_xy=True
        ).transform
        aoi_raster_crs = transform(to_raster_crs, aoi_geometry)

        raster_height = rgb_data.shape[1]
        raster_width = rgb_data.shape[2]
        boundary_mask = rasterio.features.rasterize(
            [(aoi_raster_crs.exterior, 1)],
            out_shape=(raster_height, raster_width),
            transform=profile["transform"],
            fill=0,
            dtype=np.uint8,
        )

        boundary_mask = self._improve_aoi_boundary_visibility(
            boundary_mask=boundary_mask,
            raster_height=raster_height,
            raster_width=raster_width,
        )

        # set the color to the boundary on the raster
        for i, channel_color in enumerate(color):
            rgb_data[i] = np.where(boundary_mask, channel_color, rgb_data[i])

        return rgb_data

    def _resize_png(self, png_buffer: BytesIO, max_size: int) -> BytesIO:
        """Resize PNG image if it exceeds max dimension.

        Args:
            png_buffer: BytesIO buffer containing PNG image data.
            max_size: Maximum size for the largest dimension.

        Returns:
            BytesIO containing the resized PNG image data.
        """
        png_buffer.seek(0)
        img = Image.open(png_buffer)

        width, height = img.size
        max_dim = max(width, height)

        if max_dim <= max_size:
            png_buffer.seek(0)
            return png_buffer

        scale_factor = max_size / max_dim
        new_width = int(width * scale_factor)
        new_height = int(height * scale_factor)

        img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

        resized_buffer = BytesIO()
        img_resized.save(resized_buffer, format="PNG")
        resized_buffer.seek(0)

        return resized_buffer

    def _raster_to_png_with_aoi(
        self,
        rgb_data: np.ndarray,
        profile: dict[str, Any],
        aoi_geometry: Polygon,
    ) -> BytesIO:
        """Convert raster data to PNG with highlighted AOI boundary.

        Args:
            rgb_data: Raster data array from rasterio in (bands, rows, cols) format.
            profile: Rasterio profile with transform information.
            aoi_geometry: The AOI geometry to highlight (in WGS84).

        Returns:
            BytesIO containing the PNG image data.

        Raises:
            SceneProcessingError: If conversion fails.
        """
        if rgb_data.shape[0] != RGB_BAND_COUNT:
            msg = "Invalid TCI raster for PNG conversion"
            raise SceneProcessingError(msg)

        rgb_data = self._draw_aoi_boundary(
            rgb_data,
            aoi_geometry,
            profile,
        )

        png_buffer = BytesIO()
        with MemoryFile() as memfile:
            with memfile.open(
                driver="PNG",
                height=rgb_data.shape[1],
                width=rgb_data.shape[2],
                count=RGB_BAND_COUNT,
                dtype=np.uint8,
            ) as dst:
                dst.write(rgb_data)

            png_buffer.write(memfile.read())
            png_buffer.seek(0)

        return self._resize_png(png_buffer, settings.MAX_LLM_IMAGE_SIZE)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def process_scene(
        self,
        session: Session,
        monitoring: Monitoring,
        scene: Scene,
    ) -> None:
        """Process a scene from COG imagery for a monitoring AOI.

        Updates the scene in the database with processed information and marks it as processed.

        Raises:
            SceneProcessingError: If processing fails.
        """
        try:
            buffered_geom = self._buffer_geometry(scene.monitoring_aoi.geometry_shape)
            bbox = box(*buffered_geom.bounds)

            scene.geometry = cast(str, from_shape(bbox, srid=4326))

            scene.cloud_cover, scene.data_coverage = self._get_scene_cloud_data_cover(
                scene, bbox
            )

            if monitoring.max_cloud_cover is not None and scene.cloud_cover is not None:
                scene.skipped = scene.cloud_cover > monitoring.max_cloud_cover
            else:
                scene.skipped = False

            if scene.skipped:
                scene.processed = False
                session.flush()
                return

            data, profile = self._fetch_raster(scene, bbox)

            # Convert to PNG with highlighted AOI boundary
            png_buffer = self._raster_to_png_with_aoi(
                data, profile, scene.monitoring_aoi.geometry_shape
            )

            # Upload PNG to S3
            s3_path = self._generate_s3_path(scene.id, extension="png")
            scene.url = self._upload_to_s3(
                png_buffer, s3_path, content_type="image/png"
            )

            scene.processed = True

            session.flush()

        except Exception as e:
            msg = f"Failed to process scene: {e!s}"
            raise SceneProcessingError(msg) from e

    def _generate_s3_path(self, scene_id: uuid.UUID, extension: str = "tif") -> str:
        """Generate S3 storage path for a scene.

        Args:
            scene_id: UUID of the scene.
            extension: File extension (without dot).

        Returns:
            S3 object key path.
        """
        return f"scenes/{scene_id}.{extension}"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def _upload_to_s3(
        self, file_buffer: BytesIO, s3_path: str, content_type: str = "image/tiff"
    ) -> str:
        """Upload a file to S3 storage.

        Args:
            file_buffer: BytesIO buffer containing the file data.
            s3_path: S3 object key path.
            content_type: MIME type of the file.

        Returns:
            S3 URL to the uploaded file.

        Raises:
            S3StorageError: If upload fails.
        """
        try:
            file_buffer.seek(0)
            self.storage_s3_client.put_object(
                Bucket=self.storage_bucket,
                Key=s3_path,
                Body=file_buffer.read(),
                ContentType=content_type,
            )

        except ClientError as e:
            msg = f"Failed to upload scene to S3: {e!s}"
            raise S3StorageError(msg) from e

        return f"s3://{self.storage_bucket}/{s3_path}"
