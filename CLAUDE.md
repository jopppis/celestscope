# CLAUDE.md - Skyglass Development Guide

## Project Overview
Skyglass is a satellite-imagery powered monitoring platform that democratizes access to Earth observation insights. Users can define Areas of Interest (AOIs) and get notifications when specified events are detected in satellite imagery.

## Architecture
- **Deployment**: Docker Compose on Hetzner Cloud (€17/month)
- **Monolithic Backend**: Single FastAPI service with background tasks for image fetching
- **Privacy-first**: European data residency, no US cloud dependencies
- **Database**: PostgreSQL + PostGIS with Alembic migrations

## Core Services

### Backend API (`src/skyglass_backend/`)
- **Tech**: FastAPI with JWT authentication
- **Purpose**: User management, AOI CRUD, monitoring jobs
- **Auth**: Role-based access control (FREE/PRO/ENTERPRISE/ADMIN)
- **Endpoints**: GraphQL primary, REST fallback
- **Image Fetching**: Background tasks for polling Sentinel-2 STAC API, downloading & preprocessing imagery
- **Processing**: Cloud masking (SCL), AOI clipping, object storage
- **Scene Interpretation**: OpenAI Vision API (GPT-4o) integration for analyzing imagery using natural language monitoring definitions
- **Notification System**: Resend email integration with rate limiting and user preferences
- **Scheduling**: APScheduler for periodic image fetching tasks

### Frontend (`src/skyglass_frontend/`)
- **Tech**: React + Vite + React Router
- **Features**: Interactive AOI drawing, monitoring wizard, alert history
- **PWA**: Mobile compatibility planned

## Development Workflow

### Local Development
```bash
# Start development environment
docker compose -f docker/docker-compose.yml up -d
```

### Database Migrations
```bash
# Create migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Testing Strategy
- Unit tests for all critical components
- Integration tests for service interactions
- End-to-end tests for user workflows
- Performance testing under load

### Common Commands
```bash
# Service status
docker compose ps

# View logs
docker compose logs -f [service]

# Database backup
docker exec skyglass-db pg_dump -U skyglass skyglass > backup.sql
```

## Data Model (Key Tables)
- `users` - User accounts with roles
- `monitorings` - AOI + monitoring definitions
- `images` - Raw satellite imagery metadata
- `scenes` - Processed image clips for specific AOIs
- `interpretations` - LLM analysis results
- `notifications` - Sent alerts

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
- `docker/docker-compose.yml` - Service orchestration
- `src/shared/database/` - Models and migrations
- `src/shared/schemas/` - Data validation schemas
- `docs/architecture.md` - Detailed system design
- `docs/implementation_plan.md` - Development roadmap

## Implementation Status
✅ Repository structure and documentation
⏳ Core infrastructure (Docker, DB, Redis)
⏳ FastAPI service with auth
⏳ Image acquisition pipeline
⏳ Scene interpretation in the backend
⏳ Notification system in the backend
⏳ Frontend application

## Cost Structure
- Hetzner Cloud VM (CX22): €10/month
- Object Storage (1TB): €6/month
- Domain: €1/month
- **Total: €17/month**

## Scaling Strategy
1. **Phase 1**: Single-server Docker Compose (current)
2. **Phase 2**: Multi-VM with load balancer
3. **Phase 3**: Kubernetes for advanced scaling

## Development Priorities
1. Complete core MVP services
2. Implement end-to-end monitoring workflow
3. Add comprehensive testing
4. Security and privacy hardening
5. Observability and monitoring
6. Performance optimization

## Coding Guidelines
- Do not disable tests if they fail
- Create tests before for new features
- Work by completing tasks from implementation_plan.md one task at a time
