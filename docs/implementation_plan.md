# Skyglass – Implementation Plan

This document outlines the major milestones required to deliver the MVP as well as stretch goals. Each work package can later be broken down into tickets (≤ 1 day effort).

> The timeline below is indicative for a **3-month MVP** with a small cross-functional team (2 backend, 1 frontend, 1 ML/AI, 1 devops).

## Phase 0 – Project Bootstrap (Week 0)
1. Repository created with initial documentation (this file, architecture, README).
2. CI pipeline skeleton (lint, tests).
3. Common dev container / `docker-compose` with PostgreSQL + PostGIS, MinIO, and Redis.

## Phase 1 – Core Data Model & API (Weeks 1-2)
1. Set up PostgreSQL + PostGIS schema with updated data model:
   • `users`, `monitorings`, `images`, `scenes`, `interpretations`, `notifications` tables
   • All geometries using SRID = 4326
2. FastAPI service exposing:
   • Auth (JWT) with signed URL generation for secure imagery access
   • CRUD for Users, AOIs, Monitoring Jobs
   • GraphQL endpoint (optional REST fallback)
3. Unit + integration tests.

## Phase 2 – Messaging & Orchestration Infrastructure (Weeks 2-3)
1. Set up Redis Streams for event-driven communication between services.
2. Implement basic workflow orchestration (Celery or Temporal evaluation).
3. Define event schemas: `NEW_IMAGE_AVAILABLE`, `NEW_IMAGE_INTERPRETED`.
4. Message queue monitoring and error handling.

## Phase 3 – Imagery Acquisition Pipeline (Weeks 3-5)
1. Implement Scheduler that queries Sentinel-2 STAC API (Copernicus Data Space Ecosystem).
2. Download adapter saving raw scenes to S3-compatible object storage.
3. Metadata ingestion & DB linkage with proper footprint geometry handling.
4. Overlap check: AOI ↔ scene footprint with PostGIS spatial queries.
5. Emit `NEW_IMAGE_AVAILABLE` events via message queue.

## Phase 4 – Pre-processing Pipeline (Weeks 5-7)
1. Cloud mask extraction (SCL) & application.
2. Image clipping to AOI bounding boxes with proper coordinate transformations.
3. Implement super-resolution model integration (Swin-IR or similar).
4. Performance benchmarking and quality assessment for super-resolution benefit.
5. Store processed images with lifecycle rules and compression.

## Phase 5 – Scene Interpretation (Weeks 7-9)
1. Design strict JSON schema for LLM output with `pydantic` validation.
2. Prompt engineering for natural-language monitoring definitions:
   • Support high-level descriptions ("alert me when new construction appears")
   • Convert natural language to structured monitoring rules
3. Implement service that calls OpenAI Vision API (GPT-4o) or Claude 4.
4. Test harness with synthetic scenes and real-world validation.
5. Store interpretation results and emit `NEW_IMAGE_INTERPRETED` events.

## Phase 6 – Detection Engine (Weeks 9-10)
1. Implement monitoring rule engine supporting natural-language definitions.
2. LLM-based rule generation from user descriptions.
3. Rule-matching logic comparing JSON interpretations to monitoring definitions.
4. Store detection results in `interpretations` table.
5. Batch processing and caching optimizations for repeated prompts.

## Phase 7 – Notification Service (Week 10)
1. SMTP / SendGrid integration with templated emails.
2. Rate-limit safeguards and notification preferences.
3. Webhook support for extensibility.
4. End-to-end alert flow testing with real imagery.

## Phase 8 – Frontend MVP (Weeks 10-11)
1. React/Next.js web application:
   • User signup/authentication
   • Interactive AOI drawing with Leaflet maps
   • Natural-language monitoring wizard
   • Monitoring dashboard with alert history
2. Responsive design and mobile compatibility.
3. Basic settings and notification preferences.

## Phase 9 – Security & Privacy Hardening (Week 11)
1. Security review and threat modeling.
2. Implement signed URLs with expiration for imagery access.
3. Privacy-by-default: all user AOIs and results are private.
4. Minimal PII storage and data retention policies.
5. Input validation and sanitization across all endpoints.

## Phase 10 – Deployment & Observability (Week 12)
1. Deployment to managed Kubernetes cluster (k8s production).
2. Comprehensive observability stack:
   • Prometheus metrics collection
   • Grafana dashboards
   • Structured logging with correlation IDs
3. Horizontal scaling configuration for stateless services.
4. Load testing covering 1k concurrent AOIs and monitoring jobs.

## Stretch Goals (Post-MVP)
* Commercial imagery adapters (Planet Scope, Maxar, etc.).
* Multi-channel notifications (FCM push, Slack, webhooks).
* Advanced monitoring rule marketplace for third-party detectors.
* Open-source SDK / CLI tool for developers.
* Real-time streaming for high-frequency monitoring.
* Advanced analytics and historical trend analysis.

---
_End of document_
