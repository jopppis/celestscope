"""Tests for scene processing service."""

import uuid
from collections.abc import Generator
from io import BytesIO
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from botocore.exceptions import ClientError
from geoalchemy2.shape import from_shape
from PIL import Image
from shapely import wkt
from shapely.geometry import Polygon

from celestscope_backend.models import Scene
from celestscope_backend.services import (
    S3StorageError,
    SceneProcessingError,
    SceneProcessingService,
)
from celestscope_backend.tests.fixtures import (
    MockSTACClient,
    create_mock_xarray_dataset,
    load_stac_item,
)


@pytest.fixture
def mock_s3_client():
    """Create a mock S3 client."""
    client = MagicMock()
    client.put_object.return_value = {"ETag": "test-etag"}
    return client


@pytest.fixture
def mock_stac_client():
    """Create a mock STAC client using fixtures."""
    return MockSTACClient([load_stac_item()])


@pytest.fixture
def scene_processing_service(
    mock_s3_client, mock_stac_client
) -> Generator[SceneProcessingService]:
    """Create a SceneProcessingService instance with mocked dependencies."""
    with patch(
        "celestscope_backend.services.scene_processing.settings"
    ) as mock_settings:
        mock_settings.STORAGE_S3_ENDPOINT = "https://s3.example.com"
        mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
        mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
        mock_settings.STORAGE_S3_BUCKET = "test-bucket"
        mock_settings.MAX_LLM_IMAGE_SIZE = 1024

        yield SceneProcessingService(mock_s3_client, "test-bucket", mock_stac_client)


@pytest.fixture
def sample_aoi_wkt():
    """Sample AOI geometry in WKT format (within the fixture's bbox)."""
    return "POLYGON((-51.5 18.5, -51.4 18.5, -51.4 18.6, -51.5 18.6, -51.5 18.5))"


@pytest.fixture
def sample_monitoring_aoi_id():
    """Sample monitoring AOI UUID."""
    return uuid.uuid4()


@pytest.fixture
def sample_scene_id():
    """Sample scene UUID."""
    return uuid.uuid4()


@pytest.fixture
def sample_monitoring():
    """Create a mock monitoring for testing."""
    monitoring = MagicMock()
    monitoring.max_cloud_cover = None
    monitoring.min_data_coverage = None
    return monitoring


def test_s3_client_initialization(monkeypatch):
    """Test S3 client initialization."""
    with patch(
        "celestscope_backend.services.scene_processing.settings"
    ) as mock_settings:
        mock_settings.STORAGE_S3_ENDPOINT = "https://s3.example.com"
        mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
        mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
        mock_settings.STORAGE_S3_BUCKET = "test-bucket"

        service = SceneProcessingService()

        with patch("boto3.client") as mock_boto3_client:
            mock_client = MagicMock()
            mock_boto3_client.return_value = mock_client

            client1 = service.storage_s3_client

            mock_boto3_client.assert_called_once_with(
                "s3",
                endpoint_url="https://s3.example.com",
                aws_access_key_id="test-key",
                aws_secret_access_key="test-secret",
            )

            assert client1 is mock_client

            client2 = service.storage_s3_client
            assert client2 is client1
            assert mock_boto3_client.call_count == 1


def test_s3_client_no_credentials():
    """Test S3 client raises error when credentials are missing."""
    with patch(
        "celestscope_backend.services.scene_processing.settings"
    ) as mock_settings:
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

    assert isinstance(buffered, Polygon)
    assert buffered.is_valid
    assert buffered.area > geom.area
    assert buffered.contains(geom)

    # Verify the buffered bounds extend beyond original bounds in all directions
    assert buffered.bounds[0] < geom.bounds[0]  # minx
    assert buffered.bounds[1] < geom.bounds[1]  # miny
    assert buffered.bounds[2] > geom.bounds[2]  # maxx
    assert buffered.bounds[3] > geom.bounds[3]  # maxy


def test_buffer_geometry_with_custom_distance(scene_processing_service, sample_aoi_wkt):
    """Test geometry buffering with different buffer distances."""
    geom = wkt.loads(sample_aoi_wkt)

    buffer_100 = scene_processing_service._buffer_geometry(geom, 100)
    buffer_500 = scene_processing_service._buffer_geometry(geom, 500)
    buffer_1000 = scene_processing_service._buffer_geometry(geom, 1000)

    assert buffer_100.area < buffer_500.area < buffer_1000.area
    assert buffer_1000.contains(buffer_500)
    assert buffer_500.contains(buffer_100)
    assert buffer_100.contains(geom)


