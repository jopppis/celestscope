"""Integration tests for full monitoring workflow."""

from datetime import UTC, datetime

from sqlmodel import Session, select

from celestscope_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Notification,
    Scene,
    SceneImage,
    User,
    UserRole,
)
from celestscope_backend.tests.testing_utils.constants import (
    TEST_GEOMETRY,
    TEST_GEOMETRY_ALT,
)
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)
from celestscope_backend.utils.email import DeliveryStatus


def test_complete_monitoring_workflow(db_session: Session) -> None:
    """Test the complete workflow from user creation to notification delivery.

    This integration test verifies:
    1. User creates a monitoring with an AOI
    2. Satellite image is fetched and stored
    3. Scene is created for the monitoring AOI
    4. Scene is interpreted
    5. Notification is created and sent

    This tests all model relationships and the full data flow.
    """
    # Step 1: Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    # Step 2: Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Snow Monitoring - Alpine Region",
        description="Monitor snow cover changes",
        monitoring_definition="Alert when snow cover increases significantly",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    # Step 3: Create AOI
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi)
    db_session.commit()
    db_session.refresh(aoi)

    # Step 4: Satellite image arrives
    image = Image(
        product_id="S2A_MSIL2A_20240115T103321_N0510_R108_T32TPS_20240115T153456",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/sentinel2/tile.tif",
        cloud_cover=10.5,
        snow_cover=45.0,
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)

    # Step 5: Scene is created (clipped to AOI)
    scene = Scene(
        datatake_id="test_datatake_workflow_1",
        monitoring_aoi_id=aoi.id,
        url="s3://celestscope/scenes/scene_12345.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=8.0,
        data_coverage=98.0,
        processed=False,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)

    # Step 6: Scene is interpreted by LLM
    interpretation = Interpretation(
        scene_id=scene.id,
        model_name="gpt-4o",
        prompt_version="v1.0",
        interpretation_text="Snow cover has increased by approximately 30% compared to previous imagery. "
        "This indicates recent snowfall in the monitored alpine region.",
        alert_triggered=True,
        confidence=0.92,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)

    # Step 7: Notification is created and sent
    notification = Notification(
        scene_id=scene.id,
        interpretation_id=interpretation.id,
        email_delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    # Verify the complete chain through relationships
    assert user.monitorings[0] == monitoring
    assert monitoring.aois[0] == aoi
    assert aoi.scenes[0] == scene
    assert len(scene.images) == 1
    assert scene.images[0] == image
    assert scene.interpretation == interpretation
    assert interpretation.notification == notification
    assert notification.scene == scene

    # Verify data integrity
    assert monitoring.user_id == user.id
    assert monitoring.active
    assert not scene.processed
    assert interpretation.alert_triggered
    assert notification.email_delivery_status == DeliveryStatus.PENDING

    # Simulate notification sent
    notification.email_delivery_status = DeliveryStatus.SENT
    notification.email_sent_at = datetime.now(UTC)
    notification.external_id = "resend_abc123"
    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)

    assert notification.email_delivery_status == DeliveryStatus.SENT
    assert notification.email_sent_at is not None
    assert notification.external_id == "resend_abc123"


