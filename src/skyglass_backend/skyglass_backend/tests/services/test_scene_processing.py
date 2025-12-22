"""Tests for scene processing service."""

import uuid
from collections.abc import Generator
from io import BytesIO
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
import rasterio
from botocore.exceptions import ClientError
from geoalchemy2.shape import from_shape
from PIL import Image
from shapely import wkt
from shapely.geometry import Polygon, box

from skyglass_backend.constants import CRS_WGS_84, SCENE_BUFFER_METERS
from skyglass_backend.models import Scene
from skyglass_backend.services import (
    S3StorageError,
    SceneProcessingError,
    SceneProcessingService,
)
from skyglass_backend.utils.projections import buffer_geom_in_meters


@pytest.fixture
def mock_s3_client():
    """Create a mock S3 client."""
    client = MagicMock()
    client.put_object.return_value = {"ETag": "test-etag"}
    client.generate_presigned_url.return_value = "https://signed-url.example.com"
    return client


@pytest.fixture
def scene_processing_service(mock_s3_client) -> Generator[SceneProcessingService]:
    """Create a SceneProcessingService instance with mocked S3."""
    with patch("skyglass_backend.services.scene_processing.settings") as mock_settings:
        mock_settings.STORAGE_S3_ENDPOINT = "https://s3.example.com"
        mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
        mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
        mock_settings.STORAGE_S3_BUCKET = "test-bucket"
        mock_settings.MAX_LLM_IMAGE_SIZE = 1024

        yield SceneProcessingService(mock_s3_client, "test-bucket")


@pytest.fixture
def sample_aoi_wkt():
    """Sample AOI geometry in WKT format."""
    return "POLYGON((10.0 50.0, 10.1 50.0, 10.1 50.1, 10.0 50.1, 10.0 50.0))"


@pytest.fixture
def sample_monitoring_aoi_id():
    """Sample monitoring AOI UUID."""
    return uuid.uuid4()


@pytest.fixture
def sample_image_id():
    """Sample image UUID."""
    return uuid.uuid4()


@pytest.fixture
def sample_monitoring():
    """Create a mock monitoring for testing."""
    monitoring = MagicMock()
    monitoring.max_cloud_cover = None
    return monitoring


def test_s3_client_initialization(monkeypatch):
    """Test S3 client initialization."""
    with patch("skyglass_backend.services.scene_processing.settings") as mock_settings:
        mock_settings.STORAGE_S3_ENDPOINT = "https://s3.example.com"
        mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
        mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
        mock_settings.STORAGE_S3_BUCKET = "test-bucket"

        service = SceneProcessingService()

        with patch("boto3.client") as mock_boto3_client:
            mock_client = MagicMock()
            mock_boto3_client.return_value = mock_client

            # First access creates the client
            client1 = service.storage_s3_client

            # Verify boto3.client was called with correct parameters
            mock_boto3_client.assert_called_once_with(
                "s3",
                endpoint_url="https://s3.example.com",
                aws_access_key_id="test-key",
                aws_secret_access_key="test-secret",
            )

            # Verify the returned client is the mock instance
            assert client1 is mock_client

            # Second access should return cached client (no additional boto3.client call)
            client2 = service.storage_s3_client
            assert client2 is client1
            assert mock_boto3_client.call_count == 1


def test_s3_client_no_credentials():
    """Test S3 client raises error when credentials are missing."""
    with patch("skyglass_backend.services.scene_processing.settings") as mock_settings:
        mock_settings.STORAGE_S3_ACCESS_KEY = None
        mock_settings.STORAGE_S3_SECRET_KEY = None

        service = SceneProcessingService()

        with pytest.raises(
            S3StorageError, match="S3 credentials for storing assets not configured"
        ):
            _ = service.storage_s3_client


