# Skyglass Backend Development Guide

Backend for Skyglass platform built with FastAPI, PostgreSQL, and various integrations. Code is in `src/skyglass_backend/`.

## Development Workflow

- Add dependencies by calling `uv add package` or `uv add --dev package`
- Keep timestamps in DB with time zones
- Do not do excessive composite indexing in the database, we add them as needed
- NEVER apply migrations without asking

### Local Development

- Run tests with `pytest`
- Run lint with `ruff check`
- Run type checks with `mypy src/skyglass_backend/`
- Create migration from SQLModel models with `alembic revision --autogenerate -m "Description"` in repo root
- Apply migrations with `alembic upgrade head` in repo root
- Undo migrations with `alembic downgrade -1` in repo root
- Take a backup of the database with `docker compose exec db pg_dump -U postgres skyglass > backup.sql`

### Testing Strategy

- Use fixtures in `conftest.py` to populate items like Monitoring, Image, User, Notification, Interpretation and Scenes
- Single test should run and assert single thing, for reuse utilize pytest parametrization
- Unit tests for almost everything (coverage >90%)
- Integration tests for service interactions

## Architecture Overview

- **Tech**: FastAPI with JWT authentication
- **Purpose**: User management, AOI CRUD, monitoring jobs
- **Auth**: Role-based access control (FREE/PRO/ENTERPRISE/ADMIN)
- **Image Fetching**: Background tasks for polling Sentinel-2 STAC API, downloading & preprocessing imagery
- **Processing**: Cloud masking (SCL), AOI clipping, object storage
- **Scene Interpretation**: LLM Vision API integration for analyzing imagery using natural language monitoring definitions
- **Notification System**: Resend email integration with rate limiting and user preferences
- **Scheduling**: APScheduler for periodic image fetching tasks

## Technology Stack

- **API**: FastAPI
- **Database**: PostgreSQL + PostGIS
- **Migrations**: Alembic
- **Background Tasks**: APScheduler
- **Storage**: Hetzner S3-compatible
- **LLM**: Vision API
- **Email**: Resend
- **Frontend**: React + Vite
- **Deployment**: Docker Compose

## Security Features

- JWT authentication with secure password requirements (12+ chars)
- Rate limiting (5 login attempts/minute)
- CORS, security headers, HTTPS enforcement
- Signed URLs for imagery access
- Audit trail for all user actions
- Role-based permissions
