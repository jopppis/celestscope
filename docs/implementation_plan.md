# Skyglass: Implementation Plan

## Project Bootstrap

1. Repository created with initial documentation (this file, architecture, README).
1. CI pipeline skeleton (lint, tests).
1. Docker Compose setup with PostgreSQL + PostGIS and Redis.

## Core Data Model & API

1. Set up PostgreSQL + PostGIS schema with updated data model:
    - `users`, `monitorings`, `images`, `scenes`, `interpretations`, `notifications` tables
    - All geometries using SRID = 4326
    - **Database migrations using Alembic** for version-controlled schema changes
1. FastAPI service exposing:
    - Auth (JWT) with signed URL generation for secure imagery access
    - CRUD for Users, AOIs, Monitoring Jobs
    - GraphQL endpoint (optional REST fallback)
1. Unit + integration tests.

## Messaging & Orchestration Infrastructure

1. Set up Redis Streams for event-driven communication between services.
1. Implement basic workflow orchestration using Redis queues.
1. Define event schemas: `NEW_IMAGE_AVAILABLE`, `NEW_IMAGE_INTERPRETED`.
1. Message queue monitoring and error handling.

## Imagery Acquisition Pipeline

1. Implement Scheduler that queries Sentinel-2 STAC API (Copernicus Data Space Ecosystem).
1. Download adapter saving raw scenes to Hetzner Cloud object storage.
1. Metadata ingestion & DB linkage with proper footprint geometry handling.
1. Cloud mask extraction (SCL) & application.
1. Image clipping to AOI bounding boxes with proper coordinate transformations.
1. Store processed images with lifecycle rules and compression.
1. Emit `NEW_IMAGE_AVAILABLE` events via message queue.

## Scene Interpretation

1. Design strict JSON schema for LLM output with `pydantic` validation.
1. Prompt engineering for natural-language monitoring definitions:
    - Support high-level descriptions ("alert me when new construction appears")
    - Convert natural language to structured monitoring rules
1. Implement service that calls OpenAI Vision API (GPT-4o) or alternative LLM providers.
1. Test harness with synthetic scenes and real-world validation.
1. Store interpretation results and emit `NEW_IMAGE_INTERPRETED` events.

## Notification Service

1. Resend integration with templated emails.
1. Rate-limit safeguards and notification preferences.
1. Webhook support for extensibility.
1. End-to-end alert flow testing with real imagery.

## Frontend MVP

1. React/Next.js web application:
    - User signup/authentication
    - Interactive AOI drawing with Leaflet maps
    - Natural-language monitoring wizard
    - Monitoring dashboard with alert history
1. Responsive design and mobile compatibility.
1. Basic settings and notification preferences.

## Security & Privacy Hardening

1. Security review and threat modeling.
1. Implement signed URLs with expiration for imagery access.
1. Privacy-by-default: all user AOIs and results are private.
1. Minimal PII storage and data retention policies.
1. Input validation and sanitization across all endpoints.

## Deployment & Observability

1. Docker Compose deployment on Hetzner Cloud.
1. **Database migration strategy**:
    - Alembic integration for automated schema updates
    - Migration versioning and rollback capabilities
    - PostGIS-aware spatial migrations
    - Production-safe deployment procedures
1. Basic observability stack:
    - Application logging via Docker logs
    - Basic monitoring setup
    - Health checks for all services
1. Single-server deployment with scaling path to multiple VMs.
1. Load testing covering typical AOI monitoring workloads.

## Migration Path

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
- Multi-region setup for global users
- Advanced monitoring and alerting