def test_generate_s3_path(scene_processing_service, sample_scene_id):
    """Test S3 path generation."""
    path = scene_processing_service._generate_s3_path(sample_scene_id)
    assert path == f"scenes/{sample_scene_id}.tif"


def test_process_scene_success(
    scene_processing_service,
    mock_s3_client,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_scene_id,
    sample_monitoring,
):
    """Test successful scene processing."""
    stac_item = load_stac_item()
    geom = wkt.loads(sample_aoi_wkt)
    scene = Scene(
        id=sample_scene_id,
        datatake_id=stac_item.properties["s2:datatake_id"],
        monitoring_aoi_id=sample_monitoring_aoi_id,
        url="https://example.com/image.tif",
        geometry=from_shape(geom, srid=4326),
    )

    scene.monitoring_aoi = MagicMock()
    scene.monitoring_aoi.geometry_shape = geom
    mock_image = MagicMock()
    mock_image.product_id = stac_item.id
    scene.images = [mock_image]

    # Update mock STAC client to return our item
    scene_processing_service.stac_client._items = [stac_item]

    # Mock odc.stac.load to return our mock dataset
    mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])

    with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
        mock_load.return_value = mock_ds

        scene_processing_service.process_scene(
            session=MagicMock(), monitoring=sample_monitoring, scene=scene
        )

    # Verify S3 uploads (scene + thumbnail)
    assert mock_s3_client.put_object.call_count == 2
    calls = mock_s3_client.put_object.call_args_list
    call_keys = [call.kwargs["Key"] for call in calls]
    assert f"scenes/{sample_scene_id}.webp" in call_keys
    assert f"scenes/{sample_scene_id}.thumb.webp" in call_keys

    assert scene.url == f"s3://test-bucket/scenes/{sample_scene_id}.webp"
    assert (
        scene.thumbnail_url == f"s3://test-bucket/scenes/{sample_scene_id}.thumb.webp"
    )
    assert scene.geometry is not None
    assert scene.processed == True
    assert scene.cloud_cover is not None
    assert scene.data_coverage is not None


def test_process_scene_skipped_high_cloud_cover(
    scene_processing_service,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_scene_id,
):
    """Test that scene is skipped when cloud cover exceeds threshold."""
    stac_item = load_stac_item()
    geom = wkt.loads(sample_aoi_wkt)
    scene = Scene(
        id=sample_scene_id,
        datatake_id=stac_item.properties["s2:datatake_id"],
        monitoring_aoi_id=sample_monitoring_aoi_id,
        url="https://example.com/image.tif",
        geometry=from_shape(geom, srid=4326),
    )

    scene.monitoring_aoi = MagicMock()
    scene.monitoring_aoi.geometry_shape = geom
    mock_image = MagicMock()
    mock_image.product_id = stac_item.id
    scene.images = [mock_image]

    scene_processing_service.stac_client._items = [stac_item]

    monitoring = MagicMock()
    monitoring.max_cloud_cover = 5.0  # Very low threshold
    monitoring.min_data_coverage = None

    # Create SCL data with lots of clouds
    mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])
    # Override with mostly clouds
    mock_ds["SCL"].values[:] = 9  # High probability clouds

    with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
        mock_load.return_value = mock_ds

        mock_session = MagicMock()
        scene_processing_service.process_scene(
            session=mock_session, monitoring=monitoring, scene=scene
        )

    assert scene.skipped is True
    assert scene.processed is False
    mock_session.flush.assert_called()


