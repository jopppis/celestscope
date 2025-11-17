"""Integration tests for scene download service with real data."""

import uuid
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import rasterio
from geoalchemy2.shape import from_shape
from moto import mock_aws
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds
from shapely import wkt
from shapely.geometry import Polygon, box

from skyglass_backend.constants import CRS_WGS_84, SCENE_BUFFER_METERS
from skyglass_backend.models import Scene
from skyglass_backend.services.scene_download import (
    S3StorageError,
    SceneDownloadError,
    SceneDownloadService,
)
from skyglass_backend.utils.projections import buffer_geom_in_meters


@pytest.fixture
def test_cog_url(tmp_path: Path) -> str:
    """Create a test COG file and return its path."""
    # Create a small test GeoTIFF with realistic Sentinel-2 characteristics
    width, height = 100, 100

    # Create bounds around Helsinki (matching test geometry)
    minx, miny, maxx, maxy = 24.0, 60.0, 25.0, 61.0
    transform = from_bounds(minx, miny, maxx, maxy, width, height)

    # Create test data (uint16 like Sentinel-2)
    rng = np.random.default_rng()
    data = rng.integers(0, 10000, (height, width), dtype=np.uint16)

    # Write to a temporary GeoTIFF file
    cog_path = tmp_path / "test_scene.tif"
    with rasterio.open(
        cog_path,
        "w",
        driver="GTiff",
        height=height,
        width=width,
        count=1,
        dtype=np.uint16,
        crs=CRS_WGS_84,
        transform=transform,
        compress="lzw",
    ) as dst:
        dst.write(data, 1)

    return f"file://{cog_path}"


@pytest.fixture
def test_geometry_wkt() -> str:
    """Test geometry (small polygon within the COG bounds)."""
    return "POLYGON((24.4 60.4, 24.6 60.4, 24.6 60.6, 24.4 60.6, 24.4 60.4))"


@pytest.fixture
def test_scene(test_cog_url: str, test_geometry_wkt: str) -> Scene:
    """Create a test scene with realistic data."""
    geom = wkt.loads(test_geometry_wkt)
    monitoring_aoi_id = uuid.uuid4()
    image_id = uuid.uuid4()

    return Scene(
        id=image_id,
        image_id=image_id,
        monitoring_aoi_id=monitoring_aoi_id,
        url=test_cog_url,
        geometry=from_shape(geom, srid=4326),
    )


@pytest.fixture
def scene_download_service_with_mocked_s3():
    """Create service with mocked S3."""
    with mock_aws():
        import boto3

        # Create mock S3 bucket
        s3_client = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="test-key",
            aws_secret_access_key="test-secret",
        )
        s3_client.create_bucket(Bucket="test-bucket")

        with patch("skyglass_backend.services.scene_download.settings") as mock_settings:
            mock_settings.STORAGE_S3_ENDPOINT = None
            mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
            mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
            mock_settings.STORAGE_S3_BUCKET = "test-bucket"

            service = SceneDownloadService()

            yield service, s3_client


def test_download_scene_full_workflow(
    scene_download_service_with_mocked_s3, test_scene: Scene, test_geometry_wkt: str
):
    """Test full scene download workflow with real rasterio operations."""
    service, s3_client = scene_download_service_with_mocked_s3

    # Mock planetary computer signing to return the file URL as-is
    with patch(
        "skyglass_backend.services.scene_download.planetary_computer.sign"
    ) as mock_sign:
        mock_sign.return_value = test_scene.url

        # Execute download
        s3_url, geometry, cloud_cover = service.download_scene(scene=test_scene)

        # Verify S3 URL format
        assert s3_url.startswith("s3://test-bucket/scenes/")
        assert s3_url.endswith(".tif")

        # Verify geometry is buffered
        original_geom = wkt.loads(test_geometry_wkt)
        buffered_expected = buffer_geom_in_meters(
            original_geom, CRS_WGS_84, SCENE_BUFFER_METERS
        )
        expected_bbox = box(*buffered_expected.bounds)

        assert geometry.equals(expected_bbox)
        assert geometry.area > original_geom.area

        # Verify cloud cover (currently None)
        assert cloud_cover is None

        # Verify file was uploaded to S3
        s3_key = f"scenes/{test_scene.id}.tif"
        response = s3_client.get_object(Bucket="test-bucket", Key=s3_key)

        # Verify the uploaded file is a valid GeoTIFF
        tiff_data = response["Body"].read()
        assert len(tiff_data) > 0

        # Verify the GeoTIFF can be opened and has expected properties
        with MemoryFile(tiff_data) as memfile, memfile.open() as dataset:
            assert dataset.count == 1
            assert dataset.driver == "GTiff"
            assert dataset.crs == CRS_WGS_84
            assert dataset.width > 0
            assert dataset.height > 0

            # Verify data was written
            data = dataset.read(1)
            assert data.size > 0
            assert data.dtype == np.uint16


