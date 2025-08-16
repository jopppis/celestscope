# Shared Schemas Module

Data validation schemas and type definitions shared across all services.

## Responsibilities

- Pydantic models for API request/response validation
- JSON schemas for LLM output validation
- Message queue event schemas
- Configuration schemas for services
- TypeScript type generation for frontend

## Key Components

- **API Schemas**: Pydantic models for REST/GraphQL APIs
- **Event Schemas**: Message queue event structure definitions
- **LLM Schemas**: Strict JSON schemas for LLM interpretation output
- **Config Schemas**: Environment and configuration validation
- **Types**: Shared type definitions and enums

## Structure

```
schemas/
├── api/
│   ├── __init__.py
│   ├── user.py         # User-related API schemas
│   ├── monitoring.py   # Monitoring API schemas
│   ├── auth.py         # Authentication schemas
│   └── common.py       # Common API types
├── events/
│   ├── __init__.py
│   ├── image.py        # NEW_IMAGE_AVAILABLE events
│   └── interpretation.py # NEW_IMAGE_INTERPRETED events
├── llm/
│   ├── __init__.py
│   ├── interpretation.py # LLM output schemas
│   └── monitoring.py   # Natural language monitoring schemas
├── config/
│   ├── __init__.py
│   └── services.py     # Service configuration schemas
└── types.py            # Common types and enums
```

## Usage

```python
from src.shared.schemas.api.monitoring import MonitoringCreateRequest
from src.shared.schemas.events.image import NewImageAvailableEvent
from src.shared.schemas.llm.interpretation import InterpretationResult

# Validate API input
monitoring_data = MonitoringCreateRequest(**request_data)

# Create event
event = NewImageAvailableEvent(image_id=123, scene_path="s3://...")

# Validate LLM output
result = InterpretationResult(**llm_response)
```