def test_full_cascade_delete_chain(db_session: Session) -> None:
    """Test that deleting a user cascades through all related entities.

    This verifies the complete cascade delete behavior:
    User -> Monitoring -> MonitoringAOI -> Scene -> Interpretation -> Notification

    Note: Images are NOT deleted when users are deleted, as they may be
    referenced by other monitorings.
    """
    # Create complete chain
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()

    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.SNOW_DETECTION,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        name="Test AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(aoi)
    db_session.commit()

    image = Image(
        product_id=f"S2A_TEST_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()

    scene = Scene(
        datatake_id="test_datatake_cascade_1",
        monitoring_aoi_id=aoi.id,
        url="s3://bucket/scene.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)
    db_session.commit()

    interpretation = Interpretation(
        scene_id=scene.id,
        model_name="gpt-4o",
        prompt_version="v1.0",
        interpretation_text="Test interpretation",
        alert_triggered=True,
    )
    db_session.add(interpretation)
    db_session.commit()

    notification = Notification(
        scene_id=scene.id,
        interpretation_id=interpretation.id,
    )
    db_session.add(notification)
    db_session.commit()

    # Store IDs for verification
    user_id = user.id
    monitoring_id = monitoring.id
    aoi_id = aoi.id
    scene_id_stored = scene.id
    interpretation_id = interpretation.id
    notification_id = notification.id
    image_id = image.id

    # Delete user - should cascade through entire chain
    db_session.delete(user)
    db_session.commit()

    # Verify all related entities are deleted
    assert db_session.get(User, user_id) is None
    assert db_session.get(Monitoring, monitoring_id) is None
    assert db_session.get(MonitoringAOI, aoi_id) is None
    assert db_session.get(Scene, scene_id_stored) is None
    assert db_session.get(Interpretation, interpretation_id) is None
    assert db_session.get(Notification, notification_id) is None

    # Verify image still exists (not cascade deleted)
    assert db_session.get(Image, image_id) is not None


def test_multiple_monitorings_same_area(db_session: Session) -> None:
    """Test that multiple users can monitor overlapping areas.

    This verifies that:
    1. Different users can create monitorings for the same geographic area
    2. Each monitoring has its own scenes and interpretations
    3. Deleting one user's monitoring doesn't affect others
    """
    # Create two users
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

    # Both users monitor the same area (same geometry)
    monitoring1 = Monitoring(
        user_id=user1.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="User 1 Deforestation Monitoring",
        active=True,
    )
    monitoring2 = Monitoring(
        user_id=user2.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="User 2 Deforestation Monitoring",
        active=True,
    )
    db_session.add(monitoring1)
    db_session.add(monitoring2)
    db_session.commit()

    aoi1 = MonitoringAOI(
        monitoring_id=monitoring1.id, name="AOI 1", geometry=TEST_GEOMETRY
    )
    aoi2 = MonitoringAOI(
        monitoring_id=monitoring2.id, name="AOI 2", geometry=TEST_GEOMETRY
    )
    db_session.add(aoi1)
    db_session.add(aoi2)
    db_session.commit()

    # Same image for both (covers the same area)
    image = Image(
        product_id=f"S2A_SHARED_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/shared_image.tif",
    )
    db_session.add(image)
    db_session.commit()

    # Each monitoring gets its own scene (same datatake, different AOIs)
    scene1 = Scene(
        datatake_id="test_datatake_shared",
        monitoring_aoi_id=aoi1.id,
        url="s3://bucket/scene_user1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    scene2 = Scene(
        datatake_id="test_datatake_shared",
        monitoring_aoi_id=aoi2.id,
        url="s3://bucket/scene_user2.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    db_session.add(scene1)
    db_session.add(scene2)
    db_session.flush()
    scene_image1 = SceneImage(scene_id=scene1.id, image_id=image.id)
    scene_image2 = SceneImage(scene_id=scene2.id, image_id=image.id)
    db_session.add(scene_image1)
    db_session.add(scene_image2)
    db_session.commit()

    # Verify both scenes exist
    assert scene1.id != scene2.id
    assert scene1.monitoring_aoi_id != scene2.monitoring_aoi_id
    # Both scenes have the same image
    assert scene1.images[0].id == scene2.images[0].id

    # Delete user1 - should only delete their monitoring and scenes
    monitoring1_id = monitoring1.id
    scene1_id = scene1.id
    scene2_id = scene2.id

    db_session.delete(user1)
    db_session.commit()

    # Verify user1's data is deleted
    assert db_session.get(Monitoring, monitoring1_id) is None
    assert db_session.get(Scene, scene1_id) is None

    # Verify user2's data still exists
    assert db_session.get(Scene, scene2_id) is not None
    assert db_session.get(User, user2.id) is not None
    db_session.refresh(user2)
    assert len(user2.monitorings) == 1


def test_query_user_notifications_across_monitorings(db_session: Session) -> None:
    """Test querying all notifications for a user across multiple monitorings.

    This verifies complex queries across the full relationship chain.
    """
    # Create user with multiple monitorings
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
    )
    db_session.add(user)
    db_session.commit()

    # Create two monitorings
    monitoring1 = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="Monitoring 1",
        active=True,
    )
    monitoring2 = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="Monitoring 2",
        active=True,
    )
    db_session.add(monitoring1)
    db_session.add(monitoring2)
    db_session.commit()

    # Create AOIs, images, scenes, interpretations, and notifications
    aoi1 = MonitoringAOI(
        monitoring_id=monitoring1.id, name="AOI 1", geometry=TEST_GEOMETRY
    )
    aoi2 = MonitoringAOI(
        monitoring_id=monitoring2.id, name="AOI 2", geometry=TEST_GEOMETRY_ALT
    )
    db_session.add(aoi1)
    db_session.add(aoi2)
    db_session.commit()

    image1 = Image(
        product_id=f"S2A_IMG1_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/img1.tif",
    )
    image2 = Image(
        product_id=f"S2A_IMG2_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY_ALT,
        url="https://example.com/img2.tif",
    )
    db_session.add(image1)
    db_session.add(image2)
    db_session.commit()

    scene1 = Scene(
        datatake_id="test_datatake_notif_1",
        monitoring_aoi_id=aoi1.id,
        url="s3://bucket/scene1.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
    )
    scene2 = Scene(
        datatake_id="test_datatake_notif_2",
        monitoring_aoi_id=aoi2.id,
        url="s3://bucket/scene2.tif",
        geometry=TEST_GEOMETRY_ALT,
        data_coverage=100.0,
    )
    db_session.add(scene1)
    db_session.add(scene2)
    db_session.flush()
    scene_image1 = SceneImage(scene_id=scene1.id, image_id=image1.id)
    scene_image2 = SceneImage(scene_id=scene2.id, image_id=image2.id)
    db_session.add(scene_image1)
    db_session.add(scene_image2)
    db_session.commit()

    interp1 = Interpretation(
        scene_id=scene1.id,
        model_name="gpt-4o",
        prompt_version="v1.0",
        interpretation_text="Alert 1",
        alert_triggered=True,
    )
    interp2 = Interpretation(
        scene_id=scene2.id,
        model_name="gpt-4o",
        prompt_version="v1.0",
        interpretation_text="Alert 2",
        alert_triggered=True,
    )
    db_session.add(interp1)
    db_session.add(interp2)
    db_session.commit()

    notif1 = Notification(
        scene_id=scene1.id,
        interpretation_id=interp1.id,
        email_delivery_status=DeliveryStatus.SENT,
    )
    notif2 = Notification(
        scene_id=scene2.id,
        interpretation_id=interp2.id,
        email_delivery_status=DeliveryStatus.PENDING,
    )
    db_session.add(notif1)
    db_session.add(notif2)
    db_session.commit()

    # Query all notifications for this user across all monitorings
    # Using a join through the scene relationship chain
    statement = (
        select(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == user.id)
    )
    user_notifications = db_session.exec(statement).all()

    assert len(user_notifications) == 2
    assert notif1 in user_notifications
    assert notif2 in user_notifications

    # Query only sent notifications for this user
    statement_sent = (
        select(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == user.id)
        .where(Notification.email_delivery_status == DeliveryStatus.SENT)
    )
    sent_notifications = db_session.exec(statement_sent).all()

    assert len(sent_notifications) == 1
    assert sent_notifications[0] == notif1