def test_download_scene_geometry_buffering(
    scene_download_service_with_mocked_s3, test_scene: Scene, test_geometry_wkt: str
):
    """Test that geometry is correctly buffered in meters."""
    service, _ = scene_download_service_with_mocked_s3

    original_geom = wkt.loads(test_geometry_wkt)

    # Calculate expected buffered geometry
    expected_buffered = buffer_geom_in_meters(
        original_geom, CRS_WGS_84, SCENE_BUFFER_METERS
    )

    # Use internal buffering method
    actual_buffered = service._buffer_geometry(original_geom, SCENE_BUFFER_METERS)

    # Verify buffered geometry matches expected
    assert actual_buffered.equals(expected_buffered)
    assert isinstance(actual_buffered, Polygon)
    assert actual_buffered.is_valid

    # Verify buffer is approximately 500m in all directions
    # This is approximate because we're working in lat/lon
    assert actual_buffered.contains(original_geom)
    assert actual_buffered.area > original_geom.area


def test_download_scene_windowed_read(
    scene_download_service_with_mocked_s3, test_scene: Scene, test_geometry_wkt: str
):
    """Test that windowed read correctly extracts AOI from larger scene."""
    service, s3_client = scene_download_service_with_mocked_s3

    with patch(
        "skyglass_backend.services.scene_download.planetary_computer.sign"
    ) as mock_sign:
        mock_sign.return_value = test_scene.url

        # Download scene
        _s3_url, geometry, _ = service.download_scene(scene=test_scene)

        # Get the uploaded file
        s3_key = f"scenes/{test_scene.id}.tif"
        response = s3_client.get_object(Bucket="test-bucket", Key=s3_key)
        tiff_data = response["Body"].read()

        # Verify the downloaded scene covers the buffered geometry
        with MemoryFile(tiff_data) as memfile, memfile.open() as dataset:
            # Get dataset bounds
            dataset_bounds = dataset.bounds

            # Verify dataset bounds match the buffered bbox
            bbox_bounds = geometry.bounds

            # Allow for small floating point differences
            assert abs(dataset_bounds.left - bbox_bounds[0]) < 0.01
            assert abs(dataset_bounds.bottom - bbox_bounds[1]) < 0.01
            assert abs(dataset_bounds.right - bbox_bounds[2]) < 0.01
            assert abs(dataset_bounds.top - bbox_bounds[3]) < 0.01


def test_download_scene_with_invalid_url(scene_download_service_with_mocked_s3):
    """Test error handling with invalid COG URL."""
    service, _ = scene_download_service_with_mocked_s3

    invalid_scene = Scene(
        id=uuid.uuid4(),
        image_id=uuid.uuid4(),
        monitoring_aoi_id=uuid.uuid4(),
        url="https://invalid.example.com/nonexistent.tif",
        geometry=from_shape(
            wkt.loads(
                "POLYGON((24.4 60.4, 24.6 60.4, 24.6 60.6, 24.4 60.6, 24.4 60.4))"
            ),
            srid=4326,
        ),
    )

    with patch(
        "skyglass_backend.services.scene_download.planetary_computer.sign"
    ) as mock_sign:
        mock_sign.return_value = invalid_scene.url

        with pytest.raises(SceneDownloadError, match="Failed to download scene"):
            service.download_scene(scene=invalid_scene)


