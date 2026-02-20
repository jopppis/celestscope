# CelestScope Development Guide

## Project Overview

CelestScope is a satellite-imagery powered monitoring platform that operates as an autopilot for global monitoring. Users can define Areas of Interest (AOIs) and get notifications when specified events are detected in satellite imagery.

## Architecture

- **Deployment**: Docker Compose via Github Actions to Hetzner Cloud
- **Monolithic Backend**: Single FastAPI service with background tasks for image fetching
- **Database**: PostgreSQL + PostGIS with Alembic migrations
- **Frontend**: React + TypeScript + Vite

## Development Workflow

### Basic Guidelines

- When working with backend read `docs/agents/backend.md`
- When working with frontend read `docs/agents/frontend.md`
- Do not disable tests if they fail
- Add tests for any new functionality
- Do not leave excessive comments, nor do not remove comments without a good reason
- Run tests and linters before considering a task done. See `docs/agents/backend.md` and `docs/agents/frontend.md` for instructions.
- Instructions to working with db migrations can be found from `docs/agents/backend.md`
- Run dev tools without uv, just use pytest, mypy, alembic etc.
- Do not add imports to functions unless it is necessary

### Testing Strategy

- Unit tests for almost everything (coverage >90%)
- Integration tests for service interactions
- End-to-end tests for user workflows
- Performance testing under load
- Frontend has no tests yet
- Each test function should verify one behavior only; use parametrisation for multiple related input/output cases instead of combining several behaviors in one test.

## Key Configuration Files

- `README.md` - Project overview
- `CHANGELOG.md` - Project changelog
- `docs/agents/backend.md` - Backend development guide
- `docs/agents/frontend.md` - Frontend development guide
- `docs/frontend/styling-system.md` - Frontend styling system
- `src/celestscope_backend/celestscope_backend/models` - Database models
- `src/celestscope_backend/celestscope_backend/alembic` - Migrations
- `docker-compose.yml` - Service orchestration
- `docker-compose.override.yml` - Local development overrides
- `docker-compose.traefik.yml` - Traefik proxy config
- `docs/implementation_plan.md` - Development roadmap
