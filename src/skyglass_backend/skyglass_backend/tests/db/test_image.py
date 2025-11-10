"""Tests for image CRUD operations."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlmodel import Session, select

from skyglass_backend.models.image import Image
from skyglass_backend.tests.testing_utils.utils import random_lower_string


def test_create_image(db_session: Session) -> None:
    """Test creating an image."""
    product_id = f"S2A_MSIL2A_20231115T103321_{random_lower_string()}"
    acquisition_date = datetime(2023, 11, 15, 10, 33, 21, tzinfo=UTC)
    cloud_cover = 15.5
    geometry = "POLYGON((10 50, 11 50, 11 51, 10 51, 10 50))"
    download_url = "https://example.com/sentinel2/image.tif"

    image = Image(
        product_id=product_id,
        acquisition_date=acquisition_date,
        cloud_cover=cloud_cover,
        geometry=geometry,
        download_url=download_url,
        processing_baseline="04.00",
        relative_orbit_number=22,
        satellite_platform="sentinel-2a",
        instrument="MSI",
        tile_id="33UUP",
        data_coverage=95.0,
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    assert image.id is not None
    assert image.product_id == product_id
    assert image.acquisition_date == acquisition_date
    assert image.cloud_cover == cloud_cover
    assert image.geometry is not None
    assert image.download_url == download_url
    assert image.downloaded is False  # Default value
    assert image.processed is False  # Default value
    assert image.processing_baseline == "04.00"
    assert image.relative_orbit_number == 22
    assert image.satellite_platform == "sentinel-2a"
    assert image.instrument == "MSI"
    assert image.tile_id == "33UUP"
    assert image.data_coverage == 95.0
    assert image.created_at is not None


def test_image_product_id_unique(db_session: Session) -> None:
    """Test that product_id must be unique."""
    product_id = f"S2A_UNIQUE_PRODUCT_{random_lower_string()}"

    image1 = Image(
        product_id=product_id,
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/image1.tif",
    )
    db_session.add(image1)
    db_session.commit()

    # Try to create another image with the same product_id
    image2 = Image(
        product_id=product_id,
        acquisition_date=datetime.now(UTC),
        cloud_cover=20.0,
        geometry="POLYGON((2 2, 3 2, 3 3, 2 3, 2 2))",
        download_url="https://example.com/image2.tif",
    )
    db_session.add(image2)

    try:
        db_session.commit()
        pytest.fail("Should have raised an integrity error for duplicate product_id")
    except Exception:
        db_session.rollback()


def test_image_minimal_creation(db_session: Session) -> None:
    """Test creating image with only required fields."""
    image = Image(
        product_id=f"S2A_MINIMAL_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=5.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/minimal.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    assert image.id is not None
    assert image.processing_baseline is None
    assert image.relative_orbit_number is None
    assert image.satellite_platform is None
    assert image.instrument is None
    assert image.tile_id is None
    assert image.data_coverage is None


def test_image_cloud_cover_validation(db_session: Session) -> None:
    """Test that cloud_cover must be between 0 and 100."""
    # Test valid values at boundaries
    image_0 = Image(
        product_id=f"S2A_CLOUD_0_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=0.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/cloud0.tif",
    )
    db_session.add(image_0)
    db_session.commit()
    db_session.refresh(image_0)
    assert image_0.cloud_cover == 0.0

    image_100 = Image(
        product_id=f"S2A_CLOUD_100_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=100.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/cloud100.tif",
    )
    db_session.add(image_100)
    db_session.commit()
    db_session.refresh(image_100)
    assert image_100.cloud_cover == 100.0

    # Test invalid value > 100
    image_invalid = Image(
        product_id=f"S2A_CLOUD_INVALID_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=101.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/cloud_invalid.tif",
    )
    db_session.add(image_invalid)

    try:
        db_session.commit()
        pytest.fail("Should have raised a check constraint error for cloud_cover > 100")
    except Exception:
        db_session.rollback()


def test_image_data_coverage_validation(db_session: Session) -> None:
    """Test that data_coverage must be between 0 and 100 or NULL."""
    # Test NULL (should be allowed)
    image_null = Image(
        product_id=f"S2A_COVERAGE_NULL_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/coverage_null.tif",
        data_coverage=None,
    )
    db_session.add(image_null)
    db_session.commit()
    db_session.refresh(image_null)
    assert image_null.data_coverage is None

    # Test valid value
    image_valid = Image(
        product_id=f"S2A_COVERAGE_VALID_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/coverage_valid.tif",
        data_coverage=75.5,
    )
    db_session.add(image_valid)
    db_session.commit()
    db_session.refresh(image_valid)
    assert image_valid.data_coverage == 75.5

    # Test invalid value > 100
    image_invalid = Image(
        product_id=f"S2A_COVERAGE_INVALID_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/coverage_invalid.tif",
        data_coverage=150.0,
    )
    db_session.add(image_invalid)

    try:
        db_session.commit()
        pytest.fail(
            "Should have raised a check constraint error for data_coverage > 100"
        )
    except Exception:
        db_session.rollback()


def test_image_update_flags(db_session: Session) -> None:
    """Test updating downloaded and processed flags."""
    image = Image(
        product_id=f"S2A_UPDATE_FLAGS_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/flags.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    assert image.downloaded is False
    assert image.processed is False

    # Update downloaded flag
    image.downloaded = True
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)
    assert image.downloaded is True
    assert image.processed is False

    # Update processed flag
    image.processed = True
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)
    assert image.downloaded is True
    assert image.processed is True


def test_query_images_by_product_id(db_session: Session) -> None:
    """Test querying images by product_id."""
    product_id = f"S2A_QUERY_PRODUCT_{random_lower_string()}"

    image = Image(
        product_id=product_id,
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/query.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Query by product_id
    statement = select(Image).where(Image.product_id == product_id)
    result = db_session.exec(statement).first()

    assert result is not None
    assert result.product_id == product_id


def test_query_images_by_tile_id(db_session: Session) -> None:
    """Test querying images by tile_id."""
    tile_id = "33UUP"

    # Create multiple images with the same tile_id
    image1 = Image(
        product_id=f"S2A_TILE1_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/tile1.tif",
        tile_id=tile_id,
    )
    image2 = Image(
        product_id=f"S2A_TILE2_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=20.0,
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
        download_url="https://example.com/tile2.tif",
        tile_id=tile_id,
    )
    db_session.add(image1)
    db_session.add(image2)
    db_session.commit()

    # Query by tile_id
    statement = select(Image).where(Image.tile_id == tile_id)
    results = db_session.exec(statement).all()

    assert len(results) >= 2
    assert image1 in results
    assert image2 in results


def test_query_images_by_downloaded_flag(db_session: Session) -> None:
    """Test querying images by downloaded flag."""
    # Create downloaded image
    image_downloaded = Image(
        product_id=f"S2A_DOWNLOADED_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/downloaded.tif",
        downloaded=True,
    )
    db_session.add(image_downloaded)
    db_session.commit()

    # Query only downloaded images
    statement = select(Image).where(Image.downloaded == True)  # noqa: E712
    results = db_session.exec(statement).all()

    assert any(img.product_id == image_downloaded.product_id for img in results)
    assert all(img.downloaded is True for img in results)


def test_query_images_by_processed_flag(db_session: Session) -> None:
    """Test querying images by processed flag."""
    # Create unprocessed image
    image_unprocessed = Image(
        product_id=f"S2A_UNPROCESSED_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/unprocessed.tif",
        processed=False,
    )
    db_session.add(image_unprocessed)
    db_session.commit()

    # Query only unprocessed images
    statement = select(Image).where(Image.processed == False)  # noqa: E712
    results = db_session.exec(statement).all()

    assert any(img.product_id == image_unprocessed.product_id for img in results)


def test_query_images_by_acquisition_date(db_session: Session) -> None:
    """Test querying images by acquisition date."""
    date1 = datetime(2023, 1, 1, tzinfo=UTC)
    date2 = datetime(2023, 6, 1, tzinfo=UTC)
    date3 = datetime(2023, 12, 1, tzinfo=UTC)

    image1 = Image(
        product_id=f"S2A_DATE1_{random_lower_string()}",
        acquisition_date=date1,
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/date1.tif",
    )
    image2 = Image(
        product_id=f"S2A_DATE2_{random_lower_string()}",
        acquisition_date=date2,
        cloud_cover=20.0,
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
        download_url="https://example.com/date2.tif",
    )
    image3 = Image(
        product_id=f"S2A_DATE3_{random_lower_string()}",
        acquisition_date=date3,
        cloud_cover=30.0,
        geometry="POLYGON((2 2, 3 2, 3 3, 2 3, 2 2))",
        download_url="https://example.com/date3.tif",
    )
    db_session.add_all([image1, image2, image3])
    db_session.commit()

    # Query images between two dates
    statement = select(Image).where(
        Image.acquisition_date >= date2, Image.acquisition_date < date3
    )
    results = db_session.exec(statement).all()

    # Should only get image2
    assert any(img.product_id == image2.product_id for img in results)


def test_query_images_by_cloud_cover(db_session: Session) -> None:
    """Test querying images by cloud cover percentage."""
    image_low = Image(
        product_id=f"S2A_LOW_CLOUD_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=5.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/low_cloud.tif",
    )
    image_high = Image(
        product_id=f"S2A_HIGH_CLOUD_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=75.0,
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
        download_url="https://example.com/high_cloud.tif",
    )
    db_session.add_all([image_low, image_high])
    db_session.commit()

    # Query images with cloud cover less than 20%
    statement = select(Image).where(Image.cloud_cover < 20.0)
    results = db_session.exec(statement).all()

    # Should include image_low but not image_high
    assert any(img.product_id == image_low.product_id for img in results)
    assert all(img.cloud_cover < 20.0 for img in results)


def test_image_with_different_geometry_types(db_session: Session) -> None:
    """Test creating images with different PostGIS geometry types."""
    # Test with Polygon
    image_polygon = Image(
        product_id=f"S2A_POLYGON_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/polygon.tif",
    )
    db_session.add(image_polygon)
    db_session.commit()
    db_session.refresh(image_polygon)
    assert image_polygon.geometry is not None

    # Test with MultiPolygon
    image_multipolygon = Image(
        product_id=f"S2A_MULTIPOLYGON_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="MULTIPOLYGON(((0 0, 1 0, 1 1, 0 1, 0 0)), ((2 2, 3 2, 3 3, 2 3, 2 2)))",
        download_url="https://example.com/multipolygon.tif",
    )
    db_session.add(image_multipolygon)
    db_session.commit()
    db_session.refresh(image_multipolygon)
    assert image_multipolygon.geometry is not None


def test_image_invalid_geometry(db_session: Session) -> None:
    """Test that invalid WKT geometry raises an error."""
    image = Image(
        product_id=f"S2A_INVALID_GEOM_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="INVALID GEOMETRY STRING",
        download_url="https://example.com/invalid.tif",
    )
    db_session.add(image)

    try:
        db_session.commit()
        pytest.fail("Should have raised an error for invalid WKT geometry")
    except Exception:
        db_session.rollback()


def test_image_timestamps(db_session: Session) -> None:
    """Test that image created_at timestamp is set correctly."""
    image = Image(
        product_id=f"S2A_TIMESTAMP_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/timestamp.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    assert image.created_at is not None
    # Verify timestamp is recent (within last minute)
    now = datetime.now(UTC)
    created_at = (
        image.created_at.replace(tzinfo=UTC)
        if image.created_at.tzinfo is None
        else image.created_at
    )
    time_diff = (now - created_at).total_seconds()
    assert 0 <= time_diff < 60


def test_delete_image(db_session: Session) -> None:
    """Test deleting an image."""
    image = Image(
        product_id=f"S2A_DELETE_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/delete.tif",
    )
    db_session.add(image)
    db_session.commit()

    image_id = image.id

    # Delete the image
    db_session.delete(image)
    db_session.commit()

    # Verify image is deleted
    result = db_session.get(Image, image_id)
    assert result is None


def test_image_field_max_lengths(db_session: Session) -> None:
    """Test that string fields respect max lengths."""
    # Test product_id max length (255)
    long_product_id = "A" * 255
    image = Image(
        product_id=long_product_id,
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/maxlength.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)
    assert len(image.product_id) == 255


def test_image_satellite_platforms(db_session: Session) -> None:
    """Test images from different Sentinel-2 satellites."""
    image_2a = Image(
        product_id=f"S2A_PLATFORM_2A_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/2a.tif",
        satellite_platform="sentinel-2a",
    )
    image_2b = Image(
        product_id=f"S2B_PLATFORM_2B_{random_lower_string()}",
        acquisition_date=datetime.now(UTC),
        cloud_cover=15.0,
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
        download_url="https://example.com/2b.tif",
        satellite_platform="sentinel-2b",
    )
    db_session.add_all([image_2a, image_2b])
    db_session.commit()

    # Query by platform
    statement = select(Image).where(Image.satellite_platform == "sentinel-2a")
    results = db_session.exec(statement).all()

    assert any(img.product_id == image_2a.product_id for img in results)


def test_query_images_with_multiple_filters(db_session: Session) -> None:
    """Test querying images with multiple filter conditions."""
    tile_id = "33UVP"
    target_date = datetime(2023, 6, 15, tzinfo=UTC)

    image_match = Image(
        product_id=f"S2A_MATCH_{random_lower_string()}",
        acquisition_date=target_date,
        cloud_cover=10.0,
        geometry="POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
        download_url="https://example.com/match.tif",
        tile_id=tile_id,
        downloaded=True,
        processed=False,
    )
    image_no_match = Image(
        product_id=f"S2A_NO_MATCH_{random_lower_string()}",
        acquisition_date=target_date,
        cloud_cover=80.0,  # High cloud cover
        geometry="POLYGON((1 1, 2 1, 2 2, 1 2, 1 1))",
        download_url="https://example.com/no_match.tif",
        tile_id=tile_id,
        downloaded=True,
        processed=False,
    )
    db_session.add_all([image_match, image_no_match])
    db_session.commit()

    # Query with multiple conditions
    statement = select(Image).where(
        Image.tile_id == tile_id,
        Image.cloud_cover < 20.0,
        Image.downloaded == True,  # noqa: E712
        Image.processed == False,  # noqa: E712
    )
    results = db_session.exec(statement).all()

    # Should only match image_match
    assert any(img.product_id == image_match.product_id for img in results)
    assert all(img.cloud_cover < 20.0 for img in results)