def test_process_scene_odc_stac_error(
    scene_processing_service,
    sample_aoi_wkt,
    sample_monitoring_aoi_id,
    sample_scene_id,
    sample_monitoring,
):
    """Test scene processing when odc-stac fails."""
    stac_item = load_stac_item()
    geom = wkt.loads(sample_aoi_wkt)
    scene = Scene(
        id=sample_scene_id,
        datatake_id=stac_item.properties["s2:datatake_id"],
        monitoring_aoi_id=sample_monitoring_aoi_id,
        url="https://example.com/image.tif",
        geometry=from_shape(geom, srid=4326),
    )

    scene.monitoring_aoi = MagicMock()
    scene.monitoring_aoi.geometry_shape = geom
    mock_image = MagicMock()
    mock_image.product_id = stac_item.id
    scene.images = [mock_image]

    scene_processing_service.stac_client._items = [stac_item]

    with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
        mock_load.side_effect = Exception("Failed to load data")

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

    png_buffer = BytesIO(b"test-data")

    with pytest.raises(S3StorageError, match="Failed to upload scene to S3"):
        scene_processing_service._upload_to_s3(png_buffer, "test-path.tif")


def test_resize_image_no_resize_needed(scene_processing_service):
    """Test that image is not resized when it's already below max size."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (512, 512, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_image(img, max_size, format="PNG")

    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (512, 512)


def test_resize_image_resize_height(scene_processing_service):
    """Test that image is resized when height exceeds max size."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (2048, 1024, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_image(img, max_size, format="PNG")

    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (512, 1024)


