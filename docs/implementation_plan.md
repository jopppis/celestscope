# Skyglass: Implementation Plan

**Status Legend:** ✅ Completed | ⏳ In Progress/Planned | ❌ Not Started

# MVP

## Project Bootstrap

1. ✅ Repository created with initial documentation (this file, architecture, README).
1. ✅ Repository structure organized with `src/` for code and `docker/` for infrastructure.
1. ✅ CI pipeline skeleton (lint, tests).
1. ⏳ Docker Compose setup with PostgreSQL + PostGIS and Redis.

## Core Data Model & API

1. ⏳ Set up PostgreSQL + PostGIS schema with updated data model:
    - ⏳ `users`, `monitorings`, `images`, `scenes`, `interpretations`, `notifications` tables
    - ⏳ All geometries using SRID = 4326
    - ⏳ Database migrations using Alembic for version-controlled schema changes
2. ⏳ FastAPI service exposing:
    - ⏳ Auth (JWT) with signed URL generation for secure imagery access
    - ⏳ CRUD for Users, AOIs, Monitoring Jobs
    - ⏳ GraphQL endpoint (optional REST fallback)
3. ⏳ Unit + integration tests.

## Messaging & Orchestration Infrastructure

1. ⏳ Set up Redis Streams for event-driven communication between services.
2. ⏳ Implement basic workflow orchestration using Redis queues.
3. ⏳ Define event schemas: `NEW_IMAGE_AVAILABLE`, `NEW_IMAGE_INTERPRETED` (planned/structured).
4. ⏳ Message queue monitoring and error handling.
5. ⏳ Add dead letter queues for failed message processing.
6. ⏳ Queue depth monitoring.

## Imagery Acquisition Pipeline

1. ⏳ Implement Scheduler that queries Sentinel-2 STAC API (Copernicus Data Space Ecosystem).
2. ⏳ Download adapter saving raw scenes to Hetzner Cloud object storage.
3. ⏳ Metadata ingestion & DB linkage with proper footprint geometry handling.
4. ⏳ Cloud mask extraction (SCL) & application.
5. ⏳ Image clipping to AOI bounding boxes with proper coordinate transformations.
6. ⏳ Store processed images with lifecycle rules and compression.
7. ⏳ Emit `NEW_IMAGE_AVAILABLE` events via message queue.

## Scene Interpretation

1. ⏳ Design strict JSON schema for LLM output with `pydantic` validation (planned/structured).
2. ⏳ Prompt engineering for natural-language monitoring definitions:
    - ⏳ Support high-level descriptions ("alert me when new construction appears")
    - ⏳ Convert natural language to structured monitoring rules
3. ⏳ Implement service that calls OpenAI Vision API (GPT-4o) or alternative LLM providers.
4. ⏳ Test harness with synthetic scenes and real-world validation.
5. ⏳ Store interpretation results and emit `NEW_IMAGE_INTERPRETED` events.

## Notification Service

1. ⏳ Resend integration with templated emails.
2. ⏳ Rate-limit safeguards and notification preferences.
3. ⏳ End-to-end alert flow testing with real imagery.
4. ⏳ User notification preferences and quiet hours.

## Frontend MVP

1. ⏳ React/Vite web application:
    - ⏳ User signup/authentication
    - ⏳ Interactive AOI drawing with maps
    - ⏳ Natural-language monitoring wizard and pre-generated monitorings
    - ⏳ Monitoring dashboard with alert history
2. ⏳ Responsive design and mobile compatibility.
3. ⏳ Basic settings and notification preferences.
4. ⏳ Progressive Web App (PWA) support for mobile users.

## Quality Assurance & Testing

- ⏳ Unit tests for all critical components
- ⏳ Integration tests for service interactions
- ⏳ End-to-end tests for user workflows
- ⏳ Performance testing under load


# Improvements

## Security & Privacy Hardening

1. Security review and threat modeling.
2. Implement signed URLs with expiration for imagery access.
3. Privacy-by-default: all user AOIs and results are private.
4. Minimal PII storage and data retention policies.
5. Input validation and sanitization across all endpoints.
6. Multi-factor authentication (MFA) support.
7. Network isolation between service layers via Docker networks.
8. Secrets management with Docker Secrets or dedicated vault.
9. Session management with automatic timeout and concurrent session limits.
10. Audit trail for all user actions and system events.
11. HTTPS enforcement and security headers implementation.

## Deployment & Observability

1. Observability stack:
    - Prometheus metrics collection for all services
    - Grafana dashboards for system monitoring
    - Loki log aggregation with structured logging
    - AlertManager for proactive issue detection
    - Enhanced health checks with dependency verification
    - Health checks for all services and dependencies
2. Automated backup strategy:
    - Daily database backups with retention policy
    - Object storage backup and versioning
    - Disaster recovery procedures and testing
3. Zero-downtime deployment pipeline with rolling updates.

## Data Management & Quality

1. Data validation pipeline:
    - Image quality assessment algorithms
    - Metadata consistency checks
    - Automated data cleaning procedures
2. Analytics and reporting:
    - User usage analytics (privacy-compliant)
    - System performance metrics
    - Cost tracking and optimization recommendations

## Testing improvements

1. Continuous integration enhancements:
    - Automated security scanning
    - Database migration testing
    - Docker image vulnerability scanning
2. Load testing covering typical AOI monitoring workloads.

## Reliability & Performance Enhancements

1. Resource optimization:
    - Container resource limits and reservations
    - Memory usage monitoring and optimization
    - CPU utilization tracking per service
2. Error handling and resilience:
    - Circuit breaker pattern for external services
    - Graceful degradation when dependencies fail
    - Comprehensive error logging and alerting
3. Connection pooling via PgBouncer
4. Performance monitoring:
    - Database query performance tracking
    - API response time monitoring
    - Image processing pipeline metrics
5. Cache implementation:
    - Redis caching for frequently accessed data
    - CDN setup with European provider
    - Image thumbnail generation and caching
6. Rate limiting with per-user quotas
7. Auto-scaling of workers based on queue depth.
8. Automated storage lifecycle management (raw images 30 days, processed 90 days).

## LLM

- Fallback LLM providers (Claude, open-source models) for reliability.
- Confidence improvement via multiple LLM analysis.

# Scaling for growth

### Phase 1: Single-Server Docker Compose
- All services on one Hetzner VM
- Simple deployment and management
- Perfect for MVP and early users

### Phase 2: Multi-VM Architecture
- Split services across multiple VMs when needed
- Separate database server
- Load balancing for API

### Phase 3: Advanced Scaling
- Consider managed Kubernetes for complex deployments
- Advanced monitoring and alerting
