# Shared Utils Module

Common utilities and helper functions used across all services.

## Responsibilities

- Logging configuration and utilities
- Redis message queue client and helpers
- Authentication and JWT utilities
- Geometry and coordinate transformation helpers
- Configuration management utilities
- Error handling and monitoring helpers

## Key Components

- **Logging**: Structured logging setup for all services
- **Message Queue**: Redis client and event publishing/consuming utilities
- **Auth**: JWT token handling and authentication helpers
- **Geometry**: Coordinate transformations and spatial calculations
- **Config**: Environment variable loading and validation
- **Monitoring**: Health checks and metrics collection

## Structure

```
utils/
├── __init__.py
├── logging.py          # Structured logging configuration
├── redis_client.py     # Redis connection and messaging
├── auth.py             # JWT and authentication utilities
├── geometry.py         # Spatial calculations and transformations
├── config.py           # Configuration loading and validation
├── monitoring.py       # Health checks and metrics
├── exceptions.py       # Custom exception classes
└── decorators.py       # Common decorators (retry, cache, etc.)
```

## Usage

```python
from src.shared.utils.logging import get_logger
from src.shared.utils.redis_client import publish_event
from src.shared.utils.auth import verify_jwt_token
from src.shared.utils.geometry import transform_coordinates

# Structured logging
logger = get_logger(__name__)
logger.info("Processing image", extra={"image_id": 123})

# Message queue
await publish_event("NEW_IMAGE_AVAILABLE", {"image_id": 123})

# Authentication
user_id = verify_jwt_token(token)

# Geometry operations
lat_lon = transform_coordinates(x, y, from_srid=3857, to_srid=4326)
```
