# Skyglass Implementation Plan

## Overview

This document outlines the phased implementation plan for Skyglass, a satellite-imagery powered monitoring platform. The plan is organized into milestones with specific tasks that should be completed sequentially.

## Current Status

✅ Repository structure and documentation
✅ Core infrastructure (Docker, DB)
✅ FastAPI service with auth
✅ DB models and migrations
✅ Image acquisition pipeline
✅ Scene interpretation in the backend
✅ Notification system in the backend
⏳ Frontend application

## Phase 1: Foundation & Core Backend

### Database Models & Migrations ⏳

**Priority**: High | **Dependencies**: None

1. **Complete User Model**
   - [x] Finalize user schema with all required fields (id, email, hashed_password, role, created_at, updated_at)
   - [x] Add password validation (12+ character requirement)
   - [x] Implement role enum (FREE, PRO, ENTERPRISE, ADMIN)
   - [x] Create initial migration for users table

2. **Implement Monitoring Model**
   - [x] Add PostGIS extension to the database
   - [x] Create monitoring types table with different types of monitorings (generic llm, llm logging, llm snow detection, etc.) each with unique id and description
   - [x] Create monitoring aoi table with id, monitoring_id (fk), geometry (PostGIS Polygon/MultiPolygon), created_at
   - [x] Create monitoring schema (id, user_id, name, description, monitoring_type, monitoring_definition (e.g. a question to monitor for llm), active, created_at, updated_at)
   - [x] Implement foreign key relationship between users and monitorings, monitorings and aois, monitorings and monitoring types
   - [x] Create migrations
   - [x] Add necessary tests and indexes

3. **Implement Image Model**
   - [x] Create image schema (id, product_id, acquisition_datetime, cloud_cover, snow_cover, geometry, url, downloaded, processed, created_at)
   - [x] Add metadata fields for Sentinel-2 products
   - [x] Add PostGIS geometry field for image bounds
   - [x] Create migration for images table
   - [x] Add indexes for cloud_cover and snow_cover
   - [x] Add comprehensive test coverage

4. **Implement Scene Model**
   - [x] Create scene schema (id, image_id, monitoring_id, file_path, optional cloud_cover, data_coverage, processed, updated_at, created_at)
   - [x] Add foreign key relationships to images and monitorings
   - [x] Add storage path field for S3 location
   - [x] Create migration for scenes table
   - [x] Add tests for the model and relationships

5. **Implement Interpretation Model**
   - [x] Create interpretation schema (id, scene_id, monitoring_id, interpretation_text, alert_triggered, confidence, created_at)
   - [x] Add foreign key relationships to scenes and monitorings
   - [x] Add fields for LLM response metadata
   - [x] Create migration for interpretations table

6. **Implement Notification Model**
   - [x] Create notification schema (id, user_id, monitoring_id, interpretation_id, sent_at, delivery_status, email_subject, email_body)
   - [x] Add foreign key relationships
   - [x] Add delivery tracking fields
   - [x] Create migration for notifications table

7. **Integration Testing**
   - [x] Write integration tests for model relationships
   - [x] Test cascade deletes
   - [x] Test spatial queries with PostGIS
   - [x] Test full chain from monitoring creation to notification

### Image Acquisition Pipeline ⏳

1. **Sentinel-2 STAC API Integration**
   - [x] Create STAC API client service
   - [x] Implement authentication/API key handling
   - [x] Implement search by AOI geometry and date range
   - [x] Implement cloud cover filtering
   - [x] Add error handling and retries

2. **Image Download Service**
   - [x] Implement download manager to fetch MonitoringAoi based Scenes from given Image and store the scenes in Hetzner S3 compatible storage
   - [x] Create sensible storage paths for easy scene exploration
   - [x] Add tests

3. **Background Task Scheduler**
   - [x] Configure APScheduler for periodic tasks
   - [x] Implement image fetch job for active monitorings
   - [x] Add job status tracking and logging
   - [x] Implement error handling and alerting for failed jobs

