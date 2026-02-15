"""Scene processing service for processing and storing satellite imagery.

This module provides functionality to process scenes from COG (Cloud Optimized
GeoTIFF) imagery using odc-stac for mosaicking multiple images from the same
satellite pass. Scenes are stored in S3-compatible object storage (Hetzner).
"""

import uuid
from io import BytesIO
from typing import TYPE_CHECKING, cast

import boto3
import numpy as np
import rasterio
import rioxarray as rxr
import xarray as xr
from affine import Affine
from botocore.exceptions import ClientError
from geoalchemy2.shape import from_shape
from PIL import Image, ImageDraw
from pyproj import CRS, Transformer
from shapely import box
from shapely.geometry import Polygon
from shapely.ops import transform
from sqlmodel import Session
from tenacity import retry, stop_after_attempt, wait_exponential

from celestscope_backend.constants import (
    CRS_WGS_84,
    MAX_PIXELS_S2,
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
    SCENE_BUFFER_METERS,
)
from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger
from celestscope_backend.models import Monitoring, Scene
from celestscope_backend.services.stac_client import STACClient
from celestscope_backend.utils.projections import buffer_geom_in_meters
from celestscope_backend.utils.stac_helpers import fetch_stac_items, load_mosaic

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

logger = get_logger(__name__)

# Additional radiometric offset in Sentinel-2 L2A products after Jan 2022
# https://forum.step.esa.int/t/info-introduction-of-additional-radiometric-offset-in-pb04-00-products/35431
RADIO_ADD_OFFSET = -1000

_ = rxr  # rioxarray import allows to use xarray.Dataset.rio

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

AOI_BOUNDARY_WIDTH_PERCENT = 0.006  # 0.6% of the image width or height


class SceneProcessingError(Exception):
    """Base exception for scene processing errors."""


class S3StorageError(Exception):
    """Exception for S3 storage errors."""