def test_buffer_geometry(scene_processing_service, sample_aoi_wkt):
    """Test geometry buffering."""
    geom = wkt.loads(sample_aoi_wkt)
    buffer_distance = 500
    buffered = scene_processing_service._buffer_geometry(geom, buffer_distance)

    # Verify type and basic properties
    assert isinstance(buffered, Polygon)
    assert buffered.is_valid
    assert buffered.area > 0

    # Verify buffered geometry is larger than original
    assert buffered.area > geom.area

    # Verify buffered geometry contains the original geometry
    assert buffered.contains(geom)

    # Verify the buffered bounds extend beyond original bounds in all directions
    assert buffered.bounds[0] < geom.bounds[0]  # minx
    assert buffered.bounds[1] < geom.bounds[1]  # miny
    assert buffered.bounds[2] > geom.bounds[2]  # maxx
    assert buffered.bounds[3] > geom.bounds[3]  # maxy


def test_buffer_geometry_with_custom_distance(scene_processing_service, sample_aoi_wkt):
    """Test geometry buffering with different buffer distances."""
    geom = wkt.loads(sample_aoi_wkt)

    # Test with smaller buffer
    buffer_100 = scene_processing_service._buffer_geometry(geom, 100)
    buffer_500 = scene_processing_service._buffer_geometry(geom, 500)
    buffer_1000 = scene_processing_service._buffer_geometry(geom, 1000)

    # Verify larger buffers create larger geometries
    assert buffer_100.area < buffer_500.area < buffer_1000.area

    # Verify all contain the original geometry
    assert buffer_100.contains(geom)
    assert buffer_500.contains(geom)
    assert buffer_1000.contains(geom)

    # Verify nested containment
    assert buffer_1000.contains(buffer_500)
    assert buffer_500.contains(buffer_100)


def test_generate_s3_path(scene_processing_service, sample_image_id):
    """Test S3 path generation."""
    path = scene_processing_service._generate_s3_path(sample_image_id)

    # Verify exact path format
    assert path == f"scenes/{sample_image_id}.tif"


def test_sign_planetary_computer_url():
    """Test Planetary Computer URL signing."""
    with patch(
        "skyglass_backend.services.scene_processing.planetary_computer.sign"
    ) as mock_sign:
        mock_sign.return_value = "https://signed-url.example.com"

        url = SceneProcessingService.sign_planetary_computer_url(
            "https://example.com/image.tif"
        )

        assert url == "https://signed-url.example.com"
        mock_sign.assert_called_once_with("https://example.com/image.tif")


@patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
@patch("skyglass_backend.services.scene_processing.rasterio.open")
def test_process_scene_success(
    mock_rasterio_open,
    mock_sign,
    scene_processing_service,
    mock_s3_client,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_image_id,
    sample_monitoring,
):
    """Test successful scene processing."""
    # Create a mock scene
    geom = wkt.loads(sample_aoi_wkt)
    scene = Scene(
        id=sample_image_id,
        image_id=sample_image_id,
        monitoring_aoi_id=sample_monitoring_aoi_id,
        url="https://example.com/image.tif",
        geometry=from_shape(geom, srid=4326),
    )

    # Mock the relationships
    scene.monitoring_aoi = MagicMock()
    scene.monitoring_aoi.geometry_shape = geom
    scene.image = MagicMock()
    scene.image.url = "https://example.com/image.tif"
    scene.image.scl_url = None

    # Calculate expected buffered geometry
    buffered_geom = buffer_geom_in_meters(geom, CRS_WGS_84, SCENE_BUFFER_METERS)
    expected_bbox = box(*buffered_geom.bounds)

    mock_sign.return_value = "https://signed.example.com/image.tif"

    mock_src = MagicMock()
    mock_src.meta = {
        "driver": "GTiff",
        "dtype": "uint8",
        "nodata": None,
        "width": 100,
        "height": 100,
        "count": 3,
        "crs": "EPSG:4326",
        "transform": rasterio.Affine(1, 0, 0, 0, -1, 0),
    }
    mock_src.profile = mock_src.meta.copy()
    mock_src.crs = "EPSG:4326"
    mock_src.transform = rasterio.Affine(1, 0, 0, 0, -1, 0)
    # Create mock raster data with 3 bands (RGB) and 50x50 pixels
    mock_raster_data = np.zeros((3, 50, 50), dtype=np.uint8)
    mock_src.read.return_value = mock_raster_data
    mock_src.window_transform.return_value = rasterio.Affine(1, 0, 0, 0, -1, 0)
    mock_src.__enter__.return_value = mock_src
    mock_rasterio_open.return_value = mock_src

    with patch(
        "skyglass_backend.services.scene_processing.rasterio.windows.from_bounds"
    ) as mock_from_bounds:
        mock_window = MagicMock()
        mock_window.height = 50
        mock_window.width = 50
        mock_from_bounds.return_value = mock_window

        with patch(
            "skyglass_backend.services.scene_processing.MemoryFile"
        ) as mock_memfile_class:
            mock_memfile_instance = MagicMock()
            mock_memfile_instance.read.return_value = b"test-data"
            mock_memfile_instance.seek.return_value = None
            mock_memfile_class.return_value.__enter__.return_value = (
                mock_memfile_instance
            )

            mock_dataset = MagicMock()
            mock_memfile_instance.open.return_value.__enter__.return_value = (
                mock_dataset
            )

            # Mock _resize_png to return the buffer as-is
            with patch.object(
                scene_processing_service, "_resize_png", side_effect=lambda buf, _: buf
            ):
                scene_processing_service.process_scene(
                    session=MagicMock(), monitoring=sample_monitoring, scene=scene
                )

            # Verify URL signing was called correctly
            mock_sign.assert_called_once_with("https://example.com/image.tif")

            # Verify rasterio.open was called with signed URL
            mock_rasterio_open.assert_called_once_with(
                "https://signed.example.com/image.tif"
            )

            # Verify window bounds were calculated from buffered bbox
            mock_from_bounds.assert_called_once_with(
                *expected_bbox.bounds, transform=mock_src.transform
            )

            # Verify S3 upload with exact parameters
            mock_s3_client.put_object.assert_called_once_with(
                Bucket="test-bucket",
                Key=f"scenes/{sample_image_id}.png",
                Body=b"test-data",
                ContentType="image/png",
            )

            # Verify scene was updated
            assert scene.url == f"s3://test-bucket/scenes/{sample_image_id}.png"
            assert scene.cloud_cover is None
            assert scene.geometry is not None
            assert scene.processed == True


@patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
@patch("skyglass_backend.services.scene_processing.rasterio.open")
def test_process_scene_rasterio_error(
    mock_rasterio_open,
    mock_sign,
    scene_processing_service,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_image_id,
    sample_monitoring,
):
    """Test scene processing with rasterio error."""
    # Create a mock scene
    geom = wkt.loads(sample_aoi_wkt)
    scene = Scene(
        id=sample_image_id,
        image_id=sample_image_id,
        monitoring_aoi_id=sample_monitoring_aoi_id,
        url="https://example.com/image.tif",
        geometry=from_shape(geom, srid=4326),
    )

    # Mock the relationships
    scene.monitoring_aoi = MagicMock()
    scene.monitoring_aoi.geometry_shape = geom
    scene.image = MagicMock()
    scene.image.url = "https://example.com/image.tif"
    scene.image.scl_url = None

    mock_sign.return_value = "https://signed.example.com/image.tif"
    mock_rasterio_open.side_effect = Exception("Failed to open COG")

    with pytest.raises(SceneProcessingError, match="Failed to process scene"):
        scene_processing_service.process_scene(
            session=MagicMock(), monitoring=sample_monitoring, scene=scene
        )