def test_query_unprocessed_scenes_for_active_monitorings(
    db_session: Session,
) -> None:
    """Test querying unprocessed scenes for active monitorings only.

    This tests a common operational query: finding scenes that need processing
    for active monitorings.
    """
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()

    # Create active and inactive monitoring
    active_monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="Active Monitoring",
        active=True,
    )
    inactive_monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="Inactive Monitoring",
        active=False,
    )
    db_session.add(active_monitoring)
    db_session.add(inactive_monitoring)
    db_session.commit()

    # Create AOIs
    active_aoi = MonitoringAOI(
        monitoring_id=active_monitoring.id, name="Active AOI", geometry=TEST_GEOMETRY
    )
    inactive_aoi = MonitoringAOI(
        monitoring_id=inactive_monitoring.id,
        name="Inactive AOI",
        geometry=TEST_GEOMETRY_ALT,
    )
    db_session.add(active_aoi)
    db_session.add(inactive_aoi)
    db_session.commit()

    # Create images
    image1 = Image(
        product_id=f"S2A_ACTIVE_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/active.tif",
    )
    image2 = Image(
        product_id=f"S2A_INACTIVE_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY_ALT,
        url="https://example.com/inactive.tif",
    )
    db_session.add(image1)
    db_session.add(image2)
    db_session.commit()

    # Create scenes - both unprocessed
    active_scene = Scene(
        datatake_id="test_datatake_active",
        monitoring_aoi_id=active_aoi.id,
        url="s3://bucket/active_scene.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=False,
    )
    inactive_scene = Scene(
        datatake_id="test_datatake_inactive",
        monitoring_aoi_id=inactive_aoi.id,
        url="s3://bucket/inactive_scene.tif",
        geometry=TEST_GEOMETRY_ALT,
        data_coverage=100.0,
        processed=False,
    )
    db_session.add(active_scene)
    db_session.add(inactive_scene)
    db_session.flush()
    scene_image1 = SceneImage(scene_id=active_scene.id, image_id=image1.id)
    scene_image2 = SceneImage(scene_id=inactive_scene.id, image_id=image2.id)
    db_session.add(scene_image1)
    db_session.add(scene_image2)
    db_session.commit()

    # Query unprocessed scenes for ACTIVE monitorings only
    statement = (
        select(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Scene.processed == False)
        .where(Monitoring.active == True)
    )
    unprocessed_active_scenes = db_session.exec(statement).all()

    # Should only get the scene from the active monitoring
    assert len(unprocessed_active_scenes) == 1
    assert unprocessed_active_scenes[0] == active_scene
    assert active_scene.monitoring_aoi.monitoring.active


