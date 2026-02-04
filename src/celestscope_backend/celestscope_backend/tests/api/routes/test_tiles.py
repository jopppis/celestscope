"""Tests for tile serving API routes."""

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, Mock, patch

import jwt
from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.api.routes.tiles import (
    TILE_TOKEN_EXPIRE_MINUTES,
    create_tile_token,
    verify_tile_token,
)
from celestscope_backend.core.config import settings
from celestscope_backend.models import (
    Image,
    Monitoring,
    MonitoringAOI,
    Scene,
    SceneImage,
    User,
)
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email


def test_create_tile_token() -> None:
    """Test creating a tile access token."""
    scene_id = uuid.uuid4()
    user_id = uuid.uuid4()

    token = create_tile_token(scene_id, user_id)

    assert isinstance(token, str)
    assert len(token) > 0

    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    assert payload["scene_id"] == str(scene_id)
    assert payload["user_id"] == str(user_id)
    assert payload["type"] == "tile_access"
    assert "exp" in payload


def test_verify_tile_token_valid() -> None:
    """Test verifying a valid tile token."""
    scene_id = uuid.uuid4()
    user_id = uuid.uuid4()

    token = create_tile_token(scene_id, user_id)
    verified_user_id = verify_tile_token(token, scene_id)

    assert verified_user_id == user_id


def test_verify_tile_token_expired() -> None:
    """Test that expired tokens are rejected."""
    scene_id = uuid.uuid4()
    user_id = uuid.uuid4()

    expire = datetime.now(UTC) - timedelta(minutes=1)
    payload = {
        "scene_id": str(scene_id),
        "user_id": str(user_id),
        "exp": expire,
        "type": "tile_access",
    }
    expired_token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

    verified_user_id = verify_tile_token(expired_token, scene_id)
    assert verified_user_id is None


def test_verify_tile_token_wrong_scene() -> None:
    """Test that tokens for different scenes are rejected."""
    scene_id = uuid.uuid4()
    different_scene_id = uuid.uuid4()
    user_id = uuid.uuid4()

    token = create_tile_token(scene_id, user_id)
    verified_user_id = verify_tile_token(token, different_scene_id)

    assert verified_user_id is None


def test_verify_tile_token_wrong_type() -> None:
    """Test that tokens with wrong type are rejected."""
    scene_id = uuid.uuid4()
    user_id = uuid.uuid4()

    expire = datetime.now(UTC) + timedelta(minutes=TILE_TOKEN_EXPIRE_MINUTES)
    payload = {
        "scene_id": str(scene_id),
        "user_id": str(user_id),
        "exp": expire,
        "type": "wrong_type",
    }
    wrong_type_token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

    verified_user_id = verify_tile_token(wrong_type_token, scene_id)
    assert verified_user_id is None


def test_verify_tile_token_invalid_signature() -> None:
    """Test that tokens with invalid signatures are rejected."""
    scene_id = uuid.uuid4()
    user_id = uuid.uuid4()

    expire = datetime.now(UTC) + timedelta(minutes=TILE_TOKEN_EXPIRE_MINUTES)
    payload = {
        "scene_id": str(scene_id),
        "user_id": str(user_id),
        "exp": expire,
        "type": "tile_access",
    }
    invalid_token = jwt.encode(payload, "wrong-secret-key", algorithm="HS256")

    verified_user_id = verify_tile_token(invalid_token, scene_id)
    assert verified_user_id is None


