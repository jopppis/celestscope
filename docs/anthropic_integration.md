# Anthropic Integration

This document describes the Anthropic (Claude Vision) integration for analyzing satellite imagery.

## Overview

The Anthropic integration provides LLM-powered scene interpretation for satellite imagery. It uses Claude's Vision API to analyze images based on natural language monitoring definitions.

## Architecture

The integration follows a provider pattern to allow easy swapping between different LLM services:

- **`LLMProvider` Protocol** - Abstract interface defining the contract for LLM providers (in `services/llm/base.py`)
- **`AnthropicLLMProvider`** - Concrete implementation for Anthropic's Claude Vision API (in `services/llm/anthropic_provider.py`)
- **`ImageAnalysisResult`** - Data class containing analysis results (in `services/llm/base.py`)
- **Jinja2 Template** - Prompt template for scene interpretation (in `services/llm/prompt_template.j2`)

## Configuration

Add your Anthropic API key to `.env`:

```bash
ANTHROPIC_API_KEY=sk-ant-...
```

The key is automatically loaded by the `Settings` class in `core/config.py`.

## Usage

### Basic Usage

```python
from skyglass_backend.services.llm import AnthropicLLMProvider

# Initialize the provider (uses ANTHROPIC_API_KEY from settings)
provider = AnthropicLLMProvider()

# Read image data
with open("scene.jpg", "rb") as f:
    image_data = f.read()

# Define what to monitor for
monitoring_definition = "Detect snow cover in the image"

# Analyze the image
result = provider.analyze_image(
    image_data=image_data,
    monitoring_definition=monitoring_definition,
)

# Check results
print(f"Interpretation: {result.interpretation_text}")
print(f"Alert triggered: {result.alert_triggered}")
print(f"Confidence: {result.confidence}")
print(f"Model used: {result.model_name}")
print(f"Prompt version: {result.prompt_version}")
```

### With Metadata

You can provide additional context about the image:

```python
metadata = {
    "date": "2024-01-15",
    "location": "Helsinki, Finland",
    "cloud_cover": 10.5,
    "tile_id": "35VME",
}

result = provider.analyze_image(
    image_data=image_data,
    monitoring_definition="Detect deforestation or logging activity",
    image_metadata=metadata,
)
```

### Custom Model and Settings

```python
# Use a different Claude model
provider = AnthropicLLMProvider(
    model="claude-3-opus-20240229",
    max_tokens=2048,
)
```

## Response Format

The LLM is prompted to return structured responses in this format:

```
INTERPRETATION: [detailed interpretation]
ALERT: [YES or NO]
CONFIDENCE: [0.0-1.0]
```

The `_parse_response` method extracts these values. If the response doesn't follow this format, it falls back to using the entire response as the interpretation text.

## Error Handling

The provider includes:

- **Retry logic** - 3 attempts with exponential backoff (2-10 seconds)
- **Error wrapping** - All errors are wrapped in `AnthropicLLMError`
- **Logging** - All analysis attempts and errors are logged

```python
from skyglass_backend.services.llm import AnthropicLLMError

try:
    result = provider.analyze_image(image_data, monitoring_definition)
except AnthropicLLMError as e:
    print(f"Analysis failed: {e}")
```

## Supported Image Formats

Claude Vision API supports:
- JPEG
- PNG
- WebP
- GIF (non-animated)

Images are base64-encoded before sending to the API.

## Adding Other LLM Providers

To add support for OpenAI or other providers:

1. Create a new class in `services/llm/` that implements the `LLMProvider` protocol
2. Implement the `analyze_image` method
3. Return an `ImageAnalysisResult` object

Example:

```python
from skyglass_backend.services.llm.base import LLMProvider, ImageAnalysisResult

class OpenAILLMProvider:
    """OpenAI GPT-4 Vision provider."""

    def analyze_image(
        self,
        image_data: bytes,
        monitoring_definition: str,
        image_metadata: dict[str, str | float | None] | None = None,
    ) -> ImageAnalysisResult:
        # Implementation here
        ...
```

## Cost Tracking

The `model_name` field in `ImageAnalysisResult` is stored in the database along with each interpretation, allowing you to track which model was used for cost attribution.

## Prompt Engineering

The prompt is defined in a Jinja2 template (`services/llm/prompt_template.j2`) for easy customization and versioning.

The current prompt version is tracked in `AnthropicLLMProvider.PROMPT_VERSION` (currently "v1"). This is stored in the database to allow for prompt versioning and A/B testing.

To modify the prompt:
1. Update the `prompt_template.j2` file
2. Increment `PROMPT_VERSION` in `AnthropicLLMProvider`
3. The new version will be stored with all new interpretations

## Integration with Scene Interpretation

The Anthropic provider will be used by the Scene Interpretation Service to:

1. Fetch processed scene images from S3
2. Load the monitoring definition
3. Call `analyze_image` with the scene data
4. Store the result in the `interpretations` table
5. Trigger notifications if `alert_triggered` is True

This integration is planned in the next phase of the implementation plan.
