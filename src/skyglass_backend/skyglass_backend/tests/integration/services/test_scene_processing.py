"""Integration tests for scene processing service with mocked data."""

from collections.abc import Generator
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import pytest
from moto import mock_aws
from mypy_boto3_s3 import S3Client
from sqlmodel import Session

from skyglass_backend.constants import (
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.models import Scene
from skyglass_backend.models.image import Image
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI
from skyglass_backend.services import SceneProcessingService, STACClient


@pytest.fixture
def test_raster_path() -> str:
    """Get path to test raster file."""
    return str(
        Path(__file__).parent
        / "rasters"
        / "S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316_TCI.tif"
    )


@pytest.fixture
def s3_client() -> Generator[S3Client]:
    """Mock S3 client."""
    import boto3

    with mock_aws():
        # Create mock S3 bucket
        mocked_s3_client = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="test-key",
            aws_secret_access_key="test-secret",
        )
        mocked_s3_client.create_bucket(Bucket="skyglass")

        with patch(
            "skyglass_backend.services.scene_processing.settings"
        ) as mock_settings:
            mock_settings.STORAGE_S3_ENDPOINT = None
            mock_settings.STORAGE_S3_ACCESS_KEY = "test-key"
            mock_settings.STORAGE_S3_SECRET_KEY = "test-secret"
            mock_settings.STORAGE_S3_BUCKET = "skyglass"

            yield mocked_s3_client


def test_scene_processing_workflow(
    s3_client: S3Client,
    db_session: Session,
    test_monitoring: Monitoring,
    test_raster_path: str,
):
    """Test scene processing with mocked data."""
    # Create image record with local file path
    stac_image = Image(
        product_id="S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316",
        url=test_raster_path,
        acquisition_datetime=datetime(2025, 6, 20, 10, 0, 41, tzinfo=UTC),
        relative_orbit_number=122,
        satellite_platform="sentinel-2a",
        instrument="msi",
        tile_id="T35VLG",
        cloud_cover=5.0,
        snow_cover=0.0,
        geometry="POLYGON ((23.77 60.19, 23.81 60.19, 23.81 60.21, 23.77 60.21, 23.77 60.19))",
    )

    monitoring_geom_wkt = "POLYGON ((23.7821245027098378 60.20943691842237655, 23.80852194672645084 60.20972700022475266, 23.80933417577311673 60.19238010844241415, 23.77400221224318955 60.19046556854669916, 23.7821245027098378 60.20943691842237655))"

    aoi = MonitoringAOI(
        monitoring_id=test_monitoring.id,
        geometry=monitoring_geom_wkt,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    db_session.add(stac_image)
    db_session.commit()
    db_session.refresh(stac_image)

    scene = Scene(
        image_id=stac_image.id,
        monitoring_aoi_id=aoi.id,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    # Mock the sign_planetary_computer_url to return the local path
    with patch.object(
        SceneProcessingService,
        "sign_planetary_computer_url",
        return_value=test_raster_path,
    ):
        processing_service = SceneProcessingService(s3_client)
        processed_scene = processing_service.process_scene(
            db_session=db_session, scene=scene
        )

        assert processed_scene.processed == True
        assert processed_scene == scene

        # Verify the scene was uploaded to S3
        assert processed_scene.url == f"s3://skyglass/scenes/{processed_scene.id}.tif"
        assert processed_scene.geometry is not None

        # Verify the file exists in mocked S3
        s3_key = processed_scene.url.replace("s3://skyglass/", "")
        response = s3_client.get_object(Bucket="skyglass", Key=s3_key)
        assert response["Body"] is not None


@pytest.mark.skip(reason="Manual test - run with --run-skipped")
def test_real_data_access(
    db_session: Session,
    test_monitoring: Monitoring,
):
    """Test scene processing with real data and store in real bucket.

    This test is meant to be a simple interface to test accessing files from
    STAC. It is not meant as a proper test that runs with other normal tests.
    """
    processing_service = SceneProcessingService()
    stac_client = STACClient(
        api_url=PLANETARY_COMPUTER_STAC_API_URL,
        collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
    )
    stac_image_create = stac_client.get_item_by_id(
        "S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316"
    )
    stac_image = Image.model_validate(stac_image_create)

    processing_service = SceneProcessingService()

    monitoring_geom_wkt = "POLYGON ((23.7821245027098378 60.20943691842237655, 23.80852194672645084 60.20972700022475266, 23.80933417577311673 60.19238010844241415, 23.77400221224318955 60.19046556854669916, 23.7821245027098378 60.20943691842237655))"

    aoi = MonitoringAOI(
        monitoring_id=test_monitoring.id,
        geometry=monitoring_geom_wkt,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    db_session.add(stac_image)
    db_session.commit()
    db_session.refresh(stac_image)

    scene = Scene(
        image_id=stac_image.id,
        monitoring_aoi_id=aoi.id,
    )
    db_session.add(scene)
    db_session.commit()
    db_session.refresh(scene)

    processed_scene = processing_service.process_scene(
        db_session=db_session, scene=scene
    )

    db_session.add(processed_scene)
    db_session.commit()
    db_session.refresh(processed_scene)