def test_get_tile_token(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting a tile access token for a scene."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/token",
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "token" in data
    assert isinstance(data["token"], str)
    assert len(data["token"]) > 0

    verified_user_id = verify_tile_token(data["token"], test_scene.id)
    assert verified_user_id == test_user.id


def test_get_tile_token_scene_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test getting tile token for non-existent scene."""
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{uuid.uuid4()}/tiles/token",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Scene not found"


def test_get_tile_token_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot get tile tokens for other users' scenes."""
    from celestscope_backend.models import MonitoringType
    from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY

    other_user = User(
        email="other_tile_user@example.com",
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
        product_id="S2A_OTHER_TILE",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/other_tile.tif",
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_tiles_1",
        monitoring_aoi_id=other_aoi.id,
        url="s3://bucket/scenes/other_tile.tif",
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{other_scene.id}/tiles/token",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


@patch("celestscope_backend.api.routes.tiles.mosaic_reader")
@patch("celestscope_backend.api.routes.tiles.planetary_computer")
def test_get_scene_tile(
    mock_pc: Mock,
    mock_mosaic_reader: Mock,
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting a tile from a scene."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    token_response = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/token",
        headers=headers,
    )
    token = token_response.json()["token"]

    mock_pc.sign.return_value = "https://signed-url.example.com"

    mock_tile = MagicMock()
    mock_tile.render.return_value = b"fake-png-data"
    mock_mosaic_reader.return_value = (mock_tile, None)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/500/500.png?token={token}",
    )

    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content == b"fake-png-data"
    assert "Cache-Control" in r.headers

    mock_mosaic_reader.assert_called_once()
    call_args = mock_mosaic_reader.call_args
    assert call_args[0][2] == 500  # x
    assert call_args[0][3] == 500  # y
    assert call_args[0][4] == 10  # z


def test_get_scene_tile_unauthorized(
    client: TestClient,
    test_scene: Scene,
) -> None:
    """Test getting a tile without a valid token."""
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/500/500.png?token=invalid-token",
    )
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid or expired tile token"


