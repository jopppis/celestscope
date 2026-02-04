"""Tests for interpretation API routes."""

import uuid
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Scene,
    SceneImage,
    User,
)
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email


def test_read_interpretation_for_scene(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_interpretation: Interpretation,
    test_user: User,
) -> None:
    """Test getting interpretation for a scene."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/interpretation",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(test_interpretation.id)
    assert data["scene_id"] == str(test_scene.id)
    assert data["interpretation_text"] == test_interpretation.interpretation_text
    assert data["alert_triggered"] == test_interpretation.alert_triggered


def test_read_interpretation_for_scene_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test getting interpretation for non-existent scene."""
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{uuid.uuid4()}/interpretation",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Scene not found"


def test_read_interpretation_for_scene_no_interpretation(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting interpretation when none exists."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/interpretation",
        headers=headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "No interpretation found for this scene"


def test_read_interpretation_for_scene_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot access interpretations from other users' scenes."""
    from celestscope_backend.models import MonitoringType
    from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY

    other_user = User(
        email="other_interp@example.com",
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
        product_id="S2A_OTHER_INTERPRETATION",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/other.tif",
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_other_1",
        monitoring_aoi_id=other_aoi.id,
        url="s3://bucket/scenes/other.tif",
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(other_scene)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{other_scene.id}/interpretation",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


def test_read_interpretations_for_monitoring(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
    test_user: User,
) -> None:
    """Test listing interpretations for a monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/interpretations",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1
    assert data["data"][0]["id"] == str(test_interpretation.id)


def test_read_interpretations_for_monitoring_with_alert_filter(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_interpretation: Interpretation,
    test_interpretation_no_alert: Interpretation,
    test_user: User,
) -> None:
    """Test listing interpretations with alert_triggered filter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/interpretations?alert_triggered=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert all(item["alert_triggered"] for item in data["data"])


def test_read_interpretations_for_monitoring_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test listing interpretations for non-existent monitoring."""
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}/interpretations",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_read_interpretations_for_monitoring_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot list interpretations for other users' monitorings."""
    from celestscope_backend.models import MonitoringType

    other_user = User(
        email="other_monitoring_user@example.com",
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

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{other_monitoring.id}/interpretations",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


def test_read_all_interpretations_for_user(
    client: TestClient,
    db_session: Session,
    test_interpretation: Interpretation,
    test_user: User,
) -> None:
    """Test listing all interpretations for user."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/interpretations",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] >= 1
    interpretation_ids = [i["id"] for i in data["data"]]
    assert str(test_interpretation.id) in interpretation_ids


def test_read_all_interpretations_for_user_with_pagination(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
    test_interpretation: Interpretation,
) -> None:
    """Test pagination for interpretations list."""
    r = client.get(
        f"{settings.API_V1_STR}/interpretations?skip=0&limit=1",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert len(data["data"]) <= 1


def test_read_all_interpretations_for_user_with_alert_filter(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
    test_interpretation: Interpretation,
    test_interpretation_no_alert: Interpretation,
) -> None:
    """Test filtering interpretations by alert status."""
    r = client.get(
        f"{settings.API_V1_STR}/interpretations?alert_triggered=false",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    data = r.json()
    for item in data["data"]:
        assert item["alert_triggered"] == False


def test_read_interpretation(
    client: TestClient,
    db_session: Session,
    test_interpretation: Interpretation,
    test_user: User,
) -> None:
    """Test getting a single interpretation."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/interpretations/{test_interpretation.id}",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(test_interpretation.id)
    assert data["interpretation_text"] == test_interpretation.interpretation_text
    assert data["alert_triggered"] == test_interpretation.alert_triggered
    assert data["confidence"] == test_interpretation.confidence


def test_read_interpretation_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test getting a non-existent interpretation."""
    r = client.get(
        f"{settings.API_V1_STR}/interpretations/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Interpretation not found"


def test_read_interpretation_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot access other users' interpretations."""
    from celestscope_backend.models import MonitoringType
    from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY

    other_user = User(
        email="other_user_interpretation@example.com",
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
        product_id="S2A_OTHER_INTERPRETATION_USER",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/other.tif",
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_other_2",
        monitoring_aoi_id=other_aoi.id,
        url="s3://bucket/scenes/other.tif",
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(other_scene)

    other_interpretation = Interpretation(
        scene_id=other_scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Other interpretation",
        alert_triggered=False,
    )
    db_session.add(other_interpretation)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/interpretations/{other_interpretation.id}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403
