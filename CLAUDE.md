# CLAUDE.md - Skyglass Development Guide

## Project Overview

Skyglass is a satellite-imagery powered monitoring platform that democratizes access to Earth observation insights. Users can define Areas of Interest (AOIs) and get notifications when specified events are detected in satellite imagery.

## Architecture

- **Deployment**: Docker Compose via Github Actions to Hetzner Cloud
- **Monolithic Backend**: Single FastAPI service with background tasks for image fetching
- **Database**: PostgreSQL + PostGIS with Alembic migrations
- **Frontend**: React + TypeScript + Vite

## Development Workflow

### Basic Guidelines

- Do not disable tests if they fail
- Work by completing tasks from `docs/implementation_plan.md` one task at a time
- Mark completed tasks in `docs/implementation_plan.md`
- Add tests for any new functionality
- Do not leave excessive comments, only extremely important information is permitted
- Run tests and linters before committing code see `docs/agents/backend.md` and `docs/agents/frontend.md` for instructions.

### Local Development

- Build docker image with `docker compose build`
- Start services with `docker compose watch`
- Instructions to working with db migrations can be found from `docs/agents/backend.md`

### Testing Strategy

- Unit tests for almost everything (coverage >90%)
- Integration tests for service interactions
- End-to-end tests for user workflows
- Performance testing under load

## Core Services

- Backend (`src/skyglass_backend/`) - see `docs/agents/backend.md`
- Frontend (`src/skyglass_frontend/`) - see `docs/agents/frontend.md`

## Security Features

- JWT authentication with secure password requirements (12+ chars)
- Rate limiting (5 login attempts/minute)
- CORS, security headers, HTTPS enforcement
- Signed URLs for imagery access
- Audit trail for all user actions
- Role-based permissions

## Key Configuration Files

- `README.md` - Project overview
- `docs/agents/backend.md` - Backend development guide
- `docs/agents/frontend.md` - Frontend development guide
- `src/skyglass_backend/skyglass_backend/models` - Database models
- `src/skyglass_backend/skyglass_backend/alembic` - Migrations
- `docker-compose.yml` - Service orchestration
- `docker-compose.override.yml` - Local development overrides
- `docker-compose.traefik.yml` - Traefik proxy config
- `docs/implementation_plan.md` - Development roadmap