4. **Image Processing Pipeline**
   - [x] Create pipeline orchestration (find stac items → process)
   - [x] Implement idempotency checks (avoid reprocessing)
   - [x] Add monitoring for pipeline performance
   - [x] Implement cleanup of failed/partial processing
   - [x] Write end-to-end tests for complete pipeline

### Scene Interpretation Service ⏳

1. **Anthropic Integration**
   - [x] Create Anthropic client service
   - [x] Implement Vision LLM integration
   - [x] Add API key management and rotation support
   - [x] Add error handling and fallback logic
   - [x] Make the implementation flexible for OpenAI etc. integration later
   - [x] Write tests

2. **Prompt Engineering**
   - [x] Design prompt template for scene interpretation
   - [x] Implement monitoring definition injection into prompts
   - [x] Add context about imagery (date, location, cloud cover)
   - [x] Implement structured output parsing
   - [x] Create prompt versioning system

3. **Interpretation Logic**
   - [x] Implement scene interpretation workflow
   - [x] Implement alert triggering logic based interpretation results
   - [x] Add interpretation result persistence
   - [x] Write unit tests for interpretation service
   - [x] Write necessary integration tests

4. **Image-to-LLM Pipeline**
   - [x] Implement image encoding for Vision API
   - [x] Add image size/format validation

5. **Monitoring Definition Language**
   - [x] Define natural language format for monitoring definitions
   - [x] Create examples and documentation (docs/monitoring_definitions.md)
   - [x] Implement validation for monitoring definitions (services/monitoring_validation.py)
   - [x] Add predefined monitoring types
   - [x] Create fixed prompts for predefined types (services/monitoring_prompts.py)
   - [x] Update interpretation service to use monitoring type-based prompts
   - [x] Write tests for validation and prompt selection

### Notification System ⏳

1. **Resend Email Integration**
   - [x] Integrate monitoring notification system with existing email funcitonality
   - [x] Design template for monitoring alerts
   - [x] Design monitoring confirmation template
   - [x] Add support for embedded images/links to scenes
   - [x] Implement delivery tracking if possible
   - [x] Consider adding template versioning if not already done
   - [x] Write unit tests for email if not done already

2. **Notification Logic**
   - [x] Implement notification triggering based on interpretations
   - [x] Add user notification preferences (frequency, types)
   - [x] Implement notification batching (avoid spam)
   - [x] Add notification history tracking
   - [x] Write unit tests for notification logic

3. **Rate Limiting**
   - [x] Implement per-user notification rate limits
   - [x] Write tests for rate limiting

4. **Notification Preferences**
   - [x] Add user preferences model (email enabled, frequency)
   - [x] Write tests for preference handling

## Phase 2: API & Frontend Development

### Backend API Endpoints

1. **Authentication Endpoints**
   - [x] Implement user registration endpoint
   - [x] Implement login endpoint with JWT generation
   - [x] Implement password reset flow
   - [x] Implement token refresh endpoint
   - [x] Add rate limiting (5 login attempts/minute)
   - [x] Write API tests for auth endpoints

2. **User Management Endpoints**
   - [x] Implement GET /users/me endpoint
   - [x] Implement PATCH /users/me endpoint (update profile)
   - [x] Implement DELETE /users/me endpoint (account deletion)
   - [x] Add role-based access control middleware
   - [x] Write API tests for user endpoints

