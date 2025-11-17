"""Tests for scene processing service."""

import uuid
from unittest.mock import MagicMock, patch

import pytest
import rasterio
from botocore.exceptions import ClientError
from geoalchemy2.shape import from_shape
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
def scene_processing_service(mock_s3_client):
    """Create a SceneProcessingService instance with mocked S3."""
    with patch("skyglass_backend.services.scene_processing.settings") as mock_settings:
        mock_settings.STORAGE_S3_ENDPOINT = "https://s3.example.com"
        mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
        mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
        mock_settings.STORAGE_S3_BUCKET = "test-bucket"

        service = SceneProcessingService()
        service._storage_s3_client = mock_s3_client
        yield service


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


def test_s3_client_initialization():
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

    # Calculate expected buffered geometry
    buffered_geom = buffer_geom_in_meters(geom, CRS_WGS_84, SCENE_BUFFER_METERS)
    expected_bbox = box(*buffered_geom.bounds)

    mock_sign.return_value = "https://signed.example.com/image.tif"

    mock_src = MagicMock()
    mock_src.meta = {
        "driver": "GTiff",
        "dtype": "uint16",
        "nodata": None,
        "width": 100,
        "height": 100,
        "count": 1,
        "crs": "EPSG:4326",
        "transform": rasterio.Affine(1, 0, 0, 0, -1, 0),
    }
    mock_src.profile = mock_src.meta.copy()
    mock_src.crs = "EPSG:4326"
    mock_src.transform = rasterio.Affine(1, 0, 0, 0, -1, 0)
    mock_src.read.return_value = MagicMock()
    mock_src.window_transform.return_value = rasterio.Affine(1, 0, 0, 0, -1, 0)
    mock_src.__enter__.return_value = mock_src
    mock_rasterio_open.return_value = mock_src

    # Mock db session
    mock_db_session = MagicMock()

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

            scene_processing_service.process_scene(
                db_session=mock_db_session,
                scene=scene,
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
                Key=f"scenes/{sample_image_id}.tif",
                Body=b"test-data",
                ContentType="image/tiff",
            )

            # Verify memfile was seeked to beginning before upload
            mock_memfile_instance.seek.assert_called_once_with(0)

            # Verify scene was updated
            assert scene.url == f"s3://test-bucket/scenes/{sample_image_id}.tif"
            assert scene.cloud_cover is None
            assert scene.geometry is not None
            assert scene.processed is True

            # Verify DB operations
            mock_db_session.add.assert_called_once_with(scene)
            mock_db_session.commit.assert_called_once()
            mock_db_session.refresh.assert_called_once_with(scene)


@patch("skyglass_backend.services.scene_processing.planetary_computer.sign")
@patch("skyglass_backend.services.scene_processing.rasterio.open")
def test_process_scene_rasterio_error(
    mock_rasterio_open,
    mock_sign,
    scene_processing_service,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_image_id,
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

    # Mock db session
    mock_db_session = MagicMock()

    mock_sign.return_value = "https://signed.example.com/image.tif"
    mock_rasterio_open.side_effect = Exception("Failed to open COG")

    with pytest.raises(SceneProcessingError, match="Failed to process scene"):
        scene_processing_service.process_scene(db_session=mock_db_session, scene=scene)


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
