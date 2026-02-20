"""Tests for notification API routes."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.core.config import settings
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
)
from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email


def test_read_all_notifications_for_user(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test listing all notifications for user."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/notifications",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1
    notification_id = data["data"][0]["id"]
    assert notification_id == str(test_notification.id)


def test_read_all_notifications_with_pagination(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_notification_alt: Notification,
    test_user: User,
) -> None:
    """Test pagination works for notifications list."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/notifications?skip=0&limit=1",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert len(data["data"]) == 1
    assert data["count"] == 2


def test_read_all_notifications_filter_by_read(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test filtering notifications by read status."""
    test_notification.read_at = datetime.now(UTC)
    db_session.add(test_notification)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/notifications?read=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert all(item["read_at"] is not None for item in data["data"])

    r = client.get(
        f"{settings.API_V1_STR}/notifications?read=false",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert all(item["read_at"] is None for item in data["data"])


def test_read_all_notifications_filter_by_date(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test filtering notifications by date range."""
    old_date = datetime.now(UTC) - timedelta(days=10)
    test_notification.created_at = old_date
    test_notification.updated_at = old_date
    db_session.add(test_notification)
    db_session.commit()
    db_session.refresh(test_notification)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    start_date = (
        (datetime.now(UTC) - timedelta(days=5)).replace(microsecond=0).isoformat()
    )
    end_date = (
        (datetime.now(UTC) + timedelta(days=1)).replace(microsecond=0).isoformat()
    )

    r = client.get(
        f"{settings.API_V1_STR}/notifications",
        params={"start_date": start_date, "end_date": end_date},
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 0

    start_date = (
        (datetime.now(UTC) - timedelta(days=15)).replace(microsecond=0).isoformat()
    )
    end_date = (
        (datetime.now(UTC) - timedelta(days=5)).replace(microsecond=0).isoformat()
    )

    r = client.get(
        f"{settings.API_V1_STR}/notifications",
        params={"start_date": start_date, "end_date": end_date},
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert data["data"][0]["id"] == str(test_notification.id)
    returned_date = datetime.fromisoformat(data["data"][0]["created_at"])
    assert returned_date == old_date


def _create_secondary_monitoring_notification(
    db_session: Session, test_user: User
) -> tuple[Monitoring, Notification]:
    secondary_monitoring = Monitoring(
        user_id=test_user.id,
        monitoring_type=MonitoringType.IMAGE_ONLY,
        name="Secondary Monitoring",
        active=True,
    )
    db_session.add(secondary_monitoring)
    db_session.commit()
    db_session.refresh(secondary_monitoring)

    secondary_aoi = MonitoringAOI(
        monitoring_id=secondary_monitoring.id,
        name="Secondary AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(secondary_aoi)
    db_session.commit()
    db_session.refresh(secondary_aoi)

    secondary_scene = Scene(
        datatake_id="SECONDARY-DATAKE",
        monitoring_aoi_id=secondary_aoi.id,
        processed=True,
    )
    db_session.add(secondary_scene)
    db_session.commit()
    db_session.refresh(secondary_scene)

    secondary_interpretation = Interpretation(
        scene_id=secondary_scene.id,
        interpretation_text="Secondary interpretation",
        model_name="gpt-4o",
        prompt_version="v1",
        alert_triggered=True,
        is_image_notification=True,
    )
    db_session.add(secondary_interpretation)
    db_session.commit()
    db_session.refresh(secondary_interpretation)

    secondary_notification = Notification(
        scene_id=secondary_scene.id,
        interpretation_id=secondary_interpretation.id,
    )
    db_session.add(secondary_notification)
    db_session.commit()
    db_session.refresh(secondary_notification)

    return secondary_monitoring, secondary_notification


def test_read_all_notifications_filter_by_monitoring_id(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_notification: Notification,
) -> None:
    """Test notifications filtering by monitoring ID."""
    secondary_monitoring, secondary_notification = (
        _create_secondary_monitoring_notification(db_session, test_user)
    )

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring_response = client.get(
        f"{settings.API_V1_STR}/notifications?monitoring_id={secondary_monitoring.id}",
        headers=headers,
    )
    assert monitoring_response.status_code == 200
    monitoring_data = monitoring_response.json()
    assert monitoring_data["count"] == 1
    assert monitoring_data["data"][0]["id"] == str(secondary_notification.id)


def test_read_all_notifications_filter_by_scene_id(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_notification_alt: Notification,
    test_user: User,
) -> None:
    """Test notifications filtering by scene ID."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    response = client.get(
        f"{settings.API_V1_STR}/notifications?scene_id={test_notification.scene_id}",
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    assert data["data"][0]["id"] == str(test_notification.id)


def test_read_all_notifications_filter_by_image_notification_type(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_notification: Notification,
) -> None:
    """Test notifications filtering by image notification type."""
    _, secondary_notification = _create_secondary_monitoring_notification(
        db_session, test_user
    )

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    type_response = client.get(
        f"{settings.API_V1_STR}/notifications?is_image_notification=true&include_relations=true",
        headers=headers,
    )
    assert type_response.status_code == 200
    type_data = type_response.json()
    assert any(
        item["id"] == str(secondary_notification.id) for item in type_data["data"]
    )
    assert all(
        item["interpretation"]["is_image_notification"] is True
        for item in type_data["data"]
        if item["interpretation"] is not None
    )


def test_read_notification(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test getting single notification."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(test_notification.id)
    assert data["interpretation_id"] == str(test_notification.interpretation_id)


def test_read_notification_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test getting non-existent notification."""
    r = client.get(
        f"{settings.API_V1_STR}/notifications/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Notification not found"


def test_read_notification_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot access notifications from other users."""
    other_user = User(
        email="other_notif@example.com",
        hashed_password="hashed",
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_monitoring = Monitoring(
        user_id=other_user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Other Monitoring",
        active=True,
        monitoring_definition="Test",
    )
    db_session.add(other_monitoring)
    db_session.commit()
    db_session.refresh(other_monitoring)

    other_aoi = MonitoringAOI(
        monitoring_id=other_monitoring.id,
        name="Other AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(other_aoi)
    db_session.commit()
    db_session.refresh(other_aoi)

    other_image = Image(
        product_id="test_product_other",
        acquisition_datetime=datetime.now(UTC),
        cloud_cover=10.0,
        snow_cover=0.0,
        geometry=TEST_GEOMETRY,
        url="https://example.com/image_other.tif",
        downloaded=True,
        processed=True,
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_notif_other",
        monitoring_aoi_id=other_aoi.id,
        file_path="/path/to/scene_other.tif",
        processed=True,
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(other_scene)

    other_interpretation = Interpretation(
        scene_id=other_scene.id,
        interpretation_text="Other interpretation",
        model_name="gpt-4o",
        prompt_version="v1",
        alert_triggered=True,
    )
    db_session.add(other_interpretation)
    db_session.commit()
    db_session.refresh(other_interpretation)

    other_notification = Notification(
        scene_id=other_scene.id,
        interpretation_id=other_interpretation.id,
    )
    db_session.add(other_notification)
    db_session.commit()
    db_session.refresh(other_notification)

    r = client.get(
        f"{settings.API_V1_STR}/notifications/{other_notification.id}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to access this notification"


def test_read_notifications_for_monitoring(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_monitoring: Monitoring,
    test_user: User,
) -> None:
    """Test listing notifications for monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/notifications",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1


def test_read_notifications_for_monitoring_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test listing notifications for non-existent monitoring."""
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}/notifications",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_mark_notification_as_read(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test marking notification as read."""
    assert test_notification.read_at is None

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.patch(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}/read",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["read_at"] is not None

    db_session.refresh(test_notification)
    assert test_notification.read_at is not None


def test_mark_notification_as_read_idempotent(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test marking notification as read is idempotent."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r1 = client.patch(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}/read",
        headers=headers,
    )
    assert r1.status_code == 200
    first_read_at = r1.json()["read_at"]

    r2 = client.patch(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}/read",
        headers=headers,
    )
    assert r2.status_code == 200
    assert r2.json()["read_at"] == first_read_at


def test_mark_notification_as_read_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test marking non-existent notification as read."""
    r = client.patch(
        f"{settings.API_V1_STR}/notifications/{uuid.uuid4()}/read",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Notification not found"


def test_mark_all_notifications_as_read(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_notification_alt: Notification,
    test_user: User,
) -> None:
    """Test marking all notifications as read."""
    assert test_notification.read_at is None
    assert test_notification_alt.read_at is None

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.patch(
        f"{settings.API_V1_STR}/notifications/mark-all-read",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "Marked" in data["message"]
    assert "notifications as read" in data["message"]

    db_session.refresh(test_notification)
    db_session.refresh(test_notification_alt)
    assert test_notification.read_at is not None
    assert test_notification_alt.read_at is not None


def test_mark_notification_as_unread(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test marking notification as unread."""
    test_notification.read_at = datetime.now(UTC)
    db_session.add(test_notification)
    db_session.commit()
    db_session.refresh(test_notification)
    assert test_notification.read_at is not None

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.patch(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}/unread",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["read_at"] is None

    db_session.refresh(test_notification)
    assert test_notification.read_at is None


def test_mark_notification_as_unread_idempotent(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test marking notification as unread is idempotent."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r1 = client.patch(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}/unread",
        headers=headers,
    )
    assert r1.status_code == 200
    assert r1.json()["read_at"] is None

    r2 = client.patch(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}/unread",
        headers=headers,
    )
    assert r2.status_code == 200
    assert r2.json()["read_at"] is None


def test_mark_notification_as_unread_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test marking non-existent notification as unread."""
    r = client.patch(
        f"{settings.API_V1_STR}/notifications/{uuid.uuid4()}/unread",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Notification not found"


def test_mark_notification_as_unread_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot mark notifications from other users as unread."""
    other_user = User(
        email="other_unread@example.com",
        hashed_password="hashed",
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_monitoring = Monitoring(
        user_id=other_user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Other Monitoring",
        active=True,
        monitoring_definition="Test",
    )
    db_session.add(other_monitoring)
    db_session.commit()
    db_session.refresh(other_monitoring)

    other_aoi = MonitoringAOI(
        monitoring_id=other_monitoring.id,
        name="Other AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(other_aoi)
    db_session.commit()
    db_session.refresh(other_aoi)

    other_image = Image(
        product_id="test_product_unread",
        acquisition_datetime=datetime.now(UTC),
        cloud_cover=10.0,
        snow_cover=0.0,
        geometry=TEST_GEOMETRY,
        url="https://example.com/image_unread.tif",
        downloaded=True,
        processed=True,
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_notif_unread",
        monitoring_aoi_id=other_aoi.id,
        file_path="/path/to/scene_unread.tif",
        processed=True,
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(other_scene)

    other_interpretation = Interpretation(
        scene_id=other_scene.id,
        interpretation_text="Other interpretation",
        model_name="gpt-4o",
        prompt_version="v1",
        alert_triggered=True,
    )
    db_session.add(other_interpretation)
    db_session.commit()
    db_session.refresh(other_interpretation)

    other_notification = Notification(
        scene_id=other_scene.id,
        interpretation_id=other_interpretation.id,
        read_at=datetime.now(UTC),
    )
    db_session.add(other_notification)
    db_session.commit()
    db_session.refresh(other_notification)

    r = client.patch(
        f"{settings.API_V1_STR}/notifications/{other_notification.id}/unread",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to access this notification"


def test_delete_notification(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_user: User,
) -> None:
    """Test deleting notification."""
    notification_id = test_notification.id
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.delete(
        f"{settings.API_V1_STR}/notifications/{notification_id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["message"] == "Notification deleted successfully"

    deleted_notification = db_session.get(Notification, notification_id)
    assert deleted_notification is None


def test_delete_notification_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test deleting non-existent notification."""
    r = client.delete(
        f"{settings.API_V1_STR}/notifications/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Notification not found"


def test_delete_notification_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot delete notifications from other users."""
    other_user = User(
        email="other_delete@example.com",
        hashed_password="hashed",
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_monitoring = Monitoring(
        user_id=other_user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Other Monitoring",
        active=True,
        monitoring_definition="Test",
    )
    db_session.add(other_monitoring)
    db_session.commit()
    db_session.refresh(other_monitoring)

    other_aoi = MonitoringAOI(
        monitoring_id=other_monitoring.id,
        name="Other AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(other_aoi)
    db_session.commit()
    db_session.refresh(other_aoi)

    other_image = Image(
        product_id="test_product_del",
        acquisition_datetime=datetime.now(UTC),
        cloud_cover=10.0,
        snow_cover=0.0,
        geometry=TEST_GEOMETRY,
        url="https://example.com/image_del.tif",
        downloaded=True,
        processed=True,
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_notif_del",
        monitoring_aoi_id=other_aoi.id,
        file_path="/path/to/scene_del.tif",
        processed=True,
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(other_scene)

    other_interpretation = Interpretation(
        scene_id=other_scene.id,
        interpretation_text="Other interpretation",
        model_name="gpt-4o",
        prompt_version="v1",
        alert_triggered=True,
    )
    db_session.add(other_interpretation)
    db_session.commit()
    db_session.refresh(other_interpretation)

    other_notification = Notification(
        scene_id=other_scene.id,
        interpretation_id=other_interpretation.id,
    )
    db_session.add(other_notification)
    db_session.commit()
    db_session.refresh(other_notification)

    r = client.delete(
        f"{settings.API_V1_STR}/notifications/{other_notification.id}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to delete this notification"


def test_bulk_delete_notifications_invalid_days(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test bulk delete with invalid days parameter."""
    r = client.delete(
        f"{settings.API_V1_STR}/notifications/bulk-delete?older_than_days=-2",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 422


def test_read_all_notifications_with_relations(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_interpretation: Interpretation,
    test_user: User,
) -> None:
    """Test listing all notifications with include_relations parameter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/notifications?include_relations=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1
    notification_data = data["data"][0]
    assert notification_data["id"] == str(test_notification.id)
    assert "interpretation" in notification_data
    assert notification_data["interpretation"] is not None
    assert notification_data["interpretation"]["id"] == str(test_interpretation.id)
    assert (
        notification_data["interpretation"]["interpretation_text"]
        == test_interpretation.interpretation_text
    )


def test_read_notification_with_relations(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_interpretation: Interpretation,
    test_user: User,
) -> None:
    """Test getting single notification with include_relations parameter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/notifications/{test_notification.id}?include_relations=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(test_notification.id)
    assert "interpretation" in data
    assert data["interpretation"] is not None
    assert data["interpretation"]["id"] == str(test_interpretation.id)
    assert (
        data["interpretation"]["interpretation_text"]
        == test_interpretation.interpretation_text
    )


def test_read_notifications_for_monitoring_with_relations(
    client: TestClient,
    db_session: Session,
    test_notification: Notification,
    test_interpretation: Interpretation,
    test_monitoring: Monitoring,
    test_user: User,
) -> None:
    """Test listing notifications for monitoring with include_relations parameter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/notifications?include_relations=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1
    notification_data = data["data"][0]
    assert notification_data["id"] == str(test_notification.id)
    assert "interpretation" in notification_data
    assert notification_data["interpretation"] is not None
    assert notification_data["interpretation"]["id"] == str(test_interpretation.id)
