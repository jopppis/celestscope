"""Tests for scene download service."""

import uuid
from io import BytesIO
from unittest.mock import MagicMock, Mock, patch

import pytest
import rasterio
from botocore.exceptions import ClientError
from rasterio.io import MemoryFile
from shapely.geometry import Polygon

from skyglass_backend.services.scene_download import (
    S3StorageError,
    SceneDownloadError,
    SceneDownloadService,
)


@pytest.fixture
def mock_s3_client():
    """Create a mock S3 client."""
    client = MagicMock()
    client.put_object.return_value = {"ETag": "test-etag"}
    client.generate_presigned_url.return_value = "https://signed-url.example.com"
    return client


@pytest.fixture
def scene_download_service(mock_s3_client):
    """Create a SceneDownloadService instance with mocked S3."""
    service = SceneDownloadService(
        s3_endpoint_url="https://s3.example.com",
        s3_access_key_id="test-key",
        s3_secret_access_key="test-secret",
        s3_bucket_name="test-bucket",
        s3_region="us-east-1",
    )
    service._s3_client = mock_s3_client
    return service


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
    service = SceneDownloadService(
        s3_endpoint_url="https://s3.example.com",
        s3_access_key_id="test-key",
        s3_secret_access_key="test-secret",
        s3_bucket_name="test-bucket",
    )

    with patch("boto3.client") as mock_boto3_client:
        mock_boto3_client.return_value = MagicMock()
        _ = service.s3_client

        mock_boto3_client.assert_called_once_with(
            "s3",
            endpoint_url="https://s3.example.com",
            aws_access_key_id="test-key",
            aws_secret_access_key="test-secret",
            region_name="eu-central",
        )


def test_s3_client_no_credentials():
    """Test S3 client raises error when credentials are missing."""
    service = SceneDownloadService(
        s3_endpoint_url="https://s3.example.com",
        s3_access_key_id=None,
        s3_secret_access_key=None,
    )

    with pytest.raises(S3StorageError, match="S3 credentials not configured"):
        _ = service.s3_client


def test_buffer_geometry(scene_download_service, sample_aoi_wkt):
    """Test geometry buffering."""
    buffered = scene_download_service._buffer_geometry(sample_aoi_wkt, 500)

    assert isinstance(buffered, Polygon)
    assert buffered.area > 0


def test_generate_s3_path(
    scene_download_service, sample_monitoring_aoi_id, sample_image_id
):
    """Test S3 path generation."""
    path = scene_download_service._generate_s3_path(
        sample_monitoring_aoi_id, sample_image_id
    )

    assert path == f"scenes/{sample_monitoring_aoi_id}/{sample_image_id}.tif"


def test_generate_signed_url(scene_download_service, mock_s3_client):
    """Test signed URL generation."""
    s3_path = "scenes/test-aoi/test-image.tif"
    url = scene_download_service.generate_signed_url(s3_path, expiration=7200)

    assert url == "https://signed-url.example.com"
    mock_s3_client.generate_presigned_url.assert_called_once_with(
        "get_object",
        Params={"Bucket": "test-bucket", "Key": s3_path},
        ExpiresIn=7200,
    )


def test_generate_signed_url_with_s3_prefix(scene_download_service, mock_s3_client):
    """Test signed URL generation with s3:// prefix."""
    s3_url = "s3://test-bucket/scenes/test-aoi/test-image.tif"
    url = scene_download_service.generate_signed_url(s3_url)

    assert url == "https://signed-url.example.com"
    mock_s3_client.generate_presigned_url.assert_called_once()


def test_generate_signed_url_error(scene_download_service, mock_s3_client):
    """Test signed URL generation error handling."""
    mock_s3_client.generate_presigned_url.side_effect = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "Access denied"}},
        "generate_presigned_url",
    )

    with pytest.raises(S3StorageError, match="Failed to generate signed URL"):
        scene_download_service.generate_signed_url("scenes/test.tif")


@patch("skyglass_backend.services.scene_download.rasterio.open")
def test_download_scene_success(
    mock_rasterio_open,
    scene_download_service,
    mock_s3_client,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_image_id,
):
    """Test successful scene download."""
    mock_src = MagicMock()
    mock_src.meta = {
        "driver": "GTiff",
        "dtype": "uint16",
        "nodata": None,
        "width": 100,
        "height": 100,
        "count": 3,
        "crs": "EPSG:4326",
        "transform": rasterio.Affine(1, 0, 0, 0, -1, 0),
    }
    mock_src.__enter__.return_value = mock_src
    mock_rasterio_open.return_value = mock_src

    with patch("skyglass_backend.services.scene_download.mask") as mock_mask:
        import numpy as np
        mock_mask.return_value = (
            np.zeros((3, 50, 50), dtype=np.uint16),
            rasterio.Affine(1, 0, 0, 0, -1, 0),
        )

        with patch("skyglass_backend.services.scene_download.MemoryFile") as mock_memfile_class:
            mock_memfile_instance = MagicMock()
            mock_memfile_instance.read.return_value = b"test-data"
            mock_memfile_instance.seek.return_value = None
            mock_memfile_class.return_value.__enter__.return_value = mock_memfile_instance

            mock_dataset = MagicMock()
            mock_memfile_instance.open.return_value.__enter__.return_value = mock_dataset

            s3_url, geometry_wkt, cloud_cover = scene_download_service.download_scene(
                image_url="https://example.com/image.tif",
                aoi_geometry_wkt=sample_aoi_wkt,
                monitoring_aoi_id=sample_monitoring_aoi_id,
                image_id=sample_image_id,
            )

            assert s3_url.startswith("s3://test-bucket/scenes/")
            assert geometry_wkt is not None
            assert cloud_cover is None

            mock_s3_client.put_object.assert_called_once()


@patch("skyglass_backend.services.scene_download.rasterio.open")
def test_download_scene_rasterio_error(
    mock_rasterio_open,
    scene_download_service,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_image_id,
):
    """Test scene download with rasterio error."""
    mock_rasterio_open.side_effect = Exception("Failed to open COG")

    with pytest.raises(SceneDownloadError, match="Failed to download scene"):
        scene_download_service.download_scene(
            image_url="https://example.com/image.tif",
            aoi_geometry_wkt=sample_aoi_wkt,
            monitoring_aoi_id=sample_monitoring_aoi_id,
            image_id=sample_image_id,
        )


def test_upload_to_s3_error(scene_download_service, mock_s3_client):
    """Test S3 upload error handling."""
    mock_s3_client.put_object.side_effect = ClientError(
        {"Error": {"Code": "NoSuchBucket", "Message": "Bucket not found"}},
        "put_object",
    )

    with patch("skyglass_backend.services.scene_download.MemoryFile") as mock_memfile_class:
        mock_memfile = MagicMock()
        mock_memfile.read.return_value = b"test-data"
        mock_memfile.seek.return_value = None
        mock_memfile_class.return_value = mock_memfile

        with pytest.raises(S3StorageError, match="Failed to upload scene to S3"):
            scene_download_service._upload_to_s3(mock_memfile, "test-path.tif")
