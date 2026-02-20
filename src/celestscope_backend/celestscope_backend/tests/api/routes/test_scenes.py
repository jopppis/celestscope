"""Tests for scene API routes."""

import uuid
from datetime import UTC, datetime
from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.api.deps import get_storage_service
from celestscope_backend.core.config import settings
from celestscope_backend.main import app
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


def test_read_scenes_for_monitoring(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test listing scenes for a monitoring."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/scenes",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1
    assert data["data"][0]["id"] == str(test_scene.id)


def test_read_scenes_for_monitoring_with_filters(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_scene: Scene,
    test_image_alt,
    test_monitoring_aoi: MonitoringAOI,
    test_user: User,
) -> None:
    """Test processed filter returns only processed scenes."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    scene_processed = Scene(
        datatake_id="test_datatake_processed",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/scene_processed.tif",
        processed=True,
    )
    another_processed_scene = Scene(
        datatake_id="test_datatake_processed_extra",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/scene_processed_extra.tif",
        processed=True,
    )
    db_session.add(scene_processed)
    db_session.add(another_processed_scene)
    db_session.flush()
    first_scene_image = SceneImage(
        scene_id=scene_processed.id, image_id=test_image_alt.id
    )
    second_scene_image = SceneImage(
        scene_id=another_processed_scene.id, image_id=test_image_alt.id
    )
    db_session.add(first_scene_image)
    db_session.add(second_scene_image)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/scenes?processed=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 2
    assert all(scene["processed"] is True for scene in data["data"])
    assert {scene["datatake_id"] for scene in data["data"]} == {
        "test_datatake_processed",
        "test_datatake_processed_extra",
    }


def _create_scene_variants_for_monitoring(
    db_session: Session, test_monitoring_aoi: MonitoringAOI
) -> None:
    skipped_scene = Scene(
        datatake_id="SKIPPED-DATAKE",
        monitoring_aoi_id=test_monitoring_aoi.id,
        cloud_cover=80.0,
        skipped=True,
        processed=False,
    )
    clear_scene = Scene(
        datatake_id="CLEAR-DATAKE",
        monitoring_aoi_id=test_monitoring_aoi.id,
        cloud_cover=5.0,
        skipped=False,
        processed=True,
    )
    db_session.add(skipped_scene)
    db_session.add(clear_scene)
    db_session.commit()


def test_read_scenes_for_monitoring_with_skipped_filter(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    test_user: User,
) -> None:
    """Test monitoring scenes skipped filter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    _create_scene_variants_for_monitoring(db_session, test_monitoring_aoi)

    skipped_response = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/scenes?skipped=true",
        headers=headers,
    )
    assert skipped_response.status_code == 200
    skipped_data = skipped_response.json()
    assert skipped_data["count"] == 1
    assert skipped_data["data"][0]["datatake_id"] == "SKIPPED-DATAKE"


def test_read_scenes_for_monitoring_with_search_filter(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    test_user: User,
) -> None:
    """Test monitoring scenes search filter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    _create_scene_variants_for_monitoring(db_session, test_monitoring_aoi)

    search_response = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/scenes?search=clear-datake",
        headers=headers,
    )
    assert search_response.status_code == 200
    search_data = search_response.json()
    assert search_data["count"] == 1
    assert search_data["data"][0]["datatake_id"] == "CLEAR-DATAKE"


def test_read_scenes_for_monitoring_with_cloud_cover_sort(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_monitoring_aoi: MonitoringAOI,
    test_user: User,
) -> None:
    """Test monitoring scenes cloud cover sort order."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    _create_scene_variants_for_monitoring(db_session, test_monitoring_aoi)

    sort_response = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/scenes?sort_by=cloud_cover&sort_order=asc",
        headers=headers,
    )
    assert sort_response.status_code == 200
    sort_data = sort_response.json()
    assert len(sort_data["data"]) >= 2
    first_cover = sort_data["data"][0]["cloud_cover"]
    second_cover = sort_data["data"][1]["cloud_cover"]
    assert first_cover < second_cover