def test_notification_relationship_chain_queryable(db_session: Session) -> None:
    """Test that notifications can be queried through the full relationship chain.

    This verifies: User → Monitoring → AOI → Scene → Interpretation → Notification
    """
    # Create user
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()

    # Create monitoring
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="Test Monitoring",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()

    # Create AOI
    aoi = MonitoringAOI(
        monitoring_id=monitoring.id, name="Test AOI", geometry=TEST_GEOMETRY
    )
    db_session.add(aoi)
    db_session.commit()

    # Create image and scene
    image = Image(
        product_id=f"S2A_TEST_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/test.tif",
    )
    db_session.add(image)
    db_session.commit()

    scene = Scene(
        datatake_id="test_datatake_chain",
        monitoring_aoi_id=aoi.id,
        url="s3://bucket/scene.tif",
        geometry=TEST_GEOMETRY,
        data_coverage=100.0,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=scene.id, image_id=image.id)
    db_session.add(scene_image)
    db_session.commit()

    # Create interpretation
    interpretation = Interpretation(
        scene_id=scene.id,
        model_name="gpt-4o",
        prompt_version="v1.0",
        interpretation_text="Alert detected",
        alert_triggered=True,
        confidence=0.95,
    )
    db_session.add(interpretation)
    db_session.commit()

    # Create notification
    notification = Notification(
        scene_id=scene.id,
        interpretation_id=interpretation.id,
        email_delivery_status=DeliveryStatus.SENT,
        email_sent_at=datetime.now(UTC),
    )
    db_session.add(notification)
    db_session.commit()

    # Query notification through scene relationship chain
    statement = (
        select(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == user.id)
    )
    user_notifications = db_session.exec(statement).all()

    # Verify query works
    assert len(user_notifications) == 1
    assert user_notifications[0].id == notification.id

    # Verify relationships traverse correctly
    retrieved_notification = user_notifications[0]
    assert retrieved_notification.scene.id == scene.id
    assert retrieved_notification.interpretation is not None
    assert retrieved_notification.interpretation.id == interpretation.id
    assert retrieved_notification.scene.monitoring_aoi.id == aoi.id
    assert retrieved_notification.scene.monitoring_aoi.monitoring.id == monitoring.id
    assert (
        retrieved_notification.interpretation.scene.monitoring_aoi.monitoring.user_id
        == user.id
    )
