"""Pytest configuration and fixtures."""

from collections.abc import Generator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.db import get_engine, init
from celestscope_backend.main import app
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
    EMAIL_TEST_USER,
    TEST_GEOMETRY,
    TEST_GEOMETRY_ALT,
    TEST_GEOMETRY_SHAPE,
)
from celestscope_backend.tests.testing_utils.db_container import postgres
from celestscope_backend.tests.testing_utils.user import authentication_token_from_email
from celestscope_backend.tests.testing_utils.utils import (
    get_superuser_token_headers,
    random_email,
    random_lower_string,
)
from celestscope_backend.utils.email import DeliveryStatus


@pytest.fixture(scope="session", autouse=True)
def _set_anthropic_api_key() -> Generator[None]:
    """Set dummy API key for LLM provider initialization."""
    settings.ANTHROPIC_API_KEY = "test-anthropic-api-key"


@pytest.fixture(scope="session")
def _database_setup() -> Generator[None]:
    """Session-scoped fixture to set up the test database once."""
    postgres.start()

    # Update settings to point to test database
    settings.POSTGRES_SERVER = postgres.get_container_host_ip()
    settings.POSTGRES_PORT = postgres.get_exposed_port(5432)
    settings.POSTGRES_USER = postgres.username
    settings.POSTGRES_PASSWORD = postgres.password
    settings.POSTGRES_DB = postgres.dbname

    # add initial superuser for tests
    settings.FIRST_SUPERUSER = "superuser@celestscope.com"
    settings.FIRST_SUPERUSER_PASSWORD = "secrettestpw"
    settings.SECRET_KEY = "secrettestkey"
    settings.ALTCHA_ENABLED = False  # Disable CAPTCHA for tests

    # Run Alembic migrations to create tables and triggers
    engine = get_engine()
    alembic_cfg = Config(str(Path(__file__).parents[4] / "alembic.ini"))
    alembic_cfg.set_main_option(
        "script_location", str(Path(__file__).parents[1] / "alembic")
    )
    command.upgrade(alembic_cfg, "head")

    # Create initial data (superuser)
    with Session(engine) as session:
        # first clear the users table to clear persistent container
        session.exec(text("TRUNCATE TABLE users CASCADE"))
        init.init_db(session)

    yield

    postgres.stop()