def test_download_scene_s3_bucket_not_found():
    """Test error handling when S3 bucket doesn't exist."""
    with mock_aws():
        with patch("skyglass_backend.services.scene_download.settings") as mock_settings:
            mock_settings.STORAGE_S3_ENDPOINT = None
            mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
            mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
            mock_settings.STORAGE_S3_BUCKET = "nonexistent-bucket"

            # Don't create the bucket - it should fail
            service = SceneDownloadService()

            # Create a simple test scene
            test_scene = Scene(
                id=uuid.uuid4(),
                image_id=uuid.uuid4(),
                monitoring_aoi_id=uuid.uuid4(),
                url="file:///tmp/test.tif",
                geometry=from_shape(
                    wkt.loads(
                        "POLYGON((24.4 60.4, 24.6 60.4, 24.6 60.6, 24.4 60.6, 24.4 60.4))"
                    ),
                    srid=4326,
                ),
            )

            # Create a minimal in-memory GeoTIFF for the test
            data = np.ones((10, 10), dtype=np.uint16)
            transform = from_bounds(24.0, 60.0, 25.0, 61.0, 10, 10)

            with MemoryFile() as memfile:
                with memfile.open(
                    driver="GTiff",
                    height=10,
                    width=10,
                    count=1,
                    dtype=np.uint16,
                    crs=CRS_WGS_84,
                    transform=transform,
                ) as dst:
                    dst.write(data, 1)

                # Mock rasterio.open to return our test data
                with (
                    patch(
                        "skyglass_backend.services.scene_download.rasterio.open"
                    ) as mock_open,
                    patch(
                        "skyglass_backend.services.scene_download.planetary_computer.sign"
                    ) as mock_sign,
                ):
                    mock_sign.return_value = test_scene.url

                    # Create mock source
                    mock_src = rasterio.open(BytesIO(memfile.read()))
                    mock_open.return_value.__enter__.return_value = mock_src

                    # This should fail because bucket doesn't exist
                    with pytest.raises(
                        S3StorageError, match="Failed to upload scene to S3"
                    ):
                        service.download_scene(scene=test_scene)


def test_download_scene_retry_on_failure(
    scene_download_service_with_mocked_s3, test_scene: Scene
):
    """Test that download retries on transient failures."""
    service, _ = scene_download_service_with_mocked_s3

    # Mock to fail twice, then succeed
    call_count = 0
    original_url = test_scene.url

    def side_effect_sign(url):
        nonlocal call_count
        call_count += 1
        if call_count <= 2:
            raise Exception("Transient network error")
        return original_url

    with patch(
        "skyglass_backend.services.scene_download.planetary_computer.sign"
    ) as mock_sign:
        mock_sign.side_effect = side_effect_sign

        # Should succeed after retries
        s3_url, _geometry, _cloud_cover = service.download_scene(scene=test_scene)

        # Verify it was called multiple times (original + 2 retries + success)
        assert call_count == 3
        assert s3_url.startswith("s3://test-bucket/scenes/")


def test_download_scene_data_integrity(
    scene_download_service_with_mocked_s3, test_cog_url: str, test_geometry_wkt: str
):
    """Test that downloaded data maintains integrity through the pipeline."""
    service, s3_client = scene_download_service_with_mocked_s3

    # Read original COG data for the AOI region
    original_geom = wkt.loads(test_geometry_wkt)
    buffered_geom = buffer_geom_in_meters(
        original_geom, CRS_WGS_84, SCENE_BUFFER_METERS
    )
    bbox = box(*buffered_geom.bounds)

    # Read data from original file
    cog_path = test_cog_url.replace("file://", "")
    with rasterio.open(cog_path) as src:
        window = rasterio.windows.from_bounds(*bbox.bounds, transform=src.transform)
        original_data = src.read(1, window=window, boundless=True)

    # Create test scene
    test_scene = Scene(
        id=uuid.uuid4(),
        image_id=uuid.uuid4(),
        monitoring_aoi_id=uuid.uuid4(),
        url=test_cog_url,
        geometry=from_shape(original_geom, srid=4326),
    )

    with patch(
        "skyglass_backend.services.scene_download.planetary_computer.sign"
    ) as mock_sign:
        mock_sign.return_value = test_cog_url

        # Download through service
        _s3_url, _, _ = service.download_scene(scene=test_scene)

        # Read back from S3
        s3_key = f"scenes/{test_scene.id}.tif"
        response = s3_client.get_object(Bucket="test-bucket", Key=s3_key)
        tiff_data = response["Body"].read()

        with MemoryFile(tiff_data) as memfile, memfile.open() as dataset:
            downloaded_data = dataset.read(1)

        # Verify data matches
        np.testing.assert_array_equal(original_data, downloaded_data)