def test_get_scene_tile_expired_token(
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting a tile with an expired token."""
    expire = datetime.now(UTC) - timedelta(minutes=1)
    payload = {
        "scene_id": str(test_scene.id),
        "user_id": str(test_user.id),
        "exp": expire,
        "type": "tile_access",
    }
    expired_token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/500/500.png?token={expired_token}",
    )
    assert r.status_code == 401


def test_get_scene_tile_scene_not_found(
    client: TestClient,
    test_user: User,
) -> None:
    """Test getting a tile for non-existent scene."""
    fake_scene_id = uuid.uuid4()
    token = create_tile_token(fake_scene_id, test_user.id)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{fake_scene_id}/tiles/10/500/500.png?token={token}",
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Scene not found"


@patch("celestscope_backend.api.routes.tiles.mosaic_reader")
@patch("celestscope_backend.api.routes.tiles.planetary_computer")
def test_get_scene_tile_read_failure(
    mock_pc: Mock,
    mock_mosaic_reader: Mock,
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting a tile when COG reading fails."""
    token = create_tile_token(test_scene.id, test_user.id)
    mock_pc.sign.return_value = "https://signed-url.example.com"
    mock_mosaic_reader.side_effect = Exception("Failed to read COG")

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/500/500.png?token={token}",
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Tile not found"


def test_get_scene_tilejson(
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting TileJSON metadata for a scene."""
    from celestscope_backend.api.routes.tiles import MAX_ZOOM, MIN_ZOOM

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/tilejson.json",
        headers=headers,
    )

    assert r.status_code == 200
    data = r.json()
    assert data["tilejson"] == "2.2.0"
    assert data["name"] == f"Scene {test_scene.id}"
    assert "tiles" in data
    assert len(data["tiles"]) == 1
    assert f"/scenes/{test_scene.id}/tiles/" in data["tiles"][0]
    assert "token=" in data["tiles"][0]
    assert data["minzoom"] == MIN_ZOOM
    assert data["maxzoom"] == MAX_ZOOM
    assert "bounds" in data
    assert len(data["bounds"]) == 4


def test_get_scene_tilejson_scene_not_found(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test getting TileJSON for non-existent scene."""
    r = client.get(
        f"{settings.API_V1_STR}/scenes/{uuid.uuid4()}/tiles/tilejson.json",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Scene not found"


def test_get_scene_tilejson_forbidden(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db_session: Session,
) -> None:
    """Test that users cannot get TileJSON for other users' scenes."""
    from celestscope_backend.models import MonitoringType
    from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY

    other_user = User(
        email="other_tilejson_user@example.com",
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
        product_id="S2A_OTHER_TILEJSON",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/other_tilejson.tif",
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_tiles_2",
        monitoring_aoi_id=other_aoi.id,
        url="s3://bucket/scenes/other_tilejson.tif",
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{other_scene.id}/tiles/tilejson.json",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 403


@patch("celestscope_backend.api.routes.tiles.unary_union")
def test_get_scene_tilejson_read_failure(
    mock_unary_union: Mock,
    client: TestClient,
    db_session: Session,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test getting TileJSON when geometry processing fails."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )
    mock_unary_union.side_effect = Exception("Failed to compute geometry union")

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/tilejson.json",
        headers=headers,
    )
    assert r.status_code == 500
    assert r.json()["detail"] == "Failed to read satellite image metadata"


def test_admin_can_get_tile_token_for_any_scene(
    client: TestClient,
    db_session: Session,
    superuser_token_headers: dict[str, str],
) -> None:
    """Test that admins can get tile tokens for any scene."""
    from celestscope_backend.models import MonitoringType
    from celestscope_backend.tests.testing_utils.constants import TEST_GEOMETRY

    other_user = User(
        email="admin_test_user@example.com",
        hashed_password="hashed",
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    other_monitoring = Monitoring(
        user_id=other_user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Admin Test Monitoring",
        active=True,
        monitoring_definition="Test",
    )
    db_session.add(other_monitoring)
    db_session.commit()
    db_session.refresh(other_monitoring)

    other_aoi = MonitoringAOI(
        monitoring_id=other_monitoring.id,
        name="Admin Test AOI",
        geometry=TEST_GEOMETRY,
    )
    db_session.add(other_aoi)
    db_session.commit()
    db_session.refresh(other_aoi)

    other_image = Image(
        product_id="S2A_ADMIN_TEST",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/admin_test.tif",
    )
    db_session.add(other_image)
    db_session.commit()
    db_session.refresh(other_image)

    other_scene = Scene(
        datatake_id="test_datatake_tiles_3",
        monitoring_aoi_id=other_aoi.id,
        url="s3://bucket/scenes/admin_test.tif",
    )
    db_session.add(other_scene)
    db_session.flush()
    scene_image = SceneImage(scene_id=other_scene.id, image_id=other_image.id)
    db_session.add(scene_image)
    db_session.commit()

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{other_scene.id}/tiles/token",
        headers=superuser_token_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "token" in data


def test_validate_tile_coordinates_invalid_zoom_too_low(
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that zoom levels below minimum are rejected."""
    token = create_tile_token(test_scene.id, test_user.id)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/-1/0/0.png?token={token}",
    )
    assert r.status_code == 400
    assert "Invalid zoom level" in r.json()["detail"]


def test_validate_tile_coordinates_invalid_zoom_too_high(
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that zoom levels above maximum are rejected."""
    token = create_tile_token(test_scene.id, test_user.id)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/30/0/0.png?token={token}",
    )
    assert r.status_code == 400
    assert "Invalid zoom level" in r.json()["detail"]


def test_validate_tile_coordinates_invalid_x_negative(
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that negative x coordinates are rejected."""
    token = create_tile_token(test_scene.id, test_user.id)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/-1/500.png?token={token}",
    )
    assert r.status_code == 400
    assert "Invalid x coordinate" in r.json()["detail"]


def test_validate_tile_coordinates_invalid_x_too_large(
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that x coordinates exceeding max for zoom are rejected."""
    token = create_tile_token(test_scene.id, test_user.id)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/1024/500.png?token={token}",
    )
    assert r.status_code == 400
    assert "Invalid x coordinate" in r.json()["detail"]


def test_validate_tile_coordinates_invalid_y_negative(
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that negative y coordinates are rejected."""
    token = create_tile_token(test_scene.id, test_user.id)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/500/-1.png?token={token}",
    )
    assert r.status_code == 400
    assert "Invalid y coordinate" in r.json()["detail"]


def test_validate_tile_coordinates_invalid_y_too_large(
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that y coordinates exceeding max for zoom are rejected."""
    token = create_tile_token(test_scene.id, test_user.id)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/10/500/1024.png?token={token}",
    )
    assert r.status_code == 400
    assert "Invalid y coordinate" in r.json()["detail"]


@patch("celestscope_backend.api.routes.tiles.mosaic_reader")
@patch("celestscope_backend.api.routes.tiles.planetary_computer")
def test_validate_tile_coordinates_valid_min_zoom(
    mock_pc: Mock,
    mock_mosaic_reader: Mock,
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that minimum zoom level with valid coordinates works."""
    from celestscope_backend.api.routes.tiles import MIN_ZOOM

    token = create_tile_token(test_scene.id, test_user.id)
    mock_pc.sign.return_value = "https://signed-url.example.com"

    mock_tile = MagicMock()
    mock_tile.render.return_value = b"fake-png-data"
    mock_mosaic_reader.return_value = (mock_tile, None)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/{MIN_ZOOM}/0/0.png?token={token}",
    )
    assert r.status_code == 200


@patch("celestscope_backend.api.routes.tiles.mosaic_reader")
@patch("celestscope_backend.api.routes.tiles.planetary_computer")
def test_validate_tile_coordinates_valid_max_zoom(
    mock_pc: Mock,
    mock_mosaic_reader: Mock,
    client: TestClient,
    test_scene: Scene,
    test_user: User,
) -> None:
    """Test that maximum zoom level with valid coordinates works."""
    from celestscope_backend.api.routes.tiles import MAX_ZOOM

    token = create_tile_token(test_scene.id, test_user.id)
    mock_pc.sign.return_value = "https://signed-url.example.com"

    mock_tile = MagicMock()
    mock_tile.render.return_value = b"fake-png-data"
    mock_mosaic_reader.return_value = (mock_tile, None)

    r = client.get(
        f"{settings.API_V1_STR}/scenes/{test_scene.id}/tiles/{MAX_ZOOM}/0/0.png?token={token}",
    )
    assert r.status_code == 200


def test_sentinel2_mosaic_requires_auth(client: TestClient) -> None:
    """Test that Sentinel-2 mosaic tiles require authentication."""
    r = client.get(f"{settings.API_V1_STR}/sentinel2-mosaic/10/500/500.png")
    assert r.status_code == 401


def test_sentinel2_mosaic_available_requires_auth(client: TestClient) -> None:
    """Test that Sentinel-2 mosaic availability check requires authentication."""
    r = client.get(f"{settings.API_V1_STR}/sentinel2-mosaic/available")
    assert r.status_code == 401


@patch("celestscope_backend.api.routes.tiles.httpx.AsyncClient")
def test_sentinel2_mosaic_with_auth(
    mock_async_client: Mock,
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test that authenticated users can access Sentinel-2 mosaic tiles."""
    from unittest.mock import AsyncMock

    mock_response = Mock()
    mock_response.is_success = True
    mock_response.content = b"fake-png-data"

    mock_client_instance = MagicMock()
    mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
    mock_client_instance.__aexit__ = AsyncMock(return_value=None)
    mock_client_instance.get = AsyncMock(return_value=mock_response)
    mock_async_client.return_value = mock_client_instance

    with patch.object(settings, "SENTINEL_HUB_INSTANCE_ID", "test-instance-id"):
        r = client.get(
            f"{settings.API_V1_STR}/sentinel2-mosaic/10/500/500.png",
            headers=normal_user_token_headers,
        )

    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"


def test_sentinel2_mosaic_available_with_auth(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test that authenticated users can check Sentinel-2 mosaic availability."""
    r = client.get(
        f"{settings.API_V1_STR}/sentinel2-mosaic/available",
        headers=normal_user_token_headers,
    )
    assert r.status_code == 200
    assert "available" in r.json()
