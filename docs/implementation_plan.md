# Skyglass – Implementation Plan

This document outlines the major milestones required to deliver the MVP as well as stretch goals. Each work package can later be broken down into tickets (≤ 1 day effort).

> The timeline below is indicative for a **3-month MVP** with a small cross-functional team (2 backend, 1 frontend, 1 ML/AI, 1 devops).

## Phase 0 – Project Bootstrap (Week 0)
1. Repository created with initial documentation (this file, architecture, README).
2. CI pipeline skeleton (lint, tests).
3. Common dev container / `docker-compose` with DB + MinIO.

## Phase 1 – Core Data Model & API (Weeks 1-2)
1. Set up PostgreSQL + PostGIS schema.
2. FastAPI service exposing:
   • Auth (JWT),
   • CRUD for Users, AOIs, Monitoring Jobs.
3. Unit + integration tests.

## Phase 2 – Imagery Acquisition Pipeline (Weeks 2-4)
1. Implement Scheduler that queries Sentinel-2 STAC API.
2. Download adapter saving raw scenes to object storage.
3. Metadata ingestion & DB linkage.
4. Overlap check: AOI ↔ scene footprint.

## Phase 3 – Pre-processing (Weeks 4-6)
1. Cloud mask extraction (SCL) & application.
2. Image clipping to AOI bounding boxes.
3. Optional: integrate open-source super-resolution model and benchmark benefit.

## Phase 4 – Scene Interpretation (Weeks 6-8)
1. Design strict JSON schema for LLM output.
2. Prompt engineering & test harness with synthetic scenes.
3. Implement service that calls OpenAI Vision API and validates JSON with `pydantic`.

## Phase 5 – Detection Engine (Weeks 8-9)
1. Define monitoring rule DSL (initially simple enum types).
2. Rule-matching logic comparing JSON to monitoring definition.
3. Store result rows (`scene_results`).

## Phase 6 – Notification Service (Week 10)
1. SMTP / SendGrid integration.
2. Email templates & rate-limit safeguards.
3. End-to-end alert flow test.

## Phase 7 – Frontend MVP (Weeks 10-11)
1. React/Next.js app: signup, AOI draw (Leaflet), monitoring wizard.
2. Table of alerts & basic settings.

## Phase 8 – Hardening & Beta Launch (Weeks 11-12)
1. Deployment to managed Kubernetes cluster.
2. Observability (Prometheus + Grafana).
3. Security review & threat modelling.
4. Perform load test covering 1 k concurrent AOIs.

## Stretch Goals (Post-MVP)
* Natural-language monitoring definitions with LLM-generated rule set.
* Commercial imagery adapters (e.g. Planet Scope).
* Push notifications (FCM, Slack).
* Marketplace for third-party detectors.
* Open-source SDK / CLI tool.

---
_End of document_
