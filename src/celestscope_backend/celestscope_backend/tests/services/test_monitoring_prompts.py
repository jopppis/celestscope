"""Tests for monitoring prompts module."""

import pytest

from celestscope_backend.models import (
    Monitoring,
    MonitoringType,
    User,
    UserRole,
)
from celestscope_backend.services.monitoring_prompts import (
    PREDEFINED_PROMPTS,
    PrompotGenerationError,
    get_monitoring_prompt,
)
from celestscope_backend.tests.testing_utils.utils import (
    random_email,
    random_lower_string,
)


@pytest.fixture
def user() -> User:
    """Create a test user."""
    return User(
        email=random_email(),
        hashed_password=random_lower_string(),
        role=UserRole.FREE,
    )


def test_natural_language_returns_monitoring_definition(user: User) -> None:
    """Test that Natural Language type returns the monitoring_definition."""
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Test Monitoring",
        active=True,
        monitoring_definition="Detect construction activity in the area",
    )

    result = get_monitoring_prompt(monitoring)
    assert result == monitoring.monitoring_definition


def test_natural_language_without_monitoring_definition_raises_error(
    user: User,
) -> None:
    """Test that Natural Language type without monitoring_definition raises ValueError."""
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.NATURAL_LANGUAGE,
        name="Test Monitoring",
        active=True,
        monitoring_definition=None,
    )
    with pytest.raises(
        PrompotGenerationError,
        match="Natural Language monitoring type requires monitoring_definition",
    ):
        get_monitoring_prompt(monitoring)

    monitoring.monitoring_definition = ""
    with pytest.raises(
        PrompotGenerationError,
        match="Natural Language monitoring type requires monitoring_definition",
    ):
        get_monitoring_prompt(monitoring)


def test_snow_detection_returns_fixed_prompt(user: User) -> None:
    """Test that Snow Detection type returns the predefined prompt."""
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.SNOW_DETECTION,
        name="Test Monitoring",
        active=True,
    )
    result = get_monitoring_prompt(monitoring)
    assert result == PREDEFINED_PROMPTS[MonitoringType.SNOW_DETECTION]
    assert "snow" in result.lower() or "ice" in result.lower()


def test_wildfire_detection_returns_fixed_prompt(user: User) -> None:
    """Test that Wildfire Detection type returns the predefined prompt."""
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.WILDFIRE_DETECTION,
        name="Test Monitoring",
        active=True,
    )
    result = get_monitoring_prompt(monitoring)
    assert result == PREDEFINED_PROMPTS[MonitoringType.WILDFIRE_DETECTION]
    assert "fire" in result.lower() or "smoke" in result.lower()


def test_deforestation_detection_returns_fixed_prompt(user: User) -> None:
    """Test that Deforestation Detection type returns the predefined prompt."""
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.DEFORESTATION_DETECTION,
        name="Test Monitoring",
        active=True,
    )
    result = get_monitoring_prompt(monitoring)
    assert result == PREDEFINED_PROMPTS[MonitoringType.DEFORESTATION_DETECTION]
    assert "forest" in result.lower() or "vegetation" in result.lower()


def test_military_buildup_detection_returns_fixed_prompt(user: User) -> None:
    """Test that Military Buildup Detection type returns the predefined prompt."""
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.MILITARY_BUILDUP_DETECTION,
        name="Test Monitoring",
        active=True,
    )
    result = get_monitoring_prompt(monitoring)
    assert result == PREDEFINED_PROMPTS[MonitoringType.MILITARY_BUILDUP_DETECTION]
    assert "military" in result.lower()


def test_predefined_types_ignore_monitoring_definition(user: User) -> None:
    """Test that predefined types ignore monitoring_definition even if provided."""
    monitoring_definition = "This should be ignored"
    monitoring = Monitoring(
        user_id=user.id,
        monitoring_type=MonitoringType.SNOW_DETECTION,
        name="Test Monitoring",
        active=True,
        monitoring_definition=monitoring_definition,
    )
    result = get_monitoring_prompt(monitoring)
    assert result == PREDEFINED_PROMPTS[MonitoringType.SNOW_DETECTION]
    assert monitoring_definition not in result


def test_all_predefined_types_have_prompts() -> None:
    """Test that all predefined monitoring types have valid prompts."""
    expected_types = [
        MonitoringType.SNOW_DETECTION,
        MonitoringType.WILDFIRE_DETECTION,
        MonitoringType.DEFORESTATION_DETECTION,
        MonitoringType.MILITARY_BUILDUP_DETECTION,
    ]
    for monitoring_type in expected_types:
        assert monitoring_type in PREDEFINED_PROMPTS
        prompt = PREDEFINED_PROMPTS[monitoring_type]
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert prompt.strip() == prompt