class SceneProcessingService:
    """Service for processing and storing satellite imagery scenes.

    This service processes scenes using by mosaicking multiple images
    from the same satellite pass and stores them in S3-compatible object storage.
    """

    def __init__(
        self,
        s3_client: "S3Client | None" = None,
        storage_bucket: str | None = None,
        stac_client: STACClient | None = None,
    ) -> None:
        """Initialize the scene processing service."""
        self._storage_s3_client = s3_client
        self.storage_bucket = (
            storage_bucket if storage_bucket is not None else settings.STORAGE_S3_BUCKET
        )
        self.stac_client = stac_client or STACClient(
            api_url=PLANETARY_COMPUTER_STAC_API_URL,
            collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
        )

    @property
    def storage_s3_client(self) -> "S3Client":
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

    def _buffer_geometry(
        self, geometry: Polygon, buffer_meters: float = SCENE_BUFFER_METERS
    ) -> Polygon:
        """Buffer a geometry by a specified distance in meters."""
        return buffer_geom_in_meters(
            geometry, crs=CRS_WGS_84, distance_meters=buffer_meters
        )

    def _get_scene_cloud_data_cover(
        self, image_mosaic: xr.Dataset
    ) -> tuple[float | None, float | None]:
        """Calculate cloud and data coverage from Sentinel-2 STAC items.

        Args:
            image_mosaic: xarray Dataset with SCL band.

        Returns:
            Tuple of (cloud_cover_percent, data_coverage_percent).
        """
        scl_data = image_mosaic.get("SCL")

        if scl_data is None:
            return None, 0.0

        data = scl_data.values

        if data.ndim == 3:  # noqa: PLR2004
            # Take first timestep if multiple
            data = data[0]

        not_nodata_count = np.sum(data != 0)
        if not_nodata_count == 0:
            return None, 0.0

        cloud_mask = np.isin(data, list(SCL_CLOUD_MASK.keys()))
        cloud_count = np.sum(cloud_mask)
        cloud_cover = float((cloud_count / not_nodata_count) * 100)

        # Count valid data pixels (pixels NOT in SCL_DATA_MASK)
        bad_data_mask = np.isin(data, list(SCL_DATA_MASK.keys()))
        valid_data_count = np.sum(~bad_data_mask)
        total_pixels = data.shape[0] * data.shape[1]
        data_coverage = float((valid_data_count / total_pixels) * 100)

        return cloud_cover, data_coverage

    def _get_true_color_array(self, ds: xr.Dataset) -> np.ndarray:
        """Get true color array.

        Generate optimized true color array from xarray Dataset. This helps to
        improve the visual quality of the image.

        Uses Sentinel Hub L2A optimized visualization algorithm:
        - Contrast enhancement with highlight compression
        - Gamma correction with shadow preservation
        - Saturation boost
        - sRGB encoding

        See: https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/l2a_optimized/

        Args:
            ds: xarray Dataset with B04 (red), B03 (green), B02 (blue) bands.

        Returns:
            numpy array in (3, height, width) format as uint8.
        """
        red = ds["B04"].values
        green = ds["B03"].values
        blue = ds["B02"].values

        # There should be time dimension with single timestep
        if red.ndim != 3:  # noqa: PLR2004
            raise SceneProcessingError("Red band should have time dimension")

        if red.shape != green.shape or red.shape != blue.shape:
            raise SceneProcessingError(
                "Red, green, and blue bands should have the same shape"
            )

        if red.shape[0] != 1:
            raise SceneProcessingError("RGB bands should have single timestep")

        red = red[0]
        green = green[0]
        blue = blue[0]

        # Convert to reflectance (0-1 range, can exceed 1 for bright surfaces)
        red = (red.astype(np.float32) + RADIO_ADD_OFFSET) / 10000
        green = (green.astype(np.float32) + RADIO_ADD_OFFSET) / 10000
        blue = (blue.astype(np.float32) + RADIO_ADD_OFFSET) / 10000

        red = self._apply_s2_l2a_optimized_contrast_gamma(red)
        green = self._apply_s2_l2a_optimized_contrast_gamma(green)
        blue = self._apply_s2_l2a_optimized_contrast_gamma(blue)

        red, green, blue = self._apply_s2_l2a_optimized_saturation(red, green, blue)

        # Apply sRGB encoding and convert to uint8 (nan_to_num handles nodata pixels)
        red = np.nan_to_num(self._srgb_encode(red) * 255).astype(np.uint8)
        green = np.nan_to_num(self._srgb_encode(green) * 255).astype(np.uint8)
        blue = np.nan_to_num(self._srgb_encode(blue) * 255).astype(np.uint8)

        return np.stack([red, green, blue], axis=0)

    def _apply_s2_l2a_optimized_contrast_gamma(self, band: np.ndarray) -> np.ndarray:
        """Apply Sentinel-2 L2A optimized visualization contrast and gamma adjustments.

        Args:
            band: Single band reflectance values (0-1+ range).

        Returns:
            Adjusted band values (0-1 range).
        """
        max_reflectance = 3.0
        midpoint = 0.13
        gamma = 1.8
        gamma_offset = 0.01

        # Contrast adjustment with highlight compression
        ar = np.clip(band / max_reflectance, 0, 1)
        tx_norm = midpoint / max_reflectance
        adjusted = (
            ar * (ar * (tx_norm + 1 - 1) - 1) / (ar * (2 * tx_norm - 1) - tx_norm)
        )
        adjusted = np.clip(adjusted, 0, 1)

        # Gamma correction with offset to preserve shadows
        gamma_offset_pow = gamma_offset**gamma
        gamma_range = (1 + gamma_offset) ** gamma - gamma_offset_pow
        result = ((adjusted + gamma_offset) ** gamma - gamma_offset_pow) / gamma_range

        return cast(np.ndarray, np.clip(result, 0, 1))

    def _apply_s2_l2a_optimized_saturation(
        self, r: np.ndarray, g: np.ndarray, b: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Enhance color saturation.

        Args:
            r: Red band values (0-1 range).
            g: Green band values (0-1 range).
            b: Blue band values (0-1 range).

        Returns:
            Saturation-enhanced RGB arrays.
        """
        saturation = 1.2
        avg = (r + g + b) / 3.0 * (1 - saturation)
        return (
            np.clip(avg + r * saturation, 0, 1),
            np.clip(avg + g * saturation, 0, 1),
            np.clip(avg + b * saturation, 0, 1),
        )

    def _srgb_encode(self, channel: np.ndarray) -> np.ndarray:
        """Apply sRGB gamma encoding.

        Args:
            channel: Linear RGB values (0-1 range).

        Returns:
            sRGB encoded values (0-1 range).
        """
        return np.where(
            channel <= 0.0031308,  # noqa: PLR2004
            12.92 * channel,
            1.055 * np.power(channel, 1 / 2.4) - 0.055,
        )

    def _get_transform_from_xarray(self, ds: xr.Dataset) -> Affine:
        """Extract affine transform from xarray Dataset.

        Args:
            ds: xarray Dataset with spatial dimensions.

        Returns:
            Affine transform.
        """
        # Get coordinate arrays
        x_coords = ds.coords["x"].values
        y_coords = ds.coords["y"].values

        # Calculate pixel size from coordinates
        x_res = abs(x_coords[1] - x_coords[0]) if len(x_coords) > 1 else 10.0
        y_res = abs(y_coords[1] - y_coords[0]) if len(y_coords) > 1 else 10.0

        # Get origin (top-left corner)
        x_origin = x_coords[0] - x_res / 2
        y_origin = y_coords[0] + y_res / 2  # y increases downward in image

        return Affine(x_res, 0.0, x_origin, 0.0, -y_res, y_origin)

    def _validate_window(self, window: rasterio.windows.Window) -> None:
        """Validate a window before reading to avoid large reads."""
        if window.width * window.height > MAX_PIXELS_S2:
            raise SceneProcessingError(
                f"Scene too large: {window.width}x{window.height} pixels"
            )

    def _draw_aoi_boundary_on_image(
        self,
        img: Image.Image,
        aoi_geometry: Polygon,
        crs: CRS,
        affine_transform: Affine,
        color: tuple[int, int, int] = (255, 0, 255),
    ) -> Image.Image:
        """Draw AOI boundary on PIL Image with smooth vector lines.

        Args:
            img: PIL Image to draw on.
            aoi_geometry: The AOI geometry (in WGS84).
            crs: CRS of the image.
            affine_transform: Affine transform from pixel to world coordinates.
            color: RGB color for the boundary.

        Returns:
            Image with boundary drawn.
        """
        to_raster_crs = Transformer.from_crs(CRS_WGS_84, crs, always_xy=True).transform
        aoi_raster_crs = transform(to_raster_crs, aoi_geometry)

        inv_transform = ~affine_transform
        pixel_coords = [
            inv_transform * (x, y) for x, y in aoi_raster_crs.exterior.coords
        ]

        line_width = max(1, int(min(img.size) * AOI_BOUNDARY_WIDTH_PERCENT))

        draw = ImageDraw.Draw(img)
        draw.line(pixel_coords, fill=color, width=line_width)

        return img

    def _resize_image(
        self, img: Image.Image, max_size: int, format: str = "WEBP", quality: int = 85
    ) -> BytesIO:
        """Resize image if it exceeds max dimension and save in specified format.

        Args:
            img: PIL Image to resize.
            max_size: Maximum size for the largest dimension.
            format: Output format (WEBP, PNG, etc.).
            quality: Quality for lossy formats (1-100).

        Returns:
            BytesIO containing the resized image data.
        """
        width, height = img.size
        max_dim = max(width, height)

        if max_dim > max_size:
            scale_factor = max_size / max_dim
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

        output_buffer = BytesIO()
        if format == "WEBP":
            img.save(output_buffer, format=format, quality=quality)
        else:
            img.save(output_buffer, format=format)
        output_buffer.seek(0)

        return output_buffer

    def _create_thumbnail(
        self, img: Image.Image, size: int, quality: int = 80
    ) -> BytesIO:
        """Create a square thumbnail from an image.

        Args:
            img: PIL Image to create thumbnail from.
            size: Size of the square thumbnail.
            quality: WebP quality (1-100).

        Returns:
            BytesIO containing the thumbnail WebP data.
        """
        width, height = img.size
        min_dim = min(width, height)

        # Center crop to square
        left = (width - min_dim) // 2
        top = (height - min_dim) // 2
        right = left + min_dim
        bottom = top + min_dim

        img_cropped = img.crop((left, top, right, bottom))

        # Only downscale, don't upscale small images
        if min_dim > size:
            img_thumbnail = img_cropped.resize((size, size), Image.Resampling.LANCZOS)
        else:
            img_thumbnail = img_cropped

        thumbnail_buffer = BytesIO()
        img_thumbnail.save(thumbnail_buffer, format="WEBP", quality=quality)
        thumbnail_buffer.seek(0)

        return thumbnail_buffer

    def _get_scene_image_with_aoi(
        self,
        ds: xr.Dataset,
        aoi_geometry: Polygon,
    ) -> Image.Image:
        """Convert xarray Dataset to PIL Image with highlighted AOI boundary.

        Applies Sentinel Hub L2A true color optimized visualization
        algorithm for contrast enhancement, gamma correction, and saturation
        boost.

        Args:
            ds: xarray Dataset with B04, B03, B02 bands.
            aoi_geometry: The AOI geometry to highlight (in WGS84).

        Returns:
            PIL Image with AOI boundary drawn.
        """
        rgb_data = self._get_true_color_array(ds)
        img_array = np.transpose(rgb_data, (1, 2, 0))
        img = Image.fromarray(img_array, mode="RGB")

        return self._draw_aoi_boundary_on_image(
            img, aoi_geometry, ds.rio.crs, ds.rio.transform()
        )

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

        Uses odc-stac to mosaic multiple images from the same satellite pass
        (datatake) into a single image. Updates the scene in the database with
        processed information and marks it as processed.

        Raises:
            SceneProcessingError: If processing fails.
        """
        try:
            buffered_geom = self._buffer_geometry(scene.monitoring_aoi.geometry_shape)
            bbox = box(*buffered_geom.bounds)

            scene.geometry = cast(str, from_shape(bbox, srid=4326))

            # Fetch and sign STAC items for all linked images
            signed_items = fetch_stac_items(self.stac_client, scene, signed=True)

            logger.info(
                "processing scene",
                scene_id=str(scene.id),
                user_id=str(scene.monitoring_aoi.monitoring.user_id),
                image_count=len(signed_items),
            )

            image_mosaic = load_mosaic(
                signed_items,
                bbox,
                bands=["SCL", "B04", "B03", "B02"],
                groupby="s2:datatake_id",
            )

            scene.cloud_cover, scene.data_coverage = self._get_scene_cloud_data_cover(
                image_mosaic
            )

            # Check cloud cover threshold
            if monitoring.max_cloud_cover is not None and scene.cloud_cover is not None:
                scene.skipped = scene.cloud_cover > monitoring.max_cloud_cover
            elif scene.data_coverage == 0.0:
                scene.skipped = True
            else:
                scene.skipped = False

            # Check min data coverage threshold
            if (
                not scene.skipped
                and monitoring.min_data_coverage is not None
                and scene.data_coverage is not None
            ):
                scene.skipped = scene.data_coverage < monitoring.min_data_coverage

            if scene.skipped:
                scene.processed = False
                session.flush()
                return

            scene_image = self._get_scene_image_with_aoi(
                image_mosaic, scene.monitoring_aoi.geometry_shape
            )

            # Create WebP image (resized for LLM if needed)
            webp_buffer = self._resize_image(
                scene_image, settings.MAX_LLM_IMAGE_SIZE, format="WEBP", quality=85
            )

            # Create thumbnail
            thumbnail_buffer = self._create_thumbnail(scene_image, size=300, quality=80)

            # Upload WebP to S3
            s3_path = self._generate_s3_path(scene.id, extension="webp")
            scene.url = self._upload_to_s3(
                webp_buffer, s3_path, content_type="image/webp"
            )

            # Upload thumbnail to S3
            thumbnail_s3_path = self._generate_s3_path(scene.id, extension="thumb.webp")
            scene.thumbnail_url = self._upload_to_s3(
                thumbnail_buffer, thumbnail_s3_path, content_type="image/webp"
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