def test_upload_to_s3_error(scene_processing_service, mock_s3_client):
    """Test S3 upload error handling."""
    mock_s3_client.put_object.side_effect = ClientError(
        {"Error": {"Code": "NoSuchBucket", "Message": "Bucket not found"}},
        "put_object",
    )

    with patch(
        "skyglass_backend.services.scene_processing.MemoryFile"
    ) as mock_memfile_class:
        mock_memfile = MagicMock()
        mock_memfile.read.return_value = b"test-data"
        mock_memfile.seek.return_value = None
        mock_memfile_class.return_value = mock_memfile

        with pytest.raises(S3StorageError, match="Failed to upload scene to S3"):
            scene_processing_service._upload_to_s3(mock_memfile, "test-path.tif")

        # Verify memfile.seek(0) was called before attempting upload
        mock_memfile.seek.assert_called_with(0)

        # Verify put_object was called with correct parameters
        mock_s3_client.put_object.assert_called_with(
            Bucket="test-bucket",
            Key="test-path.tif",
            Body=b"test-data",
            ContentType="image/tiff",
        )


def test_resize_png_no_resize_needed(scene_processing_service):
    """Test that PNG is not resized when it's already below max size."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (512, 512, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    png_buffer = BytesIO()
    img.save(png_buffer, format="PNG")
    png_buffer.seek(0)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_png(png_buffer, max_size)

    # Verify no resizing occurred (should return same buffer)
    assert resized_buffer is png_buffer
    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (512, 512)


def test_resize_png_resize_height(scene_processing_service):
    """Test that PNG is resized when height exceeds max size."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (2048, 1024, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    png_buffer = BytesIO()
    img.save(png_buffer, format="PNG")
    png_buffer.seek(0)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_png(png_buffer, max_size)

    # Verify resize occurred
    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (512, 1024)  # width scaled proportionally


def test_resize_png_resize_width(scene_processing_service):
    """Test that PNG is resized when width exceeds max size."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (1024, 2048, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    png_buffer = BytesIO()
    img.save(png_buffer, format="PNG")
    png_buffer.seek(0)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_png(png_buffer, max_size)

    # Verify resize occurred
    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (1024, 512)  # height scaled proportionally


def test_resize_png_maintains_aspect_ratio(scene_processing_service):
    """Test that PNG resizing maintains aspect ratio."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (2048, 2048, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    png_buffer = BytesIO()
    img.save(png_buffer, format="PNG")
    png_buffer.seek(0)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_png(png_buffer, max_size)

    # Verify aspect ratio maintained (square image stays square)
    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (1024, 1024)


