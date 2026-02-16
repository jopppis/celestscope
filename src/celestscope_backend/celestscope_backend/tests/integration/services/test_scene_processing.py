"""Integration tests for scene processing service with mocked external I/O."""

from collections.abc import Generator
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from moto import mock_aws
from sqlmodel import Session

from celestscope_backend.models import Scene
from celestscope_backend.models.image import Image
from celestscope_backend.models.monitoring import Monitoring, MonitoringAOI
from celestscope_backend.models.scene_image import SceneImage
from celestscope_backend.services import SceneProcessingService
from celestscope_backend.services.storage_service import StorageService
from celestscope_backend.tests.fixtures import (
    MockSTACClient,
    create_mock_xarray_dataset,
    load_stac_item,
)


@pytest.fixture
def storage_service() -> Generator[StorageService]:
    """Create StorageService with mocked S3 backend."""
    import boto3

    with mock_aws():
        # Setup mock S3
        s3 = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="test-key",
            aws_secret_access_key="test-secret",
        )
        s3.create_bucket(Bucket="test-bucket")

        with (
            patch(
                "celestscope_backend.services.scene_processing.settings"
            ) as mock_settings,
            patch(
                "celestscope_backend.services.storage_service.settings", mock_settings
            ),
        ):
            mock_settings.STORAGE_S3_ENDPOINT = None
            mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
            mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
            mock_settings.STORAGE_S3_BUCKET = "test-bucket"
            mock_settings.MAX_LLM_IMAGE_SIZE = 1024

            service = StorageService()
            yield service


@pytest.fixture
def mock_stac_client():
    """Create a mock STAC client using fixtures."""
    return MockSTACClient([load_stac_item()])


def test_scene_processing_workflow(
    storage_service: StorageService,
    mock_stac_client: MockSTACClient,
    db_session: Session,
    test_monitoring: Monitoring,
):
    """Test scene processing with real database and mocked external I/O."""
    # Disable cloud cover threshold for this test
    test_monitoring.max_cloud_cover = None
    db_session.add(test_monitoring)
    db_session.commit()

    stac_item = load_stac_item()

    # Create image matching the STAC item
    stac_image = Image(
        product_id=stac_item.id,
        datatake_id=stac_item.properties["s2:datatake_id"],
        url=stac_item.assets["visual"].href,
        acquisition_datetime=datetime(2026, 1, 3, 14, 7, 11, tzinfo=UTC),
        relative_orbit_number=stac_item.properties["sat:relative_orbit"],
        satellite_platform=stac_item.properties["platform"].lower(),
        instrument=stac_item.properties["instruments"][0],
        tile_id=stac_item.properties["s2:mgrs_tile"],
        cloud_cover=stac_item.properties["eo:cloud_cover"],
        snow_cover=stac_item.properties.get("s2:snow_ice_percentage", 0.0),
        geometry="POLYGON ((-51.95 18.99, -50.91 18.99, -50.91 18.00, -51.94 18.00, -51.95 18.99))",
    )

    # AOI within the image bounds
    monitoring_geom_wkt = (
        "POLYGON ((-51.5 18.5, -51.4 18.5, -51.4 18.6, -51.5 18.6, -51.5 18.5))"
    )

    aoi = MonitoringAOI(
        monitoring_id=test_monitoring.id,
        name="Test AOI",
        geometry=monitoring_geom_wkt,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    db_session.add(stac_image)
    db_session.commit()
    db_session.refresh(stac_image)

    scene = Scene(
        datatake_id=stac_item.properties["s2:datatake_id"],
        monitoring_aoi_id=aoi.id,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=stac_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    processing_service = SceneProcessingService(
        storage_service=storage_service, stac_client=mock_stac_client
    )

    mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])

    with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
        mock_load.return_value = mock_ds

        processing_service.process_scene(
            db_session, monitoring=test_monitoring, scene=scene
        )

    assert scene.processed == True
    assert scene.url == f"s3://test-bucket/scenes/{scene.id}.webp"
    assert scene.geometry is not None
    assert scene.cloud_cover is not None
    assert scene.data_coverage is not None

    # Verify file was uploaded to S3
    s3_key = scene.url.replace("s3://test-bucket/", "")
    # Use the storage_service's client to verify
    response = storage_service.s3_client.get_object(Bucket="test-bucket", Key=s3_key)
    assert response["Body"] is not None


def test_scene_processing_skipped_due_to_cloud_cover(
    storage_service: StorageService,
    mock_stac_client: MockSTACClient,
    db_session: Session,
    test_monitoring: Monitoring,
):
    """Test that scenes with high cloud cover are skipped."""
    stac_item = load_stac_item()

    # Set strict cloud cover threshold
    test_monitoring.max_cloud_cover = 5.0
    db_session.add(test_monitoring)
    db_session.commit()

    stac_image = Image(
        product_id=stac_item.id,
        datatake_id=stac_item.properties["s2:datatake_id"],
        url=stac_item.assets["visual"].href,
        acquisition_datetime=datetime(2026, 1, 3, 14, 7, 11, tzinfo=UTC),
        geometry="POLYGON ((-51.95 18.99, -50.91 18.99, -50.91 18.00, -51.94 18.00, -51.95 18.99))",
    )

    monitoring_geom_wkt = (
        "POLYGON ((-51.5 18.5, -51.4 18.5, -51.4 18.6, -51.5 18.6, -51.5 18.5))"
    )

    aoi = MonitoringAOI(
        monitoring_id=test_monitoring.id,
        name="Test AOI Cloud Skip",
        geometry=monitoring_geom_wkt,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    db_session.add(stac_image)
    db_session.commit()
    db_session.refresh(stac_image)

    scene = Scene(
        datatake_id=stac_item.properties["s2:datatake_id"],
        monitoring_aoi_id=aoi.id,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=stac_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    processing_service = SceneProcessingService(
        storage_service=storage_service, stac_client=mock_stac_client
    )

    # Create SCL data with high cloud cover
    mock_ds = create_mock_xarray_dataset(bands=["B04", "B03", "B02", "SCL"])
    mock_ds["SCL"].values[:] = 9  # All high probability clouds

    with patch("celestscope_backend.utils.stac_helpers.odc.stac.load") as mock_load:
        mock_load.return_value = mock_ds

        processing_service.process_scene(
            db_session, monitoring=test_monitoring, scene=scene
        )

    assert scene.skipped is True
    assert scene.processed is False
    assert scene.cloud_cover is not None
    assert scene.cloud_cover > test_monitoring.max_cloud_cover
