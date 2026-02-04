"""Tests for logging configuration and utilities using structlog."""

import logging
from unittest.mock import MagicMock, patch

from celestscope_backend.core.logging import (
    HealthCheckFilter,
    add_service_info,
    configure_logging,
    generate_request_id,
    get_log_level,
    get_logger,
)


class TestServiceInfoProcessor:
    """Tests for add_service_info processor."""

    def test_add_service_info_adds_service_name(self) -> None:
        """Test that add_service_info adds service name."""
        event_dict: dict[str, str] = {"event": "test"}
        result = add_service_info(None, "info", event_dict)
        assert "service" in result
        assert result["service"] == "backend"


class TestHealthCheckFilter:
    """Tests for HealthCheckFilter."""

    def test_filters_health_check_path_via_attribute(self) -> None:
        """Test that health check paths are filtered using path attribute."""
        health_filter = HealthCheckFilter()
        record = logging.LogRecord(
            name="uvicorn.access",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Request",
            args=(),
            exc_info=None,
        )
        # Set the path attribute directly (simulating structured logging)
        record.path = "/api/v1/health/"

        result = health_filter.filter(record)
        assert result == False

    def test_filters_health_check_path_via_message_fallback(self) -> None:
        """Test that health check paths are filtered via message fallback."""
        health_filter = HealthCheckFilter()
        record = logging.LogRecord(
            name="uvicorn.access",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg='GET /api/v1/health/ HTTP/1.1" 200',
            args=(),
            exc_info=None,
        )

        result = health_filter.filter(record)
        assert result == False

    def test_allows_non_health_paths(self) -> None:
        """Test that non-health paths are allowed."""
        health_filter = HealthCheckFilter()
        record = logging.LogRecord(
            name="uvicorn.access",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg='GET /api/v1/users HTTP/1.1" 200',
            args=(),
            exc_info=None,
        )

        result = health_filter.filter(record)
        assert result == True

    def test_allows_non_health_path_via_attribute(self) -> None:
        """Test that non-health paths are allowed via path attribute."""
        health_filter = HealthCheckFilter()
        record = logging.LogRecord(
            name="uvicorn.access",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Request",
            args=(),
            exc_info=None,
        )
        record.path = "/api/v1/users"

        result = health_filter.filter(record)
        assert result == True


class TestGetLogLevel:
    """Tests for get_log_level function."""

    @patch("celestscope_backend.core.logging.settings")
    def test_returns_debug_level(self, mock_settings: MagicMock) -> None:
        """Test that DEBUG level is returned correctly."""
        mock_settings.LOG_LEVEL = "DEBUG"
        assert get_log_level() == logging.DEBUG

    @patch("celestscope_backend.core.logging.settings")
    def test_returns_info_level(self, mock_settings: MagicMock) -> None:
        """Test that INFO level is returned correctly."""
        mock_settings.LOG_LEVEL = "INFO"
        assert get_log_level() == logging.INFO

    @patch("celestscope_backend.core.logging.settings")
    def test_returns_warning_level(self, mock_settings: MagicMock) -> None:
        """Test that WARNING level is returned correctly."""
        mock_settings.LOG_LEVEL = "WARNING"
        assert get_log_level() == logging.WARNING


class TestConfigureLogging:
    """Tests for configure_logging function."""

    def test_configure_logging_sets_handlers(self) -> None:
        """Test that configure_logging sets up handlers correctly."""
        configure_logging()

        root_logger = logging.getLogger()
        assert len(root_logger.handlers) > 0

        uvicorn_logger = logging.getLogger("uvicorn")
        assert len(uvicorn_logger.handlers) > 0

    @patch("celestscope_backend.core.logging.settings")
    def test_configure_logging_respects_log_level(
        self, mock_settings: MagicMock
    ) -> None:
        """Test that configure_logging respects LOG_LEVEL setting."""
        mock_settings.LOG_LEVEL = "DEBUG"
        mock_settings.LOG_FORMAT = "text"
        mock_settings.API_V1_STR = "/api/v1"
        mock_settings.SERVICE_NAME = "backend"

        configure_logging()

        root_logger = logging.getLogger()
        assert root_logger.level == logging.DEBUG


class TestGetLogger:
    """Tests for get_logger function."""

    def test_get_logger_returns_bound_logger(self) -> None:
        """Test that get_logger returns a structlog BoundLogger."""
        configure_logging()
        logger = get_logger("test")
        assert logger is not None

    def test_get_logger_without_name(self) -> None:
        """Test that get_logger works without a name."""
        configure_logging()
        logger = get_logger()
        assert logger is not None


class TestGenerateRequestId:
    """Tests for generate_request_id function."""

    def test_generate_request_id_format(self) -> None:
        """Test that generated request_id has correct format."""
        request_id = generate_request_id()
        assert len(request_id) == 12
        # Should be valid hex chars (subset of UUID, may include hyphen)
        assert all(c in "0123456789abcdef-" for c in request_id)

    def test_generate_request_id_unique(self) -> None:
        """Test that generated request_ids are unique."""
        ids = {generate_request_id() for _ in range(100)}
        assert len(ids) == 100
