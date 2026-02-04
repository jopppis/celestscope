"""Tests for AOI API routes."""

import uuid
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from celestscope_backend.core.config import settings
from celestscope_backend.models import Monitoring, MonitoringAOI, User, UserRole
from celestscope_backend.tests.testing_utils.constants import (
    TEST_GEOMETRY,
    TEST_GEOMETRY_ALT,
)
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


def test_create_ai_aoi_free_user_first_aoi_allowed(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a free user can create their first AI AOI."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="AI Monitoring",
        monitoring_type="natural_language",
        monitoring_definition="Test if there are any changes in the area",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "Test AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_ai_aoi_free_user_second_aoi_blocked(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a free user cannot create a second AI AOI."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="AI Monitoring",
        monitoring_type="snow_detection",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    existing_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        name="Existing AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(existing_aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "Second AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 403
    assert "Free tier users are limited to 1 AI monitoring area" in r.json()["detail"]


def test_create_ai_aoi_pro_user_multiple_allowed(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a PRO user can create multiple AI AOIs."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="AI Monitoring",
        monitoring_type="wildfire_detection",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    existing_aoi = MonitoringAOI(
        monitoring_id=monitoring.id,
        name="Existing AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(existing_aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "Second AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_ai_aoi_pro_user_at_limit_blocked(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a PRO user cannot exceed 50 AI AOIs."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="AI Monitoring",
        monitoring_type="wildfire_detection",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    for i in range(50):
        aoi = MonitoringAOI(
            monitoring_id=monitoring.id,
            name=f"AOI {i}",
            geometry=TEST_GEOMETRY,
        )
        db_session.add(aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "AOI 51",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 403
    assert "Pro tier users are limited to 50 AI monitoring areas" in r.json()["detail"]


def test_create_image_only_aoi_free_user_within_limit(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a free user can create image-only AOIs even with existing AI AOI."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    ai_monitoring = Monitoring(
        user_id=user.id,
        name="AI Monitoring",
        monitoring_type="deforestation_detection",
        active=True,
    )
    db_session.add(ai_monitoring)
    db_session.commit()
    db_session.refresh(ai_monitoring)

    existing_ai_aoi = MonitoringAOI(
        monitoring_id=ai_monitoring.id,
        name="Existing AI AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(existing_ai_aoi)
    db_session.commit()

    image_only_monitoring = Monitoring(
        user_id=user.id,
        name="Image Only Monitoring",
        monitoring_type="image_only",
        active=True,
    )
    db_session.add(image_only_monitoring)
    db_session.commit()
    db_session.refresh(image_only_monitoring)

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(image_only_monitoring.id),
        "name": "Image Only AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{image_only_monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_image_only_aoi_free_user_at_limit_blocked(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a free user cannot exceed 10 visual monitoring areas."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="Image Only Monitoring",
        monitoring_type="image_only",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    for i in range(10):
        aoi = MonitoringAOI(
            monitoring_id=monitoring.id,
            name=f"AOI {i}",
            geometry=TEST_GEOMETRY,
        )
        db_session.add(aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "AOI 11",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 403
    assert (
        "Free tier users are limited to 10 visual monitoring areas"
        in r.json()["detail"]
    )


def test_create_image_only_aoi_pro_user_within_limit(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a PRO user can create image-only AOIs within their limit."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="Image Only Monitoring",
        monitoring_type="image_only",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    for i in range(50):
        aoi = MonitoringAOI(
            monitoring_id=monitoring.id,
            name=f"AOI {i}",
            geometry=TEST_GEOMETRY,
        )
        db_session.add(aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "AOI 51",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_image_only_aoi_pro_user_at_limit_blocked(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that a PRO user cannot exceed 100 visual monitoring areas."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.PRO,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="Image Only Monitoring",
        monitoring_type="image_only",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    for i in range(100):
        aoi = MonitoringAOI(
            monitoring_id=monitoring.id,
            name=f"AOI {i}",
            geometry=TEST_GEOMETRY,
        )
        db_session.add(aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "AOI 101",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 403
    assert (
        "Pro tier users are limited to 100 visual monitoring areas"
        in r.json()["detail"]
    )


def test_create_ai_aoi_enterprise_user_unlimited(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that an ENTERPRISE user has no AI AOI limit."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.ENTERPRISE,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="AI Monitoring",
        monitoring_type="wildfire_detection",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    for i in range(100):
        aoi = MonitoringAOI(
            monitoring_id=monitoring.id,
            name=f"AOI {i}",
            geometry=TEST_GEOMETRY,
        )
        db_session.add(aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "AOI 101",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_image_only_aoi_enterprise_user_unlimited(
    client: TestClient,
    db_session: Session,
) -> None:
    """Test that an ENTERPRISE user has no image-only AOI limit."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.ENTERPRISE,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    monitoring = Monitoring(
        user_id=user.id,
        name="Image Only Monitoring",
        monitoring_type="image_only",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)

    for i in range(150):
        aoi = MonitoringAOI(
            monitoring_id=monitoring.id,
            name=f"AOI {i}",
            geometry=TEST_GEOMETRY,
        )
        db_session.add(aoi)
    db_session.commit()

    headers = authentication_token_from_email(
        client=client, email=user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(monitoring.id),
        "name": "AOI 151",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200


def test_create_aoi(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test creating a new AOI for a monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(test_monitoring.id),
        "name": "Test AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 200
    created_aoi = r.json()
    assert created_aoi["monitoring_id"] == str(test_monitoring.id)
    assert created_aoi["geometry"].startswith("POLYGON")
    assert "id" in created_aoi
    assert "created_at" in created_aoi


def test_create_aoi_triggers_current_processing(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that creating an AOI for an active monitoring triggers processing."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(test_monitoring.id),
        "name": "Test AOI Trigger",
        "geometry": TEST_GEOMETRY,
    }

    with patch("celestscope_backend.api.routes.aois.httpx.Client") as mock_client:
        mock_instance = mock_client.return_value.__enter__.return_value
        mock_instance.post.return_value = MagicMock(status_code=200)
        mock_instance.post.return_value.raise_for_status = MagicMock()

        r = client.post(
            f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
            headers=headers,
            json=data,
        )
        assert r.status_code == 200

        mock_instance.post.assert_called_once()
        assert (
            f"{settings.SCHEDULER_URL}/trigger/monitoring/{test_monitoring.id}"
            in mock_instance.post.call_args[0][0]
        )


def test_create_aoi_does_not_trigger_for_inactive_monitoring(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that creating an AOI for an inactive monitoring does not trigger processing."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    # Ensure monitoring is inactive
    test_monitoring.active = False
    db_session.add(test_monitoring)
    db_session.commit()
    db_session.refresh(test_monitoring)

    data = {
        "monitoring_id": str(test_monitoring.id),
        "name": "Test AOI No Trigger",
        "geometry": TEST_GEOMETRY,
    }

    with patch("celestscope_backend.api.routes.aois.httpx.Client") as mock_client:
        mock_instance = mock_client.return_value.__enter__.return_value

        r = client.post(
            f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
            headers=headers,
            json=data,
        )
        assert r.status_code == 200

        mock_instance.post.assert_not_called()


def test_create_aoi_mismatched_monitoring_id(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test that monitoring_id in path must match body."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    different_monitoring_id = uuid.uuid4()
    data = {
        "monitoring_id": str(different_monitoring_id),
        "name": "Test AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 400
    assert (
        r.json()["detail"]
        == "Monitoring ID in path must match monitoring ID in request body"
    )


def test_create_aoi_monitoring_not_found(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test creating AOI for non-existent monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    monitoring_id = uuid.uuid4()
    data = {
        "monitoring_id": str(monitoring_id),
        "name": "Test AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{monitoring_id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_create_aoi_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test creating AOI for another user's monitoring."""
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
        monitoring_type="snow_detection",
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(other_user_monitoring.id),
        "name": "Test AOI",
        "geometry": TEST_GEOMETRY,
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{other_user_monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to add AOI to this monitoring"


def test_create_aoi_invalid_geometry_format(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test creating AOI with invalid WKT geometry."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(test_monitoring.id),
        "name": "Test AOI",
        "geometry": "INVALID WKT",
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 400
    assert "Invalid WKT geometry format" in r.json()["detail"]


def test_create_aoi_not_polygon(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test creating AOI with non-polygon geometry."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(test_monitoring.id),
        "name": "Test AOI",
        "geometry": "POINT (0 0)",
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "Geometry must be a Polygon"


def test_create_aoi_too_large(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test creating AOI with area exceeding limit."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    data = {
        "monitoring_id": str(test_monitoring.id),
        "name": "Test AOI",
        "geometry": "POLYGON ((0 0, 2 0, 2 1, 0 1, 0 0))",
    }
    r = client.post(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
        headers=headers,
        json=data,
    )
    assert r.status_code == 400
    assert "exceeds maximum allowed area" in r.json()["detail"]


def test_read_aois_for_monitoring(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test listing AOIs for a monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    aoi1 = MonitoringAOI(
        monitoring_id=test_monitoring.id, name="AOI 1", geometry=TEST_GEOMETRY
    )
    aoi2 = MonitoringAOI(
        monitoring_id=test_monitoring.id, name="AOI 2", geometry=TEST_GEOMETRY_ALT
    )
    db_session.add(aoi1)
    db_session.add(aoi2)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 2
    assert len(data["data"]) == 2


def test_read_aois_for_monitoring_pagination(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring: Monitoring,
) -> None:
    """Test pagination of AOIs list."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    for i in range(5):
        aoi = MonitoringAOI(
            monitoring_id=test_monitoring.id, name=f"AOI {i}", geometry=TEST_GEOMETRY
        )
        db_session.add(aoi)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/aois?skip=2&limit=2",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 5
    assert len(data["data"]) == 2


def test_read_aois_monitoring_not_found(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test listing AOIs for non-existent monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}/aois",
        headers=headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_read_aois_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test listing AOIs for another user's monitoring."""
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
        monitoring_type="snow_detection",
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{other_user_monitoring.id}/aois",
        headers=headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to access this monitoring"


def test_read_aoi(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test reading a single AOI."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/aois/{test_monitoring_aoi.id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(test_monitoring_aoi.id)
    assert data["geometry"].startswith("POLYGON")


def test_read_aoi_not_found(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test reading non-existent AOI."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/aois/{uuid.uuid4()}",
        headers=headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "AOI not found"


def test_read_aoi_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test reading another user's AOI."""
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
        monitoring_type="snow_detection",
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    other_user_aoi = MonitoringAOI(
        monitoring_id=other_user_monitoring.id,
        name="Other User AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(other_user_aoi)
    db_session.commit()
    db_session.refresh(other_user_aoi)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/aois/{other_user_aoi.id}",
        headers=headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to access this AOI"


def test_update_aoi(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test updating an AOI."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    new_geometry = TEST_GEOMETRY
    update_data = {"geometry": new_geometry}
    r = client.patch(
        f"{settings.API_V1_STR}/aois/{test_monitoring_aoi.id}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 200
    updated = r.json()
    assert updated["geometry"].startswith("POLYGON")

    db_session.refresh(test_monitoring_aoi)
    assert str(test_monitoring_aoi.geometry_shape.wkt) == new_geometry


def test_update_aoi_invalid_geometry(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test updating AOI with invalid geometry."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    update_data = {"geometry": "INVALID WKT"}
    r = client.patch(
        f"{settings.API_V1_STR}/aois/{test_monitoring_aoi.id}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 400
    assert "Invalid WKT geometry format" in r.json()["detail"]


def test_update_aoi_not_found(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test updating non-existent AOI."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    update_data = {"geometry": TEST_GEOMETRY_ALT}
    r = client.patch(
        f"{settings.API_V1_STR}/aois/{uuid.uuid4()}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "AOI not found"


def test_update_aoi_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test updating another user's AOI."""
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
        monitoring_type="snow_detection",
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    other_user_aoi = MonitoringAOI(
        monitoring_id=other_user_monitoring.id,
        name="Other User AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(other_user_aoi)
    db_session.commit()
    db_session.refresh(other_user_aoi)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    new_geometry = TEST_GEOMETRY_ALT
    update_data = {"geometry": new_geometry}
    r = client.patch(
        f"{settings.API_V1_STR}/aois/{other_user_aoi.id}",
        headers=headers,
        json=update_data,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to update this AOI"


def test_delete_aoi(
    client: TestClient,
    db_session: Session,
    test_user: User,
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test deleting an AOI."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    aoi_id = test_monitoring_aoi.id
    r = client.delete(
        f"{settings.API_V1_STR}/aois/{aoi_id}",
        headers=headers,
    )
    assert r.status_code == 200
    assert r.json()["message"] == "AOI deleted successfully"

    result = db_session.exec(
        select(MonitoringAOI).where(MonitoringAOI.id == aoi_id)
    ).first()
    assert result is None


def test_delete_aoi_not_found(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test deleting non-existent AOI."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.delete(
        f"{settings.API_V1_STR}/aois/{uuid.uuid4()}",
        headers=headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "AOI not found"


def test_delete_aoi_forbidden(
    client: TestClient, db_session: Session, test_user: User
) -> None:
    """Test deleting another user's AOI."""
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
        monitoring_type="snow_detection",
        active=True,
    )
    db_session.add(other_user_monitoring)
    db_session.commit()
    db_session.refresh(other_user_monitoring)

    other_user_aoi = MonitoringAOI(
        monitoring_id=other_user_monitoring.id,
        name="Other User AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(other_user_aoi)
    db_session.commit()
    db_session.refresh(other_user_aoi)

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.delete(
        f"{settings.API_V1_STR}/aois/{other_user_aoi.id}",
        headers=headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Not allowed to delete this AOI"
