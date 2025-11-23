# CLAUDE.md - Skyglass Development Guide

## Project Overview

Skyglass is a satellite-imagery powered monitoring platform that democratizes access to Earth observation insights. Users can define Areas of Interest (AOIs) and get notifications when specified events are detected in satellite imagery.

## Architecture

- **Deployment**: Docker Compose on Hetzner Cloud, local only for now (€17/month)
- **Monolithic Backend**: Single FastAPI service with background tasks for image fetching
- **Database**: PostgreSQL + PostGIS with Alembic migrations

## Development Workflow

### Basic Guidelines

- Do not disable tests if they fail
- Work by completing tasks from `docs/implementation_plan.md` one task at a time
- Mark completed tasks in `docs/implementation_plan.md`
- Add tests for any new functionality
- Keep timestamps in DB with time zones
- Add dependencies by calling `uv add package` or `uv add --dev package`
- Do not do excessive composite indexing in the database, we add them as needed
- Do not leave excessive comments, only extremely important information is permitted
- NEVER apply migrations without asking

### Local Development

- Build docker image with `docker compose build`
- Start services with `docker compose watch`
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
- End-to-end tests for user workflows
- Performance testing under load

## Core Services

### Backend API (`src/skyglass_backend/`)

- **Tech**: FastAPI with JWT authentication
- **Purpose**: User management, AOI CRUD, monitoring jobs
- **Auth**: Role-based access control (FREE/PRO/ENTERPRISE/ADMIN)
- **Image Fetching**: Background tasks for polling Sentinel-2 STAC API, downloading & preprocessing imagery
- **Processing**: Cloud masking (SCL), AOI clipping, object storage
- **Scene Interpretation**: OpenAI Vision API (GPT-4o) integration for analyzing imagery using natural language monitoring definitions
- **Notification System**: Resend email integration with rate limiting and user preferences
- **Scheduling**: APScheduler for periodic image fetching tasks

### Frontend (`src/skyglass_frontend/`)

- **Tech**: React + Vite + React Router
- **Features**: Interactive AOI drawing, monitoring wizard, alert history
- **PWA**: Mobile compatibility planned

## Technology Stack

- **API**: FastAPI
- **Database**: PostgreSQL + PostGIS
- **Migrations**: Alembic
- **Background Tasks**: APScheduler
- **Storage**: Hetzner S3-compatible
- **LLM**: OpenAI API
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

## Key Configuration Files

- `README.md` - Project overview
- `src/skyglass_backend/skyglass_backend/models` - Database models
- `src/skyglass_backend/skyglass_backend/alembic` - Migrations
- `docker-compose.yml` - Service orchestration
- `docker-compose.override.yml` - Local development overrides
- `docker-compose.traefik.yml` - Production and staging with Traefik
- `docs/implementation_plan.md` - Development roadmap