def test_read_scenes_for_monitoring_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test listing scenes for non-existent monitoring."""
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{uuid.uuid4()}/scenes",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Monitoring not found"


def test_read_scenes_for_monitoring_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
    test_user: User,
) -> None:
    """Test that users cannot list scenes for other users' monitorings."""
    from celestscope_backend.models import MonitoringType

    other_user = User(
        email="other@example.com",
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
        f"{settings.API_V1_STR}/monitorings/{other_monitoring.id}/scenes",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


def test_read_all_scenes_for_user(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test listing all scenes for user's monitorings."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/scenes",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] >= 1
    scene_ids = [s["id"] for s in data["data"]]
    assert str(test_scene.id) in scene_ids


def test_read_all_scenes_for_user_with_pagination(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
    test_scene: Scene,
) -> None:
    """Test pagination for scenes list."""
    r = client.get(
        f"{settings.API_V1_STR}/scenes?skip=0&limit=1",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert len(data["data"]) <= 1


def test_read_scene(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting a single scene with signed URL."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    mock_storage_service = Mock()
    mock_storage_service.try_generate_signed_scene_url.return_value = (
        "https://signed-url.example.com"
    )
    mock_storage_service.try_generate_signed_scene_thumbnail_url.return_value = None

    app.dependency_overrides[get_storage_service] = lambda: mock_storage_service
    try:
        r = client.get(
            f"{settings.API_V1_STR}/scenes/{test_scene.id}",
            headers=headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == str(test_scene.id)
        assert data["signed_url"] == "https://signed-url.example.com"
    finally:
        app.dependency_overrides = {}


def test_read_scene_without_signed_url(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting a single scene without signed URL."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}?include_signed_url=false",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(test_scene.id)
    assert "signed_url" in data
    assert data["signed_url"] is None


def test_read_scene_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test getting a non-existent scene."""
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Scene not found"


def test_read_scene_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot access scenes from other users' monitorings."""
    from celestscope_backend.models import MonitoringType
    from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY

    other_user = User(
        email="other_scene_user@example.com",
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
        product_id="S2A_OTHER_FORBIDDEN",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/other.tif",
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_forbidden",
        monitoring_aoi_id=other_aoi.id,
        url="s3://bucket/scenes/other.tif",
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{other_scene.id}",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


def test_read_scenes_for_aoi(
    client: TestClient,
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test listing scenes for a specific AOI."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/aois/{test_monitoring_aoi.id}/scenes",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1
    assert data["data"][0]["id"] == str(test_scene.id)


def test_read_scenes_for_aoi_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test listing scenes for non-existent AOI."""
    r = client.get(
        f"{settings.API_V1_STR}/aois/{uuid.uuid4()}/scenes",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "AOI not found"


def test_read_scenes_for_aoi_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot list scenes for other users' AOIs."""
    from celestscope_backend.models import MonitoringType
    from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY

    other_user = User(
        email="other_aoi_user@example.com",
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

    r = client.get(
        f"{settings.API_V1_STR}/aois/{other_aoi.id}/scenes",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


def test_read_scenes_for_monitoring_with_relations(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_scene: Scene,
    test_interpretation: "Interpretation",
    test_user: User,
) -> None:
    """Test listing scenes with include_relations parameter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/scenes?include_relations=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert len(data["data"]) == 1
    scene_data = data["data"][0]
    assert scene_data["id"] == str(test_scene.id)
    assert "interpretation" in scene_data
    assert scene_data["interpretation"] is not None
    assert scene_data["interpretation"]["id"] == str(test_interpretation.id)
    assert (
        scene_data["interpretation"]["interpretation_text"]
        == test_interpretation.interpretation_text
    )
    assert "images" in scene_data
    assert scene_data["images"] is not None
    assert len(scene_data["images"]) == 1
    assert "monitoring_aoi" in scene_data
    assert scene_data["monitoring_aoi"] is not None


def test_read_scenes_for_monitoring_with_relations_and_signed_url(
    client: TestClient,
    db_session: Session,
    test_monitoring: Monitoring,
    test_scene: Scene,
    test_interpretation: "Interpretation",
    test_user: User,
) -> None:
    """Test listing scenes with both include_relations and include_signed_url."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    mock_storage_service = Mock()
    mock_storage_service.try_generate_signed_scene_url.return_value = (
        "https://signed-url.example.com"
    )
    mock_storage_service.try_generate_signed_scene_thumbnail_url.return_value = None

    app.dependency_overrides[get_storage_service] = lambda: mock_storage_service
    try:
        r = client.get(
            f"{settings.API_V1_STR}/monitorings/{test_monitoring.id}/scenes?include_relations=true&include_signed_url=true",
            headers=headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["count"] == 1
        scene_data = data["data"][0]
        assert scene_data["id"] == str(test_scene.id)
        assert scene_data["signed_url"] == "https://signed-url.example.com"
        assert "interpretation" in scene_data
        assert scene_data["interpretation"] is not None
    finally:
        app.dependency_overrides = {}


def test_read_all_scenes_with_relations(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_interpretation: "Interpretation",
    test_user: User,
) -> None:
    """Test listing all scenes for user with include_relations parameter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/scenes?include_relations=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] >= 1
    scene_ids = [s["id"] for s in data["data"]]
    assert str(test_scene.id) in scene_ids
    scene_data = next(s for s in data["data"] if s["id"] == str(test_scene.id))
    assert "interpretation" in scene_data
    assert scene_data["interpretation"] is not None
    assert scene_data["interpretation"]["id"] == str(test_interpretation.id)


def test_read_scene_with_relations(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_interpretation: "Interpretation",
    test_user: User,
) -> None:
    """Test getting a single scene with include_relations parameter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    mock_storage_service = Mock()
    mock_storage_service.try_generate_signed_scene_url.return_value = (
        "https://signed-url.example.com"
    )
    mock_storage_service.try_generate_signed_scene_thumbnail_url.return_value = None

    app.dependency_overrides[get_storage_service] = lambda: mock_storage_service
    try:
        r = client.get(
            f"{settings.API_V1_STR}/scenes/{test_scene.id}?include_relations=true",
            headers=headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == str(test_scene.id)
        assert data["signed_url"] == "https://signed-url.example.com"
        assert "interpretation" in data
        assert data["interpretation"] is not None
        assert data["interpretation"]["id"] == str(test_interpretation.id)
        assert "images" in data
        assert data["images"] is not None
        assert len(data["images"]) == 1
        assert "monitoring_aoi" in data
        assert data["monitoring_aoi"] is not None
    finally:
        app.dependency_overrides = {}


def test_read_scenes_for_aoi_with_relations(
    client: TestClient,
    db_session: Session,
    test_monitoring_aoi: MonitoringAOI,
    test_scene: Scene,
    test_interpretation: "Interpretation",
    test_user: User,
) -> None:
    """Test listing scenes for AOI with include_relations parameter."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/aois/{test_monitoring_aoi.id}/scenes?include_relations=true",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    scene_data = data["data"][0]
    assert scene_data["id"] == str(test_scene.id)
    assert "interpretation" in scene_data
    assert scene_data["interpretation"] is not None
    assert scene_data["interpretation"]["id"] == str(test_interpretation.id)