3. **Monitoring CRUD Endpoints**
   - [x] Implement POST /monitorings (create monitoring)
   - [x] Implement GET /monitorings (list user's monitorings)
   - [x] Implement GET /monitorings/{id} (get single monitoring)
   - [x] Implement PATCH /monitorings/{id} (update monitoring)
   - [x] Implement DELETE /monitorings/{id} (delete monitoring)
   - [x] Add pagination and filtering
   - [x] Write API tests for monitoring endpoints

4. **Monitoring AOI Endpoints**
   - [ ] Implement POST /monitorings/{monitoring_id}/aois (add AOI to monitoring)
   - [ ] Implement GET /monitorings/{monitoring_id}/aois (list AOIs for monitoring)
   - [ ] Implement GET /aois/{id} (get single AOI with geometry)
   - [ ] Implement PATCH /aois/{id} (update AOI geometry)
   - [ ] Implement DELETE /aois/{id} (delete AOI)
   - [ ] Add validation for AOI geometry (size limits, valid GeoJSON)
   - [ ] Write API tests for AOI endpoints

5. **Monitoring Types Endpoints**
   - [ ] Implement GET /monitoring-types (list available monitoring types)
   - [ ] Implement GET /monitoring-types/{type} (get type details and description)
   - [ ] Write API tests for monitoring type endpoints

6. **Scene & Interpretation Endpoints**
   - [ ] Implement GET /monitorings/{id}/scenes (list scenes for monitoring)
   - [ ] Implement GET /scenes (list all scenes for user's monitorings)
   - [ ] Implement GET /scenes/{id} (get scene with signed URL)
   - [ ] Implement GET /aois/{aoi_id}/scenes (list scenes for specific AOI)
   - [ ] Implement GET /scenes/{id}/interpretation (get interpretation for scene)
   - [ ] Implement GET /monitorings/{id}/interpretations (list interpretations)
   - [ ] Implement GET /interpretations (list all interpretations for user)
   - [ ] Implement GET /interpretations/{id} (get single interpretation)
   - [ ] Add pagination and filtering (date range, alert status)
   - [ ] Write API tests for scene/interpretation endpoints

7. **Notification Endpoints**
   - [ ] Implement GET /notifications (list user's notifications)
   - [ ] Implement GET /notifications/{id} (get single notification)
   - [ ] Implement GET /monitorings/{id}/notifications (list notifications for monitoring)
   - [ ] Implement PATCH /notifications/{id}/read (mark notification as read)
   - [ ] Implement PATCH /notifications/mark-all-read (mark all notifications as read)
   - [ ] Implement DELETE /notifications/{id} (delete single notification)
   - [ ] Implement DELETE /notifications/bulk-delete (bulk delete old notifications)
   - [ ] Implement PATCH /users/me/preferences (update notification preferences)
   - [ ] Add pagination and filtering (read/unread, date range)
   - [ ] Write API tests for notification endpoints

8. **User Statistics Endpoints**
   - [ ] Implement GET /users/me/stats (user statistics: monitoring count, alert count, etc.)
   - [ ] Implement GET /users/me/monitorings/summary (summary of all monitorings with status)
   - [ ] Write API tests for statistics endpoints

9. **Health Check Endpoints**
   - [ ] Implement GET /health (comprehensive health check)
   - [ ] Implement GET /health/db (database connectivity and status)
   - [ ] Implement GET /health/storage (S3 storage connectivity)
   - [ ] Implement GET /health/scheduler (background job scheduler status)
   - [ ] Implement GET /status (system status: version, uptime, etc.)
   - [ ] Write API tests for health endpoints

10. **Admin Endpoints**
   - [ ] Implement GET /admin/users (list all users, admin only)
   - [ ] Implement GET /admin/monitorings (list all monitorings across users)
   - [ ] Implement GET /admin/scenes (list all scenes with processing status)
   - [ ] Implement GET /admin/interpretations (list all interpretations)
   - [ ] Implement GET /admin/notifications (list all notifications with delivery stats)
   - [ ] Implement GET /admin/stats (system statistics)
   - [ ] Implement POST /admin/jobs/trigger (manually trigger background jobs)
   - [ ] Implement GET /admin/scheduler/jobs (list scheduled jobs)
   - [ ] Implement POST /admin/scheduler/jobs/{job_id}/run (manually run specific job)
   - [ ] Implement PATCH /admin/scheduler/jobs/{job_id}/pause (pause scheduled job)
   - [ ] Implement PATCH /admin/scheduler/jobs/{job_id}/resume (resume scheduled job)
   - [ ] Implement POST /admin/scenes/{id}/reprocess (manually reprocess scene)
   - [ ] Implement POST /admin/interpretations/{id}/retry (retry failed interpretation)
   - [ ] Add admin-only access control
   - [ ] Write API tests for admin endpoints

11. **GDPR Compliance Endpoints**
   - [ ] Implement GET /users/me/export (export all user data as JSON)
   - [ ] Implement GET /monitorings/{id}/export (export monitoring with scenes/interpretations)
   - [ ] Test data export completeness
   - [ ] Add proper data formatting for exports
   - [ ] Write API tests for export endpoints

12. **API Documentation**
   - [ ] Set up OpenAPI/Swagger documentation
   - [ ] Add detailed descriptions for all endpoints
   - [ ] Add request/response examples
   - [ ] Document authentication flow
   - [ ] Document error codes and messages

### Frontend Application ⏳

1. **Frontend Setup**
   - [ ] Set up React + Vite project structure
   - [ ] Configure React Router
   - [ ] Set up state management (Context API or Redux)
   - [ ] Configure API client (axios/fetch)
   - [ ] Set up environment configuration
   - [ ] Add linting and formatting (ESLint, Prettier)

2. **Authentication UI**
   - [ ] Create login page
   - [ ] Create registration page
   - [ ] Create password reset page
   - [ ] Implement JWT token storage and refresh
   - [ ] Add protected route wrapper
   - [ ] Add logout functionality

3. **Dashboard**
   - [ ] Create main dashboard layout
   - [ ] Implement navigation/sidebar
   - [ ] Add monitoring list view
   - [ ] Add recent alerts widget
   - [ ] Add statistics overview
   - [ ] Make responsive for mobile

4. **AOI Drawing Interface**
   - [ ] Integrate map library (Leaflet or Mapbox)
   - [ ] Implement polygon drawing tool
   - [ ] Add AOI editing capability
   - [ ] Implement AOI validation (size limits, etc.)
   - [ ] Add visual feedback for valid/invalid AOIs
   - [ ] Save AOI geometry to backend

5. **Monitoring Wizard**
   - [ ] Create multi-step monitoring creation wizard
   - [ ] Step 1: Name and description
   - [ ] Step 2: Draw/edit AOI on map
   - [ ] Step 3: Define monitoring criteria (natural language)
   - [ ] Step 4: Set check interval
   - [ ] Step 5: Review and confirm
   - [ ] Add form validation
   - [ ] Handle API errors gracefully

6. **Monitoring Management**
   - [ ] Create monitoring detail page
   - [ ] Implement monitoring edit functionality
   - [ ] Add monitoring delete with confirmation
   - [ ] Add pause/resume monitoring toggle
   - [ ] Display monitoring status and last check time

7. **Alert History**
   - [ ] Create alerts/notifications list view
   - [ ] Implement alert detail modal
   - [ ] Display scene imagery in alerts
   - [ ] Add filtering by monitoring/date
   - [ ] Add pagination
   - [ ] Add mark as read/unread functionality

8. **User Settings**
   - [ ] Create user profile page
   - [ ] Implement profile editing
   - [ ] Add notification preferences UI
   - [ ] Add password change functionality
   - [ ] Add account deletion with confirmation

9. **PWA Configuration**
   - [ ] Add service worker
   - [ ] Configure manifest.json
   - [ ] Add offline support (basic)
   - [ ] Add install prompt
   - [ ] Test on mobile devices

## Phase 3: Security & Privacy Hardening

1. **Authentication Security**
   - [ ] Implement secure password hashing (bcrypt/argon2)
   - [ ] Add password complexity validation (12+ chars, complexity requirements)
   - [ ] Implement account lockout after failed attempts
   - [ ] Add CAPTCHA for registration/login
   - [ ] Implement session management
   - [ ] Add security audit logging

2. **API Security**
   - [ ] Configure CORS with strict origin policies
   - [ ] Add security headers (CSP, HSTS, X-Frame-Options, etc.)
   - [ ] Implement request size limits
   - [ ] Add input validation and sanitization
   - [ ] Implement SQL injection prevention
   - [ ] Add XSS protection

3. **Data Privacy**
   - [ ] Implement data encryption at rest (if needed)
   - [ ] Ensure HTTPS enforcement (Traefik configuration)
   - [ ] Add signed URLs with expiration for imagery access
   - [ ] Implement data retention policies
   - [ ] Add user data export functionality (GDPR)
   - [ ] Add user data deletion functionality (GDPR)

4. **Audit Trail**
   - [ ] Create audit log model
   - [ ] Implement logging for all user actions
   - [ ] Log authentication events
   - [ ] Log data access (monitorings, scenes)
   - [ ] Add admin interface for audit logs
   - [ ] Implement log retention policies

5. **Security Testing**
   - [ ] Perform penetration testing
   - [ ] Run OWASP ZAP scans
   - [ ] Test authentication bypass scenarios
   - [ ] Test authorization bypass scenarios
   - [ ] Test injection vulnerabilities
   - [ ] Document security findings and fixes

## Phase 4: Observability & Monitoring

1. **Logging Infrastructure**
   - [ ] Configure structured logging (JSON format)
   - [ ] Set up log aggregation (if needed)
   - [ ] Add log levels and categorization
   - [ ] Implement log rotation
   - [ ] Add correlation IDs for request tracing

2. **Metrics Collection**
   - [ ] Set up Prometheus metrics endpoint
   - [ ] Add application metrics (request count, latency, etc.)
   - [ ] Add business metrics (active monitorings, interpretations/day, etc.)
   - [ ] Add notification metrics (rate limit violations, pending notifications, delivery success rate)
   - [ ] Add infrastructure metrics (CPU, memory, disk)
   - [ ] Add database metrics (connection pool, query time)

3. **Alerting**
   - [ ] Configure alerting rules (high error rate, service down, etc.)
   - [ ] Set up notification channels (email, webhook)
   - [ ] Add runbooks for common alerts
   - [ ] Test alert firing and notification delivery

4. **Dashboard & Visualization**
   - [ ] Create Grafana dashboards (if using)
   - [ ] Add system health dashboard
   - [ ] Add business metrics dashboard
   - [ ] Add error tracking dashboard
   - [ ] Add performance dashboard

5. **Health Checks**
   - [ ] Implement /health endpoint
   - [ ] Add database connectivity check
   - [ ] Add storage connectivity check
   - [ ] Add external API checks (OpenAI, Resend, STAC)
   - [ ] Add dependency status checks

## Phase 5: Performance Optimization

1. **Database Optimization**
   - [ ] Analyze slow queries
   - [ ] Add missing indexes
   - [ ] Optimize complex queries
   - [ ] Implement query result caching (Redis, if needed)
   - [ ] Add database connection pooling tuning

2. **API Performance**
   - [ ] Add response caching for read-heavy endpoints
   - [ ] Implement pagination for all list endpoints
   - [ ] Add request compression
   - [ ] Optimize serialization
   - [ ] Add API response time monitoring

3. **Frontend Performance**
   - [ ] Implement code splitting and figure out what that means
   - [ ] Add lazy loading for routes/components if needed
   - [ ] Optimize bundle size
   - [ ] Add image optimization (lazy loading, compression)
   - [ ] Implement service worker caching

4. **Load Testing**
   - [ ] Create load test scenarios
   - [ ] Test with realistic user loads
   - [ ] Identify bottlenecks
   - [ ] Test background job scaling
   - [ ] Document performance benchmarks

## Afterwards

- [ ] Add multi-band and cloud masking support
- [ ] Add check for too large Scenes
- [ ] Add LLM rate limiting and cost tracking

## Development Guidelines

### Workflow

1. Always work on one task at a time from this plan
2. Create tests BEFORE implementing new features (TDD)
3. Do NOT disable failing tests - fix the code or the test
4. Run full test suite before marking a task complete
5. Update this plan when discovering new tasks

### Testing Requirements

- Unit test coverage: >90%
- Integration tests for all service interactions
- End-to-end tests for critical user workflows
- Performance tests for image processing pipeline
