# CelestScope Backend Development Guide

Backend for CelestScope platform built with FastAPI, PostgreSQL, and various integrations. Code is in `src/celestscope_backend/`.

## Development Tips

- Add dependencies by calling `uv add package` or `uv add --dev package`.
- Keep timestamps in DB with time zones.
- Do not do excessive composite indexing in the database, we add them as needed.
- NEVER apply migrations without asking.
- Create migrations with alembic revision --autogenerate -m "Description" in repo root. Do not add revision files yourself.

### Local Development

- Run tests with `pytest` or `make backend-test`.
- Run lint with `ruff check` or `make backend-lint`.
- Run type checks with `mypy src/celestscope_backend/` or `make backend-type-check`.
- Create migration from SQLModel models with `alembic revision --autogenerate -m "Description"` in repo root
- Apply migrations with `alembic upgrade head` in repo root
- Undo migrations with `alembic downgrade -1` in repo root
- Take a backup of the database with `docker compose exec db pg_dump -U postgres celestscope > backup.sql`

### Testing Strategy

- Use fixtures in `conftest.py` to populate items like Monitoring, Image, User, Notification, Interpretation and Scenes.
- Single test should run and assert single thing, for reuse utilize pytest parametrization.
- Unit tests for almost everything (coverage >90%).
- Integration tests for service interactions.

## Architecture Overview

- **Tech**: FastAPI with JWT authentication
- **Purpose**: User management, AOI CRUD, monitoring jobs
- **Auth**: Role-based access control (FREE/PRO/ENTERPRISE/ADMIN)
- **Image Fetching**: Background tasks in Scheduler service for polling Sentinel-2 STAC API, downloading & preprocessing imagery
- **Processing**: Cloud masking (SCL), AOI clipping, object storage
- **Scene Interpretation**: LLM Vision API integration for analyzing imagery using natural language monitoring definitions
- **Notification System**: Scaleway email integration with rate limiting and user preferences, Push notifications via PWA
- **Scheduling**: Scheduler services with APScheduler for periodic tasks

## Technology Stack

- **API**: FastAPI
- **Database**: PostgreSQL + PostGIS
- **Migrations**: Alembic
- **Background Tasks**: APScheduler
- **Storage**: Hetzner S3-compatible
- **LLM**: Vision API
- **Email**: SMTP from Scaleway
- **Frontend**: React + Vite
- **Deployment**: Docker Compose

## Security Features

- JWT authentication with secure password requirements
- Rate limiting (5 login attempts/minute)
- CORS, security headers, HTTPS enforcement
- Signed URLs for imagery access
- Audit trail for all user actions
- Role-based permissions