def test_resize_image_resize_width(scene_processing_service):
    """Test that image is resized when width exceeds max size."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (1024, 2048, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_image(img, max_size, format="PNG")

    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (1024, 512)


def test_resize_image_maintains_aspect_ratio(scene_processing_service):
    """Test that image resizing maintains aspect ratio."""
    rng = np.random.default_rng()
    img_array = rng.integers(0, 255, (2048, 2048, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)

    max_size = 1024

    resized_buffer = scene_processing_service._resize_image(img, max_size, format="PNG")

    resized_img = Image.open(resized_buffer)
    assert resized_img.size == (1024, 1024)


class TestCloudCoverageFiltering:
    """Tests for cloud coverage filtering feature."""

    def test_scene_skipped_when_cloud_cover_exceeds_threshold(
        self,
        scene_processing_service,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_scene_id,
    ):
        """Test that scene is marked as skipped when cloud cover exceeds max_cloud_cover."""
        stac_item = load_stac_item()
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_scene_id,
            datatake_id=stac_item.properties["s2:datatake_id"],
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        mock_image = MagicMock()
        mock_image.product_id = stac_item.id
        scene.images = [mock_image]

        scene_processing_service.stac_client._items = [stac_item]

        monitoring = MagicMock()
        monitoring.max_cloud_cover = 20.0
        monitoring.min_data_coverage = None

        # Create SCL data with high cloud cover
        mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])
        mock_ds["SCL"].values[:] = 8  # All medium probability clouds

        with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
            mock_load.return_value = mock_ds

            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

        assert scene.skipped is True
        assert scene.processed is False
        mock_session.flush.assert_called_once()

    def test_scene_not_skipped_when_cloud_cover_below_threshold(
        self,
        scene_processing_service,
        mock_s3_client,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_scene_id,
    ):
        """Test that scene is processed normally when cloud cover is below threshold."""
        stac_item = load_stac_item()
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_scene_id,
            datatake_id=stac_item.properties["s2:datatake_id"],
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        mock_image = MagicMock()
        mock_image.product_id = stac_item.id
        scene.images = [mock_image]

        scene_processing_service.stac_client._items = [stac_item]

        monitoring = MagicMock()
        monitoring.max_cloud_cover = 50.0
        monitoring.min_data_coverage = None

        # Create SCL data with low cloud cover (mostly vegetation)
        mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])

        with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
            mock_load.return_value = mock_ds

            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

        assert scene.skipped is False
        assert scene.processed is True

    def test_scene_not_skipped_when_max_cloud_cover_not_set(
        self,
        scene_processing_service,
        mock_s3_client,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_scene_id,
    ):
        """Test that scene is processed when max_cloud_cover is None (no filtering)."""
        stac_item = load_stac_item()
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_scene_id,
            datatake_id=stac_item.properties["s2:datatake_id"],
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        mock_image = MagicMock()
        mock_image.product_id = stac_item.id
        scene.images = [mock_image]

        scene_processing_service.stac_client._items = [stac_item]

        monitoring = MagicMock()
        monitoring.max_cloud_cover = None
        monitoring.min_data_coverage = None

        # Create dataset with high cloud cover but valid data coverage
        # Use value 4 (vegetation) for most pixels, but 80% clouds
        mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])
        # Set 80% to clouds (value 9), keep 20% as vegetation (value 4)
        mock_ds["SCL"].values[:, :80, :] = 9  # High probability clouds
        mock_ds["SCL"].values[:, 80:, :] = 4  # Vegetation (valid data)

        with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
            mock_load.return_value = mock_ds

            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

        # Even with high cloud cover, should process when no threshold set
        assert scene.skipped is False
        assert scene.processed is True
        assert scene.cloud_cover is not None
        assert scene.cloud_cover > 50  # Verify high cloud cover was calculated


class TestDataCoverageFiltering:
    """Tests for data coverage filtering feature."""

    def test_scene_skipped_when_data_coverage_below_threshold(
        self,
        scene_processing_service,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_scene_id,
    ):
        """Test that scene is marked as skipped when data coverage is below min_data_coverage."""
        stac_item = load_stac_item()
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_scene_id,
            datatake_id=stac_item.properties["s2:datatake_id"],
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        mock_image = MagicMock()
        mock_image.product_id = stac_item.id
        scene.images = [mock_image]

        scene_processing_service.stac_client._items = [stac_item]

        monitoring = MagicMock()
        monitoring.max_cloud_cover = None  # Disable cloud cover check
        monitoring.min_data_coverage = 80.0

        # Create SCL data with low data coverage
        mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])
        # Set 50% to NO_DATA (value 0), keep 50% as vegetation (value 4)
        mock_ds["SCL"].values[:, :50, :] = 0  # NO_DATA
        mock_ds["SCL"].values[:, 50:, :] = 4  # Vegetation (valid data)

        with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
            mock_load.return_value = mock_ds

            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

        assert scene.skipped is True
        assert scene.processed is False
        mock_session.flush.assert_called_once()

    def test_scene_not_skipped_when_data_coverage_above_threshold(
        self,
        scene_processing_service,
        mock_s3_client,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_scene_id,
    ):
        """Test that scene is processed normally when data coverage is above threshold."""
        stac_item = load_stac_item()
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_scene_id,
            datatake_id=stac_item.properties["s2:datatake_id"],
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        mock_image = MagicMock()
        mock_image.product_id = stac_item.id
        scene.images = [mock_image]

        scene_processing_service.stac_client._items = [stac_item]

        monitoring = MagicMock()
        monitoring.max_cloud_cover = None
        monitoring.min_data_coverage = 80.0

        # Create SCL data with high data coverage (100% valid)
        mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])
        mock_ds["SCL"].values[:] = 4  # Vegetation (valid data)

        with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
            mock_load.return_value = mock_ds

            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

        assert scene.skipped is False
        assert scene.processed is True

    def test_scene_not_skipped_when_min_data_coverage_not_set(
        self,
        scene_processing_service,
        mock_s3_client,
        sample_aoi_wkt,
        sample_monitoring_aoi_id,
        sample_scene_id,
    ):
        """Test that scene is processed when min_data_coverage is None (no filtering)."""
        stac_item = load_stac_item()
        geom = wkt.loads(sample_aoi_wkt)
        scene = Scene(
            id=sample_scene_id,
            datatake_id=stac_item.properties["s2:datatake_id"],
            monitoring_aoi_id=sample_monitoring_aoi_id,
            url="https://example.com/image.tif",
            geometry=from_shape(geom, srid=4326),
        )

        scene.monitoring_aoi = MagicMock()
        scene.monitoring_aoi.geometry_shape = geom
        mock_image = MagicMock()
        mock_image.product_id = stac_item.id
        scene.images = [mock_image]

        scene_processing_service.stac_client._items = [stac_item]

        monitoring = MagicMock()
        monitoring.max_cloud_cover = None
        monitoring.min_data_coverage = None

        # Create dataset with low data coverage
        mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])
        # Set 90% to NO_DATA (value 0)
        mock_ds["SCL"].values[:, :90, :] = 0
        mock_ds["SCL"].values[:, 90:, :] = 4

        with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
            mock_load.return_value = mock_ds

            mock_session = MagicMock()
            scene_processing_service.process_scene(
                session=mock_session, monitoring=monitoring, scene=scene
            )

        assert scene.skipped is False
        assert scene.processed is True
        assert scene.data_coverage is not None
        assert scene.data_coverage < 20  # Verify low data coverage was calculated
