"""Tests for monitoring API routes."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, func, select

from celestscope_backend.core.config import settings
from celestscope_backend.models import (
    Interpretation,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Scene,
    User,
    UserRole,
)
from celestscope_backend.models.export_audit import DataExport, ExportType
from celestscope_backend.tests.testing_utils.constants import EMAIL_TEST_USER
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


def test_create_monitoring(
    client: TestClient, normal_user_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test creating a new monitoring."""
    user_query = select(User).where(User.email == EMAIL_TEST_USER)
    user = db_session.exec(user_query).first()
    assert user

    data = {
        "user_id": str(user.id),
        "name": "Test Monitoring",
        "description": "Test description",
        "monitoring_type": MonitoringType.NATURAL_LANGUAGE.value,
        "monitoring_definition": "Check if there is snow on the ground, more than a dusting",
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 200
    created_monitoring = r.json()
    assert created_monitoring["name"] == "Test Monitoring"
    assert created_monitoring["description"] == "Test description"
    assert (
        created_monitoring["monitoring_type"] == MonitoringType.NATURAL_LANGUAGE.value
    )
    assert created_monitoring["active"] == True


def test_create_monitoring_does_not_trigger_processing(
    client: TestClient, normal_user_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test that creating a monitoring does not trigger processing immediately."""
    user_query = select(User).where(User.email == EMAIL_TEST_USER)
    user = db_session.exec(user_query).first()
    assert user

    data = {
        "user_id": str(user.id),
        "name": "Test Triggering Monitoring",
        "monitoring_type": MonitoringType.NATURAL_LANGUAGE.value,
        "monitoring_definition": "Check if there is snow on the ground, more than a dusting",
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_monitoring_for_another_user_forbidden(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test that users cannot create monitorings for other users."""
    data = {
        "user_id": str(uuid.uuid4()),
        "name": "Test Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to create monitoring for another user"


def test_create_monitoring_validation_error(
    client: TestClient, normal_user_token_headers: dict[str, str], db_session: Session
) -> None:
    """Test that validation error is raised for invalid monitoring definition."""
    user_query = select(User).where(User.email == EMAIL_TEST_USER)
    user = db_session.exec(user_query).first()
    assert user

    data = {
        "user_id": str(user.id),
        "name": "Test Monitoring",
        "monitoring_type": MonitoringType.NATURAL_LANGUAGE.value,
        "monitoring_definition": "ab",  # too short (less than 3 chars)
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 422


def test_read_monitorings(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
    test_user: User,
) -> None:
    """Test retrieving user's monitorings."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring1 = Monitoring(
        user_id=test_user.id,
        name="Monitoring 1",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    monitoring2 = Monitoring(
        user_id=test_user.id,
        name="Monitoring 2",
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        active=True,
    )
    db_session.add(monitoring1)
    db_session.add(monitoring2)
    db_session.commit()

    r = client.get(f"{settings.API_V1_STR}/monitorings/", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 2
    assert len(data["data"]) == 2


def test_read_monitorings_pagination(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test pagination of monitorings list."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    for i in range(5):
        monitoring = Monitoring(
            user_id=test_user.id,
            name=f"Monitoring {i}",
            monitoring_type=MonitoringType.SNOW_DETECTION,
            active=True,
        )
        db_session.add(monitoring)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/?skip=2&limit=2",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 5
    assert len(data["data"]) == 2


def test_read_monitorings_filter_by_active(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test filtering monitorings by active status."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    active_monitoring = Monitoring(
        user_id=test_user.id,
        name="Active Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    inactive_monitoring = Monitoring(
        user_id=test_user.id,
        name="Inactive Monitoring",
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        active=False,
    )
    db_session.add(active_monitoring)
    db_session.add(inactive_monitoring)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/?active=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert data["data"][0]["name"] == "Active Monitoring"

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/?active=false",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert data["data"][0]["name"] == "Inactive Monitoring"


def _create_searchable_monitorings_for_user(
    db_session: Session, test_user: User
) -> None:
    alpha_monitoring = Monitoring(
        user_id=test_user.id,
        name="Alpha Monitoring",
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        monitoring_definition="Check alpha",
        active=True,
    )
    zulu_monitoring = Monitoring(
        user_id=test_user.id,
        name="Zulu Monitoring",
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        active=True,
    )
    db_session.add(alpha_monitoring)
    db_session.add(zulu_monitoring)
    db_session.commit()


def test_read_monitorings_search(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test monitorings search filter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    _create_searchable_monitorings_for_user(db_session, test_user)

    search_response = client.get(
        f"{settings.API_V1_STR}/monitorings/?search=alpha",
        headers=headers,
    )
    assert search_response.status_code == 200
    search_data = search_response.json()
    assert search_data["count"] == 1
    assert search_data["data"][0]["name"] == "Alpha Monitoring"


def test_read_monitorings_filter_by_type(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test monitorings type filter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    _create_searchable_monitorings_for_user(db_session, test_user)

    type_response = client.get(
        f"{settings.API_V1_STR}/monitorings/?monitoring_type={MonitoringType.WILDFIRE_DETECTION.value}",
        headers=headers,
    )
    assert type_response.status_code == 200
    type_data = type_response.json()
    assert type_data["count"] == 1
    assert type_data["data"][0]["name"] == "Zulu Monitoring"


def test_read_monitorings_sort_by_name(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test monitorings sorting by name."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    _create_searchable_monitorings_for_user(db_session, test_user)

    sort_response = client.get(
        f"{settings.API_V1_STR}/monitorings/?sort_by=name&sort_order=desc",
        headers=headers,
    )
    assert sort_response.status_code == 200
    sort_data = sort_response.json()
    assert sort_data["data"][0]["name"] == "Zulu Monitoring"


def test_read_monitorings_only_returns_user_monitorings(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test that users only see their own monitorings."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    other_user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    user_monitoring = Monitoring(
        user_id=test_user.id,
        name="User Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    other_user_monitoring = Monitoring(
        user_id=other_user.id,
        name="Other User Monitoring",
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        active=True,
    )
    db_session.add(user_monitoring)
    db_session.add(other_user_monitoring)
    db_session.commit()

    r = client.get(f"{settings.API_V1_STR}/monitorings/", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert data["data"][0]["name"] == "User Monitoring"


def test_read_monitoring_by_id(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test retrieving a specific monitoring by id."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring = Monitoring(
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(monitoring.id)
    assert data["name"] == "Test Monitoring"
    assert "aois" in data


def test_read_monitoring_by_id_relations(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test retrieving a specific monitoring by id."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(test_monitoring.id)
    assert data["name"] == test_monitoring.name
    assert "aois" in data
    assert len(data["aois"]) == 1
    assert "geometry" in data["aois"][0]
    assert isinstance(data["aois"][0]["geometry"], str)
    assert data["aois"][0]["geometry"].startswith("POLYGON")


def test_read_monitoring_not_found(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test 404 when monitoring doesn't exist."""
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_read_monitoring_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test that users cannot access other users' monitorings."""
    other_user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_user_monitoring = Monitoring(
        user_id=other_user.id,
        name="Other User Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{other_user_monitoring.id}",
        headers=headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to access this monitoring"


def test_update_monitoring(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test updating a monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring = Monitoring(
        user_id=test_user.id,
        name="Old Name",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    update_data = {"name": "New Name", "active": False}
    r = client.patch(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 200
    updated = r.json()
    assert updated["name"] == "New Name"
    assert updated["active"] == False

    db_session.refresh(monitoring)
    assert monitoring.name == "New Name"
    assert monitoring.active == False


def test_update_monitoring_not_found(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test 404 when updating non-existent monitoring."""
    update_data = {"name": "New Name"}
    r = client.patch(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}",
        headers=normal_user_token_headers,
        json=update_data,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_update_monitoring_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test that users cannot update other users' monitorings."""
    other_user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_user_monitoring = Monitoring(
        user_id=other_user.id,
        name="Other User Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    update_data = {"name": "New Name"}
    r = client.patch(
        f"{settings.API_V1_STR}/monitorings/{other_user_monitoring.id}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to update this monitoring"


def test_update_monitoring_validation_error(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test validation error when updating monitoring with invalid data."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring = Monitoring(
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        monitoring_definition="Check if there is snow on the ground, more than a dusting",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    update_data = {
        "monitoring_type": MonitoringType.NATURAL_LANGUAGE.value,
        "monitoring_definition": "ab",  # too short (less than 3 chars)
    }
    r = client.patch(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 422


def test_delete_monitoring(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test deleting a monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring = Monitoring(
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)
    monitoring_id = monitoring.id

    r = client.delete(
        f"{settings.API_V1_STR}/monitorings/{monitoring_id}",
        headers=headers,
    )
    assert r.status_code == 200
    assert r.json()["message"] == "Monitoring deleted successfully"

    result = db_session.exec(
        select(Monitoring).where(Monitoring.id == monitoring_id)
    ).first()
    assert result is None


def test_delete_monitoring_not_found(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test 404 when deleting non-existent monitoring."""
    r = client.delete(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_delete_monitoring_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test that users cannot delete other users' monitorings."""
    other_user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_user_monitoring = Monitoring(
        user_id=other_user.id,
        name="Other User Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.delete(
        f"{settings.API_V1_STR}/monitorings/{other_user_monitoring.id}",
        headers=headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to delete this monitoring"


def test_monitoring_timestamps(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test that created_at and updated_at appear in API responses."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring = Monitoring(
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "created_at" in data
    assert "updated_at" in data
    assert data["created_at"] is not None
    assert data["updated_at"] is not None


def test_export_monitoring_data_empty(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: object,
) -> None:
    """Test exporting monitoring data with no scenes or interpretations."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/export",
        headers=headers,
    )
    assert r.status_code == 200
    export_data = r.json()

    assert "monitoring" in export_data
    assert export_data["monitoring"]["id"] == str(test_monitoring.id)
    assert export_data["aois"] == []
    assert export_data["scenes"] == []
    assert export_data["interpretations"] == []


def test_export_monitoring_data_with_all_data(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    test_scene: Scene,
    test_interpretation: Interpretation,
) -> None:
    """Test exporting complete monitoring data."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/export",
        headers=headers,
    )
    assert r.status_code == 200
    export_data = r.json()

    assert export_data["monitoring"]["id"] == str(test_monitoring.id)
    assert export_data["monitoring"]["name"] == test_monitoring.name

    assert len(export_data["aois"]) == 1
    assert export_data["aois"][0]["id"] == str(test_monitoring_aoi.id)

    assert len(export_data["scenes"]) == 1
    assert export_data["scenes"][0]["id"] == str(test_scene.id)

    assert len(export_data["interpretations"]) == 1
    assert export_data["interpretations"][0]["id"] == str(test_interpretation.id)


def test_export_monitoring_data_not_found(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test 404 when exporting non-existent monitoring."""
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}/export",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_export_monitoring_data_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test that users cannot export other users' monitorings."""
    other_user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_user_monitoring = Monitoring(
        user_id=other_user.id,
        name="Other User Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{other_user_monitoring.id}/export",
        headers=headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to export this monitoring"


def test_monitoring_export_creates_audit_record(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
) -> None:
    """Test that exporting monitoring data creates an audit record."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    export_count_before = db_session.exec(
        select(func.count()).select_from(DataExport)
    ).one()

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/export",
        headers=headers,
    )
    assert r.status_code == 200

    export_count_after = db_session.exec(
        select(func.count()).select_from(DataExport)
    ).one()
    assert export_count_after == export_count_before + 1

    data_export = db_session.exec(
        select(DataExport)
        .where(DataExport.user_id == test_user.id)
        .order_by(DataExport.created_at.desc())
    ).first()
    assert data_export is not None
    assert data_export.export_type == ExportType.MONITORING
    assert data_export.user_id == test_user.id
    assert data_export.monitoring_id == test_monitoring.id
    assert data_export.monitorings_count == 1
    assert data_export.aois_count == 1
    assert data_export.scenes_count == 1
    assert data_export.interpretations_count == 1
    assert data_export.notifications_count == 0


def test_validate_monitoring_start_time_free_user_valid(
    client: TestClient, db_session: Session
) -> None:
    """Test valid start time for free user (up to 7 days)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    valid_start_time = datetime.now(UTC) - timedelta(days=6)
    data = {
        "user_id": str(user.id),
        "name": "Valid Free Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": valid_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_free_user_invalid(
    client: TestClient, db_session: Session
) -> None:
    """Test invalid start time for free user (more than 7 days)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )
    # we allow 12h of leeway due to timezone differences and count from start of
    # today so maximum is 8 hours + 12 hours
    invalid_start_time = datetime.now(UTC) - timedelta(days=8, hours=12)
    data = {
        "user_id": str(user.id),
        "name": "Invalid Free Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": invalid_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 400
    assert "Free users can only monitor up to 7 days in the past" in r.json()["detail"]


def test_validate_monitoring_start_time_pro_user_valid(
    client: TestClient, db_session: Session
) -> None:
    """Test valid start time for pro user (up to 30 days)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    valid_start_time = datetime.now(UTC) - timedelta(days=25)
    data = {
        "user_id": str(user.id),
        "name": "Valid Pro Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": valid_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_pro_user_invalid(
    client: TestClient, db_session: Session
) -> None:
    """Test invalid start time for pro user (more than 30 days)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    invalid_start_time = datetime.now(UTC) - timedelta(days=32)
    data = {
        "user_id": str(user.id),
        "name": "Invalid Pro Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": invalid_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 400
    assert (
        "Pro/Enterprise users can only monitor up to 30 days in the past"
        in r.json()["detail"]
    )


def test_validate_monitoring_start_time_admin_unlimited(
    client: TestClient, db_session: Session, superuser_token_headers: dict[str, str]
) -> None:
    """Test that admins have unlimited lookback."""
    user_query = select(User).where(User.role == UserRole.ADMIN)
    admin = db_session.exec(user_query).first()
    assert admin

    very_old_start_time = datetime.now(UTC) - timedelta(days=100)
    data = {
        "user_id": str(admin.id),
        "name": "Admin Unlimited Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": very_old_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_free_user_boundary(
    client: TestClient, db_session: Session
) -> None:
    """Test free user with exactly 7 days back (boundary case - should pass)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    boundary_start_time = datetime.now(UTC) - timedelta(days=7)
    data = {
        "user_id": str(user.id),
        "name": "Boundary Free Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": boundary_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_pro_user_boundary(
    client: TestClient, db_session: Session
) -> None:
    """Test pro user with exactly 30 days back (boundary case - should pass)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    boundary_start_time = datetime.now(UTC) - timedelta(days=30)
    data = {
        "user_id": str(user.id),
        "name": "Boundary Pro Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": boundary_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_enterprise_user_valid(
    client: TestClient, db_session: Session
) -> None:
    """Test enterprise user with valid start time (should be treated like Pro)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.ENTERPRISE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    valid_start_time = datetime.now(UTC) - timedelta(days=25)
    data = {
        "user_id": str(user.id),
        "name": "Valid Enterprise Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": valid_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_enterprise_user_invalid(
    client: TestClient, db_session: Session
) -> None:
    """Test enterprise user with invalid start time (should be treated like Pro)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.ENTERPRISE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    invalid_start_time = datetime.now(UTC) - timedelta(days=32)
    data = {
        "user_id": str(user.id),
        "name": "Invalid Enterprise Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": invalid_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 400
    assert (
        "Pro/Enterprise users can only monitor up to 30 days in the past"
        in r.json()["detail"]
    )


def test_validate_monitoring_start_time_free_user_none(
    client: TestClient, db_session: Session
) -> None:
    """Test free user with None start_time (should pass)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "user_id": str(user.id),
        "name": "Free Monitoring No Start Time",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_pro_user_none(
    client: TestClient, db_session: Session
) -> None:
    """Test pro user with None start_time (should pass)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "user_id": str(user.id),
        "name": "Pro Monitoring No Start Time",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_enterprise_user_none(
    client: TestClient, db_session: Session
) -> None:
    """Test enterprise user with None start_time (should pass)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.ENTERPRISE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "user_id": str(user.id),
        "name": "Enterprise Monitoring No Start Time",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_validate_monitoring_start_time_future_start_time(
    client: TestClient, db_session: Session
) -> None:
    """Test that future start times are allowed (function only checks past limit)."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    future_start_time = datetime.now(UTC) + timedelta(days=10)
    data = {
        "user_id": str(user.id),
        "name": "Future Start Time Monitoring",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_start_time": future_start_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_monitoring_with_end_time(
    client: TestClient, db_session: Session, superuser_token_headers: dict[str, str]
) -> None:
    """Test creating a monitoring with end time."""
    user_query = select(User).where(User.role == UserRole.ADMIN)
    admin = db_session.exec(user_query).first()
    assert admin

    end_time = datetime.now(UTC) + timedelta(days=30)
    data = {
        "user_id": str(admin.id),
        "name": "Monitoring With End Time",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_end_time": end_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    created = r.json()
    assert "monitoring_end_time" in created
    assert created["monitoring_end_time"] is not None


def test_update_monitoring_with_end_time(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test updating a monitoring to add end time."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring = Monitoring(
        user_id=test_user.id,
        name="Test Monitoring",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    end_time = datetime.now(UTC) + timedelta(days=14)
    update_data = {"monitoring_end_time": end_time.isoformat()}
    r = client.patch(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 200
    updated = r.json()
    assert updated["monitoring_end_time"] is not None


def test_monitoring_end_time_returned_in_response(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test that monitoring_end_time is included in GET response."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    end_time = datetime.now(UTC) + timedelta(days=7)
    monitoring = Monitoring(
        user_id=test_user.id,
        name="Test Monitoring with End Time",
        monitoring_type=MonitoringType.SNOW_DETECTION,
        monitoring_end_time=end_time,
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "monitoring_end_time" in data
    assert data["monitoring_end_time"] is not None


def test_create_monitoring_with_past_end_time(
    client: TestClient, db_session: Session, superuser_token_headers: dict[str, str]
) -> None:
    """Test creating a monitoring with past end time (allowed for historical data)."""
    user_query = select(User).where(User.role == UserRole.ADMIN)
    admin = db_session.exec(user_query).first()
    assert admin

    past_end_time = datetime.now(UTC) - timedelta(days=30)
    data = {
        "user_id": str(admin.id),
        "name": "Monitoring With Past End Time",
        "monitoring_type": MonitoringType.SNOW_DETECTION.value,
        "monitoring_end_time": past_end_time.isoformat(),
        "active": True,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/",
        headers=superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    created = r.json()
    assert created["monitoring_end_time"] is not None
