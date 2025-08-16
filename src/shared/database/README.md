# Shared Database Module

Database models, migrations, and connection utilities shared across all services.

## Responsibilities

- SQLAlchemy models for all database entities
- Alembic migrations for schema version control
- Database connection and session management
- PostGIS geometry handling utilities
- Database configuration and environment management

## Key Components

- **Models**: SQLAlchemy ORM models for users, monitorings, images, scenes, interpretations, notifications
- **Migrations**: Alembic migration files with PostGIS support
- **Connection**: Database session management and connection pooling
- **Utilities**: Geometry handling, spatial queries, and database helpers

## Structure

```
database/
├── models/
│   ├── __init__.py
│   ├── user.py
│   ├── monitoring.py
│   ├── image.py
│   ├── scene.py
│   ├── interpretation.py
│   └── notification.py
├── migrations/
│   ├── alembic/
│   └── env.py
├── connection.py     # Database session management
├── config.py         # Database configuration
└── utils.py          # Geometry and spatial utilities
```

## Usage

```python
from src.shared.database.models import User, Monitoring
from src.shared.database.connection import get_db_session

# Use in any service
session = get_db_session()
user = session.query(User).filter(User.email == "user@example.com").first()
```