def _clean_tables(existing_session: Session) -> None:
    """Truncate non-user tables.

    This ensures each database test starts with a clean slate,
    preventing test pollution from committed data in other tests.

    Exceptions to deletion are users, alembic_version and spatial_ref_sys.
    """
    result = existing_session.exec(
        text("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
            AND tablename NOT IN ('users', 'alembic_version', 'spatial_ref_sys', 'system_settings')
        """)
    )
    tables = [row[0] for row in result]

    if tables:
        tables_str = ", ".join(tables)
        existing_session.exec(text(f"TRUNCATE TABLE {tables_str} CASCADE"))
        existing_session.commit()


@pytest.fixture
def db_session(_database_setup: None) -> Generator[Session]:
    """Function-scoped fixture that provides a fresh session for each test."""
    engine = get_engine()
    with Session(engine) as session:
        _clean_tables(session)
        yield session
        session.rollback()  # Rollback any uncommitted changes


@pytest.fixture(scope="module")
def client(_database_setup: None) -> Generator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> Generator[None]:
    """Reset rate limiter storage between tests."""
    from celestscope_backend.core.limiter import limiter

    limiter.reset()
    return


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture
def normal_user_token_headers(
    client: TestClient, db_session: Session
) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=EMAIL_TEST_USER, db_session=db_session
    )


@pytest.fixture
def test_user(db_session: Session) -> User:
    """Create a test user."""
    user = User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_monitoring(db_session: Session, test_user: User) -> Monitoring:
    """Create a test monitoring."""
    monitoring = Monitoring(
        user_id=test_user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Test Monitoring",
        active=True,
        monitoring_definition="Check if anybody seems to be cutting the trees in the forest in large volumes",
        max_cloud_cover=20,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)
    return monitoring


@pytest.fixture
def test_monitoring_alt(db_session: Session, test_user: User) -> Monitoring:
    """Create an alternative test monitoring."""
    monitoring = Monitoring(
        user_id=test_user.id,
        monitoring_type=MonitoringType.DEFORESTATION_DETECTION,
        name="Test Monitoring Alt",
        active=True,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)
    return monitoring


@pytest.fixture
def test_inactive_monitoring(db_session: Session, test_user: User) -> Monitoring:
    """Create a test monitoring."""
    monitoring = Monitoring(
        user_id=test_user.id,
        monitoring_type=MonitoringType.MILITARY_BUILDUP_DETECTION,
        name="Inactive Test Monitoring",
        active=False,
    )
    db_session.add(monitoring)
    db_session.commit()
    db_session.refresh(monitoring)
    return monitoring


@pytest.fixture
def test_monitoring_aoi(
    db_session: Session, test_monitoring: Monitoring
) -> MonitoringAOI:
    """Create a test monitoring AOI."""
    monitoring_aoi = MonitoringAOI(
        monitoring_id=test_monitoring.id,
        name="Test AOI",
        geometry=TEST_GEOMETRY_SHAPE.buffer(-0.001).wkt,
    )
    db_session.add(monitoring_aoi)
    db_session.commit()
    db_session.refresh(monitoring_aoi)
    return monitoring_aoi


@pytest.fixture
def test_monitoring_aoi_alt(
    db_session: Session, test_monitoring_alt: Monitoring
) -> MonitoringAOI:
    """Create an alternative test monitoring AOI."""
    monitoring_aoi = MonitoringAOI(
        monitoring_id=test_monitoring_alt.id,
        name="Test AOI Alt",
        geometry=TEST_GEOMETRY_ALT,
    )
    db_session.add(monitoring_aoi)
    db_session.commit()
    db_session.refresh(monitoring_aoi)
    return monitoring_aoi


@pytest.fixture
def test_image(db_session: Session) -> Image:
    """Create a test image."""
    image = Image(
        product_id="S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY,
        url="https://example.com/image.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)
    return image


@pytest.fixture
def test_image_alt(db_session: Session) -> Image:
    """Create an alternative test image."""
    image = Image(
        product_id=f"S2A_TEST_ALT_{random_lower_string()}",
        acquisition_datetime=datetime.now(UTC),
        geometry=TEST_GEOMETRY_ALT,
        url="https://example.com/image_alt.tif",
    )
    db_session.add(image)
    db_session.commit()
    db_session.refresh(image)
    return image


@pytest.fixture
def test_scene(
    db_session: Session, test_image: Image, test_monitoring_aoi: MonitoringAOI
) -> Scene:
    """Create a test scene."""
    scene = Scene(
        datatake_id="test_datatake_123",
        monitoring_aoi_id=test_monitoring_aoi.id,
        url="s3://bucket/scenes/scene_123.tif",
        geometry=TEST_GEOMETRY,
        cloud_cover=15.5,
        data_coverage=95.0,
        processed=False,
    )
    db_session.add(scene)
    db_session.flush()
    # Link image to scene via association table
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)
    return scene


@pytest.fixture
def test_scene_alt(
    db_session: Session, test_image_alt: Image, test_monitoring_aoi_alt: MonitoringAOI
) -> Scene:
    """Create a test scene."""
    scene = Scene(
        datatake_id="test_datatake_alt_456",
        monitoring_aoi_id=test_monitoring_aoi_alt.id,
        url="s3://bucket/scenes/scene_123.tif",
        geometry=TEST_GEOMETRY_ALT,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    # Link image to scene via association table
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image_alt.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)
    return scene


@pytest.fixture
def test_scene_no_alert_interpretation(
    db_session: Session, test_image_alt: Image, test_monitoring_aoi_alt: MonitoringAOI
) -> Scene:
    """Create a test scene."""
    scene = Scene(
        datatake_id="test_datatake_no_alert_789",
        monitoring_aoi_id=test_monitoring_aoi_alt.id,
        url="s3://bucket/scenes/scene_123.tif",
        geometry=TEST_GEOMETRY_ALT,
        processed=True,
    )
    db_session.add(scene)
    db_session.flush()
    # Link image to scene via association table
    scene_image = SceneImage(scene_id=scene.id, image_id=test_image_alt.id)
    db_session.add(scene_image)
    db_session.commit()
    db_session.refresh(scene)
    return scene


@pytest.fixture
def test_interpretation(db_session: Session, test_scene: Scene) -> Interpretation:
    """Create a test interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Significant changes detected.",
        alert_triggered=True,
        confidence=0.95,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)
    return interpretation


@pytest.fixture
def test_interpretation_alt(
    db_session: Session, test_scene_alt: Scene
) -> Interpretation:
    """Create an alternative test interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene_alt.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Significant changes detected (alt).",
        alert_triggered=True,
        confidence=0.95,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)
    return interpretation


@pytest.fixture
def test_interpretation_no_alert(
    db_session: Session, test_scene_no_alert_interpretation: Scene
) -> Interpretation:
    """Create a test interpretation."""
    interpretation = Interpretation(
        scene_id=test_scene_no_alert_interpretation.id,
        model_name="gpt-4y",
        prompt_version="v0.22",
        interpretation_text="Significant changes detected.",
        alert_triggered=False,
        confidence=0.01,
    )
    db_session.add(interpretation)
    db_session.commit()
    db_session.refresh(interpretation)
    return interpretation


@pytest.fixture
def test_notification(
    db_session: Session, test_interpretation: Interpretation
) -> Notification:
    """Create a test notification."""
    notification = Notification(
        scene_id=test_interpretation.scene_id,
        interpretation_id=test_interpretation.id,
    )

    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)
    return notification


@pytest.fixture
def test_notification_alt(
    db_session: Session, test_interpretation_alt: Interpretation
) -> Notification:
    """Create an alternative test notification."""
    notification = Notification(
        scene_id=test_interpretation_alt.scene_id,
        interpretation_id=test_interpretation_alt.id,
        delivery_status=DeliveryStatus.PENDING,
    )

    db_session.add(notification)
    db_session.commit()
    db_session.refresh(notification)
    return notification
