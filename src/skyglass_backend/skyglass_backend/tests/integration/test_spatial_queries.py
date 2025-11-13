"""Integration tests for spatial queries with PostGIS."""

from datetime import UTC, datetime

from geoalchemy2.functions import ST_Intersects
from sqlmodel import Session, select

from skyglass_backend.models.image import Image
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI, MonitoringType
from skyglass_backend.models.scene import Scene
from skyglass_backend.models.user import User, UserRole
from skyglass_backend.tests.testing_utils.constants import (
    TEST_GEOMETRY,
    TEST_GEOMETRY_ALT,
)
from skyglass_backend.tests.testing_utils.utils import random_email, random_lower_string


def test_find_images_intersecting_monitoring_aoi(db_session: Session) -> None:
    """Test finding all images that intersect with a monitoring's AOI.

    This tests spatial queries using PostGIS ST_Intersects function.
    """
    # Create user and monitoring
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()

    monitoring_type = MonitoringType(
        name=f"Spatial Test {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Spatial Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi)
    db_session.commit()

    # Create images - one intersecting, one not
    intersecting_image = Image(
        product_id=f"S2A_INTERSECT_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,  # Same geometry, will intersect
        url="https://example.com/intersect.tif",
    )
    non_intersecting_image = Image(
        product_id=f"S2A_NO_INTERSECT_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY_ALT,  # Different geometry
        url="https://example.com/no_intersect.tif",
    )
    db_session.add(intersecting_image)
    db_session.add(non_intersecting_image)
    db_session.commit()

    # Query images that intersect with the AOI using PostGIS
    statement = select(Image).where(ST_Intersects(Image.geometry, aoi.geometry))
    intersecting_images = db_session.exec(statement).all()

    # Should find the intersecting image
    assert len(intersecting_images) >= 1
    assert intersecting_image in intersecting_images
    assert non_intersecting_image not in intersecting_images


def test_find_all_aois_intersecting_with_image(db_session: Session) -> None:
    """Test finding all monitoring AOIs that intersect with a new image.

    This simulates the use case: a new satellite image arrives, which
    monitorings should process it?
    """
    # Create two users with different AOIs
    user1 = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    user2 = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
    )
    db_session.add(user1)
    db_session.add(user2)
    db_session.commit()

    monitoring_type = MonitoringType(
        name=f"AOI Intersect {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # User 1 monitors area A (TEST_GEOMETRY)
    monitoring1 = Monitoring(
        user_id=user1.id,
        monitoring_type_id=monitoring_type.id,
        name="Monitoring Area A",
        active=True,
    )
    db_session.add(monitoring1)
    db_session.commit()

    aoi1 = MonitoringAOI(
        monitoring_id=monitoring1.id,
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi1)
    db_session.commit()

    # User 2 monitors area B (TEST_GEOMETRY_ALT)
    monitoring2 = Monitoring(
        user_id=user2.id,
        monitoring_type_id=monitoring_type.id,
        name="Monitoring Area B",
        active=True,
    )
    db_session.add(monitoring2)
    db_session.commit()

    aoi2 = MonitoringAOI(
        monitoring_id=monitoring2.id,
        geometry=TEST_GEOMETRY_ALT,
    )
    db_session.add(aoi2)
    db_session.commit()

    # New image arrives covering area A
    new_image = Image(
        product_id=f"S2A_NEW_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,  # Covers area A
        url="https://example.com/new_image.tif",
    )
    db_session.add(new_image)
    db_session.commit()

    # Find all active AOIs that intersect with this image
    statement = (
        select(MonitoringAOI)
        .join(Monitoring)
        .where(ST_Intersects(MonitoringAOI.geometry, new_image.geometry))
        .where(Monitoring.active == True)  # noqa: E712
    )
    intersecting_aois = db_session.exec(statement).all()

    # Should find AOI1 but not AOI2
    assert len(intersecting_aois) >= 1
    assert aoi1 in intersecting_aois
    assert aoi2 not in intersecting_aois


def test_spatial_query_with_cloud_cover_filter(db_session: Session) -> None:
    """Test finding suitable images for an AOI with quality filters.

    This combines spatial queries with quality criteria (cloud cover).
    """
    # Create monitoring with AOI
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
    )
    db_session.add(user)
    db_session.commit()

    monitoring_type = MonitoringType(
        name=f"Cloud Filter {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Quality Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi)
    db_session.commit()

    # Create images with different cloud cover
    clear_image = Image(
        product_id=f"S2A_CLEAR_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/clear.tif",
        cloud_cover=5.0,
    )
    cloudy_image = Image(
        product_id=f"S2A_CLOUDY_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/cloudy.tif",
        cloud_cover=85.0,
    )
    db_session.add(clear_image)
    db_session.add(cloudy_image)
    db_session.commit()

    # Query images that:
    # 1. Intersect with the AOI
    # 2. Have cloud cover < 20%
    max_cloud_cover = 20.0
    statement = (
        select(Image)
        .where(ST_Intersects(Image.geometry, aoi.geometry))
        .where(Image.cloud_cover < max_cloud_cover)
    )
    suitable_images = db_session.exec(statement).all()

    # Should only find the clear image
    assert len(suitable_images) >= 1
    assert clear_image in suitable_images
    assert cloudy_image not in suitable_images


def test_scenes_preserve_spatial_relationships(db_session: Session) -> None:
    """Test that scenes maintain correct spatial relationships.

    When a scene is created by clipping an image to an AOI, the scene's
    geometry should intersect with both the image and the AOI.
    """
    # Create monitoring with AOI
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()

    monitoring_type = MonitoringType(
        name=f"Scene Spatial {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Scene Test",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi)
    db_session.commit()

    # Create image
    image = Image(
        product_id=f"S2A_SCENE_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Create scene (in practice, this would be clipped to AOI)
    scene = Scene(
        image_id=image.id,
        monitoring_aoi_id=aoi.id,
        file_path="s3://bucket/scene.tif",
        geometry=TEST_GEOMETRY,  # In production, this would be AOI clipped
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.commit()

    # Verify spatial relationships using PostGIS
    # Scene should intersect with both image and AOI
    stmt_image = select(Scene).where(
        ST_Intersects(Scene.geometry, image.geometry)
    ).where(Scene.id == scene.id)
    scenes_intersecting_image = db_session.exec(stmt_image).all()
    assert len(scenes_intersecting_image) == 1

    stmt_aoi = select(Scene).where(
        ST_Intersects(Scene.geometry, aoi.geometry)
    ).where(Scene.id == scene.id)
    scenes_intersecting_aoi = db_session.exec(stmt_aoi).all()
    assert len(scenes_intersecting_aoi) == 1


def test_query_monitorings_by_geographic_area(db_session: Session) -> None:
    """Test finding all monitorings in a specific geographic area.

    This is useful for administrative queries like "show me all monitorings
    in this region".
    """
    # Create multiple users with monitorings in different areas
    user1 = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    user2 = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user1)
    db_session.add(user2)
    db_session.commit()

    monitoring_type = MonitoringType(
        name=f"Geographic {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    # User 1 monitoring in area A
    monitoring1 = Monitoring(
        user_id=user1.id,
        monitoring_type_id=monitoring_type.id,
        name="Region A Monitoring",
        active=True,
    )
    db_session.add(monitoring1)
    db_session.commit()

    aoi1 = MonitoringAOI(
        monitoring_id=monitoring1.id,
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi1)
    db_session.commit()

    # User 2 monitoring in area B
    monitoring2 = Monitoring(
        user_id=user2.id,
        monitoring_type_id=monitoring_type.id,
        name="Region B Monitoring",
        active=True,
    )
    db_session.add(monitoring2)
    db_session.commit()

    aoi2 = MonitoringAOI(
        monitoring_id=monitoring2.id,
        geometry=TEST_GEOMETRY_ALT,
    )
    db_session.add(aoi2)
    db_session.commit()

    # Query all monitorings in area A
    target_area = TEST_GEOMETRY
    statement = (
        select(Monitoring)
        .join(MonitoringAOI)
        .where(ST_Intersects(MonitoringAOI.geometry, target_area))
    )
    monitorings_in_area = db_session.exec(statement).all()

    # Should find monitoring1 but not monitoring2
    assert len(monitorings_in_area) >= 1
    assert monitoring1 in monitorings_in_area
    assert monitoring2 not in monitorings_in_area


def test_multiple_aois_per_monitoring_spatial_query(db_session: Session) -> None:
    """Test spatial queries when a monitoring has multiple AOIs.

    A monitoring can have multiple AOIs (different geographic areas to monitor).
    Test that spatial queries work correctly with this structure.
    """
    # Create user and monitoring
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.ENTERPRISE,
    )
    db_session.add(user)
    db_session.commit()

    monitoring_type = MonitoringType(
        name=f"Multi AOI {random_lower_string()}", description="Test"
    )
    db_session.add(monitoring_type)
    db_session.commit()

    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type_id=monitoring_type.id,
        name="Multi-Area Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create two AOIs in different areas
    aoi_a = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry=TEST_GEOMETRY,
    )
    aoi_b = MonitoringAOI(
        monitoring_id=monitoring.id,
        geometry=TEST_GEOMETRY_ALT,
    )
    db_session.add(aoi_a)
    db_session.add(aoi_b)
    db_session.commit()

    # Create images covering each area
    image_a = Image(
        product_id=f"S2A_AREA_A_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/area_a.tif",
    )
    image_b = Image(
        product_id=f"S2A_AREA_B_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY_ALT,
        url="https://example.com/area_b.tif",
    )
    db_session.add(image_a)
    db_session.add(image_b)
    db_session.commit()

    # Find all AOIs for this monitoring that intersect with image_a
    statement = (
        select(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring.id)
        .where(ST_Intersects(MonitoringAOI.geometry, image_a.geometry))
    )
    intersecting_aois = db_session.exec(statement).all()

    # Should find only aoi_a
    assert len(intersecting_aois) >= 1
    assert aoi_a in intersecting_aois
    assert aoi_b not in intersecting_aois

    # Verify monitoring has both AOIs
    db_session.refresh(monitoring)
    assert len(monitoring.aois) == 2