class TestCloudCoverageFiltering:
    """Tests for cloud coverage filtering feature."""

    @patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
    @patch("skyglass_backend.services.scene_processing.rasterio.open")
    def test_scene_skipped_when_cloud_cover_exceeds_threshold(
        self,
        mock_rasterio_open,
        mock_sign,
        scene_processing_service,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_image_id,
    ):
        """Test that scene is marked as skipped when cloud cover exceeds max_cloud_cover."""
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_image_id,
            image_id=sample_image_id,
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        scene.image = MagicMock()
        scene.image.url = "https://example.com/image.tif"
        scene.image.scl_url = "https://example.com/scl.tif"

        monitoring = MagicMock()
        monitoring.max_cloud_cover = 20.0  # 20% threshold

        mock_sign.return_value = "https://signed.example.com/scl.tif"

        # Mock SCL rasterio read to return high cloud cover
        mock_src = MagicMock()
        mock_src.crs = "EPSG:32632"
        mock_src.transform = rasterio.Affine(10, 0, 600000, 0, -10, 5600000)
        # Create SCL data with 50% cloud pixels (class 9 = CLOUD_HIGH_PROBA)
        scl_data = np.zeros((1, 100, 100), dtype=np.uint8)
        scl_data[0, :50, :] = 9  # 50% cloud
        scl_data[0, 50:, :] = 4  # 50% vegetation (valid data)
        mock_src.read.return_value = scl_data
        mock_src.__enter__.return_value = mock_src
        mock_rasterio_open.return_value = mock_src

        with patch(
            "skyglass_backend.services.scene_processing.rasterio.windows.from_bounds"
        ) as mock_from_bounds:
            mock_window = MagicMock()
            mock_window.height = 100
            mock_window.width = 100
            mock_from_bounds.return_value = mock_window

            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

            # Verify scene is skipped
            assert scene.skipped == True
            assert scene.processed == False
            assert scene.cloud_cover == 50.0  # 50% cloud cover

            # Verify session.flush was called (early return)
            mock_session.flush.assert_called_once()

            # Verify rasterio.open was only called once (for SCL, not for TCI)
            assert mock_rasterio_open.call_count == 1

    @patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
    @patch("skyglass_backend.services.scene_processing.rasterio.open")
    def test_scene_not_skipped_when_cloud_cover_below_threshold(
        self,
        mock_rasterio_open,
        mock_sign,
        scene_processing_service,
        mock_s3_client,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_image_id,
    ):
        """Test that scene is processed normally when cloud cover is below threshold."""
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_image_id,
            image_id=sample_image_id,
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        scene.image = MagicMock()
        scene.image.url = "https://example.com/image.tif"
        scene.image.scl_url = "https://example.com/scl.tif"

        monitoring = MagicMock()
        monitoring.max_cloud_cover = 20.0  # 20% threshold

        mock_sign.return_value = "https://signed.example.com/image.tif"

        # Create SCL data with 10% cloud cover
        scl_data = np.zeros((1, 100, 100), dtype=np.uint8)
        scl_data[0, :10, :] = 9  # 10% cloud
        scl_data[0, 10:, :] = 4  # 90% vegetation

        # Create mock RGB data
        rgb_data = np.zeros((3, 50, 50), dtype=np.uint8)

        mock_scl_src = MagicMock()
        mock_scl_src.crs = "EPSG:32632"
        mock_scl_src.transform = rasterio.Affine(10, 0, 600000, 0, -10, 5600000)
        mock_scl_src.read.return_value = scl_data
        mock_scl_src.__enter__.return_value = mock_scl_src

        mock_rgb_src = MagicMock()
        mock_rgb_src.crs = "EPSG:32632"
        mock_rgb_src.transform = rasterio.Affine(10, 0, 600000, 0, -10, 5600000)
        mock_rgb_src.profile = {"crs": "EPSG:32632"}
        mock_rgb_src.read.return_value = rgb_data
        mock_rgb_src.window_transform.return_value = rasterio.Affine(
            10, 0, 600000, 0, -10, 5600000
        )
        mock_rgb_src.__enter__.return_value = mock_rgb_src

        # First call is for SCL, second for RGB
        mock_rasterio_open.side_effect = [mock_scl_src, mock_rgb_src]

        with patch(
            "skyglass_backend.services.scene_processing.rasterio.windows.from_bounds"
        ) as mock_from_bounds:
            mock_window = MagicMock()
            mock_window.height = 100
            mock_window.width = 100
            mock_from_bounds.return_value = mock_window

            with patch(
                "skyglass_backend.services.scene_processing.MemoryFile"
            ) as mock_memfile_class:
                mock_memfile_instance = MagicMock()
                mock_memfile_instance.read.return_value = b"test-data"
                mock_memfile_class.return_value.__enter__.return_value = (
                    mock_memfile_instance
                )
                mock_dataset = MagicMock()
                mock_memfile_instance.open.return_value.__enter__.return_value = (
                    mock_dataset
                )

                with patch.object(
                    scene_processing_service,
                    "_resize_png",
                    side_effect=lambda buf, _: buf,
                ):
                    mock_session = MagicMock()
                    scene_processing_service.process_scene(
                        session=mock_session, monitoring=monitoring, scene=scene
                    )

                    # Verify scene is not skipped
                    assert scene.skipped == False
                    assert scene.processed == True
                    assert scene.cloud_cover is not None
                    assert scene.cloud_cover < 20.0

                    # Verify rasterio.open was called twice (SCL + RGB)
                    assert mock_rasterio_open.call_count == 2

    @patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
    @patch("skyglass_backend.services.scene_processing.rasterio.open")
    def test_scene_not_skipped_when_max_cloud_cover_not_set(
        self,
        mock_rasterio_open,
        mock_sign,
        scene_processing_service,
        mock_s3_client,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_image_id,
    ):
        """Test that scene is processed when max_cloud_cover is None (no filtering)."""
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_image_id,
            image_id=sample_image_id,
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        scene.image = MagicMock()
        scene.image.url = "https://example.com/image.tif"
        scene.image.scl_url = "https://example.com/scl.tif"

        monitoring = MagicMock()
        monitoring.max_cloud_cover = None  # No cloud cover threshold

        mock_sign.return_value = "https://signed.example.com/image.tif"

        # Create SCL data with high (80%) cloud cover
        scl_data = np.zeros((1, 100, 100), dtype=np.uint8)
        scl_data[0, :80, :] = 9  # 80% cloud
        scl_data[0, 80:, :] = 4  # 20% vegetation

        rgb_data = np.zeros((3, 50, 50), dtype=np.uint8)

        mock_scl_src = MagicMock()
        mock_scl_src.crs = "EPSG:32632"
        mock_scl_src.transform = rasterio.Affine(10, 0, 600000, 0, -10, 5600000)
        mock_scl_src.read.return_value = scl_data
        mock_scl_src.__enter__.return_value = mock_scl_src

        mock_rgb_src = MagicMock()
        mock_rgb_src.crs = "EPSG:32632"
        mock_rgb_src.transform = rasterio.Affine(10, 0, 600000, 0, -10, 5600000)
        mock_rgb_src.profile = {"crs": "EPSG:32632"}
        mock_rgb_src.read.return_value = rgb_data
        mock_rgb_src.window_transform.return_value = rasterio.Affine(
            10, 0, 600000, 0, -10, 5600000
        )
        mock_rgb_src.__enter__.return_value = mock_rgb_src

        mock_rasterio_open.side_effect = [mock_scl_src, mock_rgb_src]

        with patch(
            "skyglass_backend.services.scene_processing.rasterio.windows.from_bounds"
        ) as mock_from_bounds:
            mock_window = MagicMock()
            mock_window.height = 100
            mock_window.width = 100
            mock_from_bounds.return_value = mock_window

            with patch(
                "skyglass_backend.services.scene_processing.MemoryFile"
            ) as mock_memfile_class:
                mock_memfile_instance = MagicMock()
                mock_memfile_instance.read.return_value = b"test-data"
                mock_memfile_class.return_value.__enter__.return_value = (
                    mock_memfile_instance
                )
                mock_dataset = MagicMock()
                mock_memfile_instance.open.return_value.__enter__.return_value = (
                    mock_dataset
                )

                with patch.object(
                    scene_processing_service,
                    "_resize_png",
                    side_effect=lambda buf, _: buf,
                ):
                    mock_session = MagicMock()
                    scene_processing_service.process_scene(
                        session=mock_session, monitoring=monitoring, scene=scene
                    )

                    # Verify scene is NOT skipped even with high cloud cover
                    assert scene.skipped == False
                    assert scene.processed == True
                    assert scene.cloud_cover == 80.0

    @patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
    @patch("skyglass_backend.services.scene_processing.rasterio.open")
    def test_scene_not_skipped_when_cloud_cover_unavailable(
        self,
        mock_rasterio_open,
        mock_sign,
        scene_processing_service,
        mock_s3_client,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_image_id,
    ):
        """Test that scene is processed when cloud cover cannot be determined (no SCL)."""
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_image_id,
            image_id=sample_image_id,
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        scene.image = MagicMock()
        scene.image.url = "https://example.com/image.tif"
        scene.image.scl_url = None  # No SCL URL available

        monitoring = MagicMock()
        monitoring.max_cloud_cover = 20.0  # Threshold set but can't be checked

        mock_sign.return_value = "https://signed.example.com/image.tif"

        rgb_data = np.zeros((3, 50, 50), dtype=np.uint8)

        mock_rgb_src = MagicMock()
        mock_rgb_src.crs = "EPSG:32632"
        mock_rgb_src.transform = rasterio.Affine(10, 0, 600000, 0, -10, 5600000)
        mock_rgb_src.profile = {"crs": "EPSG:32632"}
        mock_rgb_src.read.return_value = rgb_data
        mock_rgb_src.window_transform.return_value = rasterio.Affine(
            10, 0, 600000, 0, -10, 5600000
        )
        mock_rgb_src.__enter__.return_value = mock_rgb_src

        mock_rasterio_open.return_value = mock_rgb_src

        with patch(
            "skyglass_backend.services.scene_processing.rasterio.windows.from_bounds"
        ) as mock_from_bounds:
            mock_window = MagicMock()
            mock_window.height = 50
            mock_window.width = 50
            mock_from_bounds.return_value = mock_window

            with patch(
                "skyglass_backend.services.scene_processing.MemoryFile"
            ) as mock_memfile_class:
                mock_memfile_instance = MagicMock()
                mock_memfile_instance.read.return_value = b"test-data"
                mock_memfile_class.return_value.__enter__.return_value = (
                    mock_memfile_instance
                )
                mock_dataset = MagicMock()
                mock_memfile_instance.open.return_value.__enter__.return_value = (
                    mock_dataset
                )

                with patch.object(
                    scene_processing_service,
                    "_resize_png",
                    side_effect=lambda buf, _: buf,
                ):
                    mock_session = MagicMock()
                    scene_processing_service.process_scene(
                        session=mock_session, monitoring=monitoring, scene=scene
                    )

                    # Verify scene is NOT skipped when cloud cover is None
                    assert scene.skipped == False
                    assert scene.processed == True
                    assert scene.cloud_cover is None

    @patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
    @patch("skyglass_backend.services.scene_processing.rasterio.open")
    def test_scene_skipped_at_exact_threshold(
        self,
        mock_rasterio_open,
        mock_sign,
        scene_processing_service,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_image_id,
    ):
        """Test edge case where cloud cover equals exactly the threshold."""
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_image_id,
            image_id=sample_image_id,
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        scene.image = MagicMock()
        scene.image.url = "https://example.com/image.tif"
        scene.image.scl_url = "https://example.com/scl.tif"

        monitoring = MagicMock()
        monitoring.max_cloud_cover = 50.0  # Exactly 50% threshold

        mock_sign.return_value = "https://signed.example.com/scl.tif"

        # Mock to return exactly 50% cloud cover
        with (
            patch.object(
                scene_processing_service,
                "_get_scene_cloud_data_cover",
                return_value=(50.0, 95.0),
            ),
            patch.object(
                scene_processing_service, "_fetch_raster"
            ) as mock_fetch_raster,
        ):
            mock_fetch_raster.return_value = (
                np.zeros((3, 50, 50), dtype=np.uint8),
                {"crs": "EPSG:32632"},
            )

            with (
                patch.object(
                    scene_processing_service,
                    "_raster_to_png_with_aoi",
                    return_value=BytesIO(b"test"),
                ),
                patch.object(
                    scene_processing_service,
                    "_upload_to_s3",
                    return_value="s3://bucket/path.png",
                ),
            ):
                mock_session = MagicMock()
                scene_processing_service.process_scene(
                    session=mock_session, monitoring=monitoring, scene=scene
                )

                # At exact threshold, scene should NOT be skipped (only > threshold)
                assert scene.skipped == False
                assert scene.processed == True

    @patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
    @patch("skyglass_backend.services.scene_processing.rasterio.open")
    def test_scene_skipped_just_above_threshold(
        self,
        mock_rasterio_open,
        mock_sign,
        scene_processing_service,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_image_id,
    ):
        """Test that scene just above threshold is skipped."""
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_image_id,
            image_id=sample_image_id,
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        scene.image = MagicMock()
        scene.image.url = "https://example.com/image.tif"
        scene.image.scl_url = "https://example.com/scl.tif"

        monitoring = MagicMock()
        monitoring.max_cloud_cover = 50.0

        # Mock to return just above threshold
        with patch.object(
            scene_processing_service,
            "_get_scene_cloud_data_cover",
            return_value=(50.01, 95.0),
        ):
            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

            # Just above threshold should be skipped
            assert scene.skipped == True
            assert scene.processed == False
            mock_session.flush.assert_called_once()
