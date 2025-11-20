"""Tests for Anthropic LLM provider."""

from unittest.mock import Mock, patch

import pytest
from pydantic import ValidationError

from skyglass_backend.core.config import settings
from skyglass_backend.services.llm import AnthropicLLMError, AnthropicLLMProvider
from skyglass_backend.services.llm.anthropic_provider import AnalysisResponse


@pytest.fixture
def mock_anthropic_client():
    """Create a mock Anthropic client."""
    with patch(
        "skyglass_backend.services.llm.anthropic_provider.anthropic.Anthropic"
    ) as mock:
        yield mock


@pytest.fixture
def llm_provider():
    """Create an Anthropic LLM provider with a test API key."""
    return AnthropicLLMProvider(api_key="test-api-key")


def test_initialization_with_api_key():
    """Test provider initialization with explicit API key."""
    provider = AnthropicLLMProvider(api_key="test-key")
    assert provider.api_key == "test-key"
    assert provider.model == settings.ANTHROPIC_MODEL
    assert provider.max_tokens == settings.ANTHROPIC_MAX_TOKENS


def test_initialization_without_api_key():
    """Test provider initialization fails without API key."""
    with patch(
        "skyglass_backend.services.llm.anthropic_provider.settings"
    ) as mock_settings:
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

    assert (
        "You are analyzing a satellite image to provide a vital alerting service whenever the MONITORING CONDITION is met."
        in prompt
    )
    assert "The MONITORING CONDITION: Detect snow cover in the image" in prompt
    assert "MONITORING CONDITION" in prompt
    assert "1. interpretation:" in prompt
    assert "2. alert:" in prompt
    assert "3. confidence:" in prompt


def test_build_prompt_with_metadata(llm_provider):
    """Test prompt building with metadata."""
    metadata = {
        "date": "2024-01-15",
        "location": "Helsinki, Finland",
        "cloud_cover": 10.5,
    }
    prompt = llm_provider._build_prompt("Detect deforestation", metadata)

    assert "The MONITORING CONDITION: Detect deforestation" in prompt
    assert "date: 2024-01-15" in prompt
    assert "location: Helsinki, Finland" in prompt
    assert "cloud_cover: 10.5" in prompt


def test_structured_response_parsing():
    """Test that AnalysisResponse model validates correctly."""
    response_dict = {
        "interpretation": "Snow cover detected across 80% of the area",
        "alert": True,
        "confidence": 0.95,
    }
    result = AnalysisResponse(**response_dict)

    assert result.interpretation == "Snow cover detected across 80% of the area"
    assert result.alert is True
    assert result.confidence == 0.95


def test_structured_response_validation():
    """Test that AnalysisResponse model validates confidence bounds."""
    with pytest.raises(ValidationError):
        AnalysisResponse(interpretation="test", alert=True, confidence=1.5)

    with pytest.raises(ValidationError):
        AnalysisResponse(interpretation="test", alert=True, confidence=-0.1)


def test_analyze_image_success(llm_provider, mock_anthropic_client):
    """Test successful image analysis with structured outputs."""
    import json

    mock_message = Mock()
    mock_content = Mock()
    mock_content.text = json.dumps(
        {
            "interpretation": "Clear deforestation detected in northern section",
            "alert": True,
            "confidence": 0.92,
        }
    )
    mock_message.content = [mock_content]

    mock_beta_messages = Mock()
    mock_beta_messages.create.return_value = mock_message

    mock_beta = Mock()
    mock_beta.messages = mock_beta_messages

    mock_client_instance = Mock()
    mock_client_instance.beta = mock_beta
    mock_anthropic_client.return_value = mock_client_instance

    image_data = b"fake-image-data"
    monitoring_def = "Detect deforestation"
    metadata = {"date": "2024-01-15"}

    result = llm_provider.analyze_image(image_data, monitoring_def, metadata)

    assert (
        result.interpretation_text == "Clear deforestation detected in northern section"
    )
    assert result.alert_triggered is True
    assert result.confidence == 0.92
    assert result.model_name == llm_provider.model
    assert result.prompt_version == llm_provider.PROMPT_ID

    mock_beta_messages.create.assert_called_once()
    call_args = mock_beta_messages.create.call_args
    assert call_args.kwargs["model"] == llm_provider.model
    assert call_args.kwargs["max_tokens"] == llm_provider.max_tokens
    assert call_args.kwargs["betas"] == ["structured-outputs-2025-11-13"]
    assert len(call_args.kwargs["messages"]) == 1
    assert len(call_args.kwargs["messages"][0]["content"]) == 2


def test_analyze_image_api_error(llm_provider, mock_anthropic_client):
    """Test handling of Anthropic API errors."""
    import anthropic
    from httpx import Request

    mock_request = Mock(spec=Request)
    api_error = anthropic.APIError("API error", request=mock_request, body=None)

    mock_beta_messages = Mock()
    mock_beta_messages.create.side_effect = api_error

    mock_beta = Mock()
    mock_beta.messages = mock_beta_messages

    mock_client_instance = Mock()
    mock_client_instance.beta = mock_beta
    mock_anthropic_client.return_value = mock_client_instance

    with pytest.raises(AnthropicLLMError, match="Anthropic API error"):
        llm_provider.analyze_image(b"image-data", "Detect snow")


def test_analyze_image_generic_error(llm_provider, mock_anthropic_client):
    """Test handling of generic errors during analysis."""
    mock_beta_messages = Mock()
    mock_beta_messages.create.side_effect = ValueError("Unexpected error")

    mock_beta = Mock()
    mock_beta.messages = mock_beta_messages

    mock_client_instance = Mock()
    mock_client_instance.beta = mock_beta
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
