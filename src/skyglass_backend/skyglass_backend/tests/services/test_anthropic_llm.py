"""Tests for Anthropic LLM provider."""

from unittest.mock import Mock, patch

import pytest

from skyglass_backend.services.llm import AnthropicLLMError, AnthropicLLMProvider


@pytest.fixture
def mock_anthropic_client():
    """Create a mock Anthropic client."""
    with patch("skyglass_backend.services.llm.anthropic_provider.anthropic.Anthropic") as mock:
        yield mock


@pytest.fixture
def llm_provider():
    """Create an Anthropic LLM provider with a test API key."""
    return AnthropicLLMProvider(api_key="test-api-key")


def test_initialization_with_api_key():
    """Test provider initialization with explicit API key."""
    provider = AnthropicLLMProvider(api_key="test-key")
    assert provider.api_key == "test-key"
    assert provider.model == AnthropicLLMProvider.DEFAULT_MODEL
    assert provider.max_tokens == AnthropicLLMProvider.DEFAULT_MAX_TOKENS


def test_initialization_without_api_key():
    """Test provider initialization fails without API key."""
    with patch("skyglass_backend.services.llm.anthropic_provider.settings") as mock_settings:
        mock_settings.ANTHROPIC_API_KEY = None
        with pytest.raises(AnthropicLLMError, match="API key not configured"):
            AnthropicLLMProvider()


def test_initialization_with_custom_model():
    """Test provider initialization with custom model."""
    provider = AnthropicLLMProvider(
        api_key="test-key",
        model="claude-3-opus-20240229",
        max_tokens=2048,
    )
    assert provider.model == "claude-3-opus-20240229"
    assert provider.max_tokens == 2048


def test_build_prompt_basic(llm_provider):
    """Test basic prompt building without metadata."""
    prompt = llm_provider._build_prompt("Detect snow cover in the image")

    assert "Monitoring Definition: Detect snow cover in the image" in prompt
    assert "INTERPRETATION:" in prompt
    assert "ALERT:" in prompt
    assert "CONFIDENCE:" in prompt


def test_build_prompt_with_metadata(llm_provider):
    """Test prompt building with metadata."""
    metadata = {
        "date": "2024-01-15",
        "location": "Helsinki, Finland",
        "cloud_cover": 10.5,
    }
    prompt = llm_provider._build_prompt("Detect deforestation", metadata)

    assert "Monitoring Definition: Detect deforestation" in prompt
    assert "date: 2024-01-15" in prompt
    assert "location: Helsinki, Finland" in prompt
    assert "cloud_cover: 10.5" in prompt


def test_parse_response_complete(llm_provider):
    """Test parsing a complete, well-formatted response."""
    response = """INTERPRETATION: Snow cover detected across 80% of the area
ALERT: YES
CONFIDENCE: 0.95"""

    result = llm_provider._parse_response(response)

    assert result["interpretation_text"] == "Snow cover detected across 80% of the area"
    assert result["alert_triggered"] is True
    assert result["confidence"] == 0.95


def test_parse_response_no_alert(llm_provider):
    """Test parsing a response with no alert."""
    response = """INTERPRETATION: No significant changes detected
ALERT: NO
CONFIDENCE: 0.88"""

    result = llm_provider._parse_response(response)

    assert result["interpretation_text"] == "No significant changes detected"
    assert result["alert_triggered"] is False
    assert result["confidence"] == 0.88


def test_parse_response_missing_fields(llm_provider):
    """Test parsing a response with missing fields."""
    response = """INTERPRETATION: Partial data available
ALERT: YES"""

    result = llm_provider._parse_response(response)

    assert result["interpretation_text"] == "Partial data available"
    assert result["alert_triggered"] is True
    assert result["confidence"] is None


def test_parse_response_malformed(llm_provider):
    """Test parsing a malformed response falls back to full text."""
    response = "This is an unstructured response without proper formatting."

    result = llm_provider._parse_response(response)

    assert result["interpretation_text"] == response
    assert result["alert_triggered"] is False
    assert result["confidence"] is None


def test_parse_response_invalid_confidence(llm_provider):
    """Test parsing handles invalid confidence values gracefully."""
    response = """INTERPRETATION: Some interpretation
ALERT: YES
CONFIDENCE: invalid"""

    result = llm_provider._parse_response(response)

    assert result["interpretation_text"] == "Some interpretation"
    assert result["alert_triggered"] is True
    assert result["confidence"] is None


def test_analyze_image_success(llm_provider, mock_anthropic_client):
    """Test successful image analysis."""
    mock_message = Mock()
    mock_content = Mock()
    mock_content.text = """INTERPRETATION: Clear deforestation detected in northern section
ALERT: YES
CONFIDENCE: 0.92"""
    mock_message.content = [mock_content]

    mock_client_instance = Mock()
    mock_client_instance.messages.create.return_value = mock_message
    mock_anthropic_client.return_value = mock_client_instance

    image_data = b"fake-image-data"
    monitoring_def = "Detect deforestation"
    metadata = {"date": "2024-01-15"}

    result = llm_provider.analyze_image(image_data, monitoring_def, metadata)

    assert result.interpretation_text == "Clear deforestation detected in northern section"
    assert result.alert_triggered is True
    assert result.confidence == 0.92
    assert result.model_name == llm_provider.model

    mock_client_instance.messages.create.assert_called_once()
    call_args = mock_client_instance.messages.create.call_args
    assert call_args.kwargs["model"] == llm_provider.model
    assert call_args.kwargs["max_tokens"] == llm_provider.max_tokens
    assert len(call_args.kwargs["messages"]) == 1
    assert len(call_args.kwargs["messages"][0]["content"]) == 2


def test_analyze_image_api_error(llm_provider, mock_anthropic_client):
    """Test handling of Anthropic API errors."""
    import anthropic

    mock_client_instance = Mock()
    mock_client_instance.messages.create.side_effect = anthropic.APIError("API error")
    mock_anthropic_client.return_value = mock_client_instance

    with pytest.raises(AnthropicLLMError, match="Anthropic API error"):
        llm_provider.analyze_image(b"image-data", "Detect snow")


def test_analyze_image_generic_error(llm_provider, mock_anthropic_client):
    """Test handling of generic errors during analysis."""
    mock_client_instance = Mock()
    mock_client_instance.messages.create.side_effect = ValueError("Unexpected error")
    mock_anthropic_client.return_value = mock_client_instance

    with pytest.raises(AnthropicLLMError, match="Failed to analyze image"):
        llm_provider.analyze_image(b"image-data", "Detect snow")


def test_client_property_caching(llm_provider, mock_anthropic_client):
    """Test that client is created once and cached."""
    mock_client_instance = Mock()
    mock_anthropic_client.return_value = mock_client_instance

    client1 = llm_provider.client
    client2 = llm_provider.client

    assert client1 is client2
    mock_anthropic_client.assert_called_once_with(api_key="test-api-key")


def test_prompt_version_constant():
    """Test that PROMPT_VERSION is defined."""
    assert hasattr(AnthropicLLMProvider, "PROMPT_VERSION")
    assert isinstance(AnthropicLLMProvider.PROMPT_VERSION, str)
