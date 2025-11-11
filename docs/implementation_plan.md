# Skyglass Implementation Plan

## Overview

This document outlines the phased implementation plan for Skyglass, a satellite-imagery powered monitoring platform. The plan is organized into milestones with specific tasks that should be completed sequentially.

## Current Status

✅ Repository structure and documentation
✅ Core infrastructure (Docker, DB)
✅ FastAPI service with auth
⏳ DB models and migrations
⏳ Image acquisition pipeline
⏳ Scene interpretation in the backend
⏳ Notification system in the backend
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
   - [x] Create monitoring schema (id, user_id, name, description, monitoring_type, monitoring extra_info (e.g. a question to monitor for llm), active, created_at, updated_at)
   - [x] Implement foreign key relationship between users and monitorings, monitorings and aois, monitorings and monitoring types
   - [x] Create migrations
   - [x] Add necessary tests and indexes

3. **Implement Image Model**
   - [x] Create image schema (id, product_id, acquisition_date, cloud_cover, snow_cover, geometry, download_url, downloaded, processed, created_at)
   - [x] Add metadata fields for Sentinel-2 products
   - [x] Add PostGIS geometry field for image bounds
   - [x] Create migration for images table
   - [x] Add indexes for cloud_cover and snow_cover
   - [x] Add comprehensive test coverage

4. **Implement Scene Model**
   - [ ] Create scene schema (id, image_id, monitoring_id, file_path, cloud_cover_percentage, processed, created_at)
   - [ ] Add foreign key relationships to images and monitorings
   - [ ] Add storage path field for S3 location
   - [ ] Create migration for scenes table

5. **Implement Interpretation Model**
   - [ ] Create interpretation schema (id, scene_id, monitoring_id, interpretation_text, alert_triggered, confidence, created_at)
   - [ ] Add foreign key relationships to scenes and monitorings
   - [ ] Add fields for LLM response metadata
   - [ ] Create migration for interpretations table

6. **Implement Notification Model**
   - [ ] Create notification schema (id, user_id, monitoring_id, interpretation_id, sent_at, delivery_status, email_subject, email_body)
   - [ ] Add foreign key relationships
   - [ ] Add delivery tracking fields
   - [ ] Create migration for notifications table

7. **Database Indexes & Constraints**
   - [ ] Add spatial indexes on geometry columns
   - [ ] Add indexes on foreign keys
   - [ ] Add indexes on frequently queried fields (user email, monitoring active status, etc.)
   - [ ] Add unique constraints where needed
   - [ ] Create migration for indexes

9. **Integration Testing**
   - [ ] Write integration tests for model relationships
   - [ ] Test cascade deletes
   - [ ] Test spatial queries with PostGIS
   - [ ] Verify migration up/down functionality

### Image Acquisition Pipeline ⏳

1. **Sentinel-2 STAC API Integration**
   - [ ] Create STAC API client service
   - [ ] Implement authentication/API key handling
   - [ ] Implement search by AOI geometry and date range
   - [ ] Implement cloud cover filtering
   - [ ] Add error handling and retries

2. **Image Download Service**
   - [ ] Implement download manager with retry logic
   - [ ] Add progress tracking for downloads
   - [ ] Implement download verification (checksums)
   - [ ] Add temporary storage handling

3. **Image Preprocessing**
   - [ ] Implement cloud masking using SCL (Scene Classification Layer)
   - [ ] Implement AOI clipping functionality
   - [ ] Add image format conversion (if needed)
   - [ ] Implement metadata extraction

4. **Object Storage Integration**
   - [ ] Configure Hetzner S3-compatible storage client
   - [ ] Implement upload service with multipart support
   - [ ] Implement signed URL generation for secure access
   - [ ] Add storage cleanup for temporary files

5. **Background Task Scheduler**
   - [ ] Configure APScheduler for periodic tasks
   - [ ] Implement image fetch job for active monitorings
   - [ ] Add job status tracking and logging
   - [ ] Implement error handling and alerting for failed jobs
   - [ ] Add configurable check intervals per monitoring

6. **Image Processing Pipeline**
   - [ ] Create pipeline orchestration (fetch → download → preprocess → upload → store metadata)
   - [ ] Implement idempotency checks (avoid reprocessing)
   - [ ] Add monitoring for pipeline performance
   - [ ] Implement cleanup of failed/partial processing
   - [ ] Write end-to-end tests for complete pipeline

### Scene Interpretation Service ⏳

1. **OpenAI API Integration**
   - [ ] Create OpenAI client service
   - [ ] Implement Vision API (GPT-4o) integration
   - [ ] Add API key management and rotation support
   - [ ] Implement rate limiting and cost tracking
   - [ ] Add error handling and fallback logic
   - [ ] Write unit tests for OpenAI client

2. **Prompt Engineering**
   - [ ] Design prompt template for scene interpretation
   - [ ] Implement monitoring definition injection into prompts
   - [ ] Add context about imagery (date, location, cloud cover)
   - [ ] Implement structured output parsing
   - [ ] Create prompt versioning system
   - [ ] Test prompts with sample imagery

3. **Interpretation Logic**
   - [ ] Implement scene interpretation workflow
   - [ ] Add confidence scoring for interpretations
   - [ ] Implement alert triggering logic based on thresholds
   - [ ] Add interpretation result persistence
   - [ ] Write unit tests for interpretation service

4. **Image-to-LLM Pipeline**
   - [ ] Implement image encoding for Vision API
   - [ ] Add image size/format validation
   - [ ] Implement batching for multiple scenes (if applicable)
   - [ ] Add caching to avoid re-interpreting identical scenes
   - [ ] Write integration tests for image-to-interpretation flow

5. **Monitoring Definition Language**
   - [ ] Define natural language format for monitoring definitions
   - [ ] Create examples and documentation
   - [ ] Implement validation for monitoring definitions
   - [ ] Add support for multiple detection types (change detection, object detection, etc.)
   - [ ] Write tests for various monitoring definition types

### Notification System ⏳

1. **Resend Email Integration**
   - [ ] Create Resend API client
   - [ ] Implement API key management
   - [ ] Add email template system
   - [ ] Implement delivery tracking
   - [ ] Add bounce/complaint handling
   - [ ] Write unit tests for email client

2. **Email Templates**
   - [ ] Design alert notification email template (HTML + plain text)
   - [ ] Design welcome email template
   - [ ] Design monitoring confirmation template
   - [ ] Add support for embedded images/links to scenes
   - [ ] Implement template versioning
   - [ ] Test templates across email clients

3. **Notification Logic**
   - [ ] Implement notification triggering based on interpretations
   - [ ] Add user notification preferences (frequency, types)
   - [ ] Implement notification batching (avoid spam)
   - [ ] Add notification history tracking
   - [ ] Write unit tests for notification logic

4. **Rate Limiting**
   - [ ] Implement per-user notification rate limits
   - [ ] Add global rate limiting for email sending
   - [ ] Implement backoff for failed deliveries
   - [ ] Add monitoring for rate limit violations
   - [ ] Write tests for rate limiting

5. **Notification Preferences**
   - [ ] Add user preferences model (email enabled, frequency, quiet hours)
   - [ ] Implement preference management API endpoints
   - [ ] Add preference validation
   - [ ] Create migration for preferences table
   - [ ] Write tests for preference handling

## Phase 2: API & Frontend Development

### Backend API Endpoints

1. **Authentication Endpoints**
   - [ ] Implement user registration endpoint
   - [ ] Implement login endpoint with JWT generation
   - [ ] Implement password reset flow
   - [ ] Implement token refresh endpoint
   - [ ] Add rate limiting (5 login attempts/minute)
   - [ ] Write API tests for auth endpoints

2. **User Management Endpoints**
   - [ ] Implement GET /users/me endpoint
   - [ ] Implement PATCH /users/me endpoint (update profile)
   - [ ] Implement DELETE /users/me endpoint (account deletion)
   - [ ] Add role-based access control middleware
   - [ ] Write API tests for user endpoints

3. **Monitoring CRUD Endpoints**
   - [ ] Implement POST /monitorings (create monitoring)
   - [ ] Implement GET /monitorings (list user's monitorings)
   - [ ] Implement GET /monitorings/{id} (get single monitoring)
   - [ ] Implement PATCH /monitorings/{id} (update monitoring)
   - [ ] Implement DELETE /monitorings/{id} (delete monitoring)
   - [ ] Add pagination and filtering
   - [ ] Write API tests for monitoring endpoints

4. **Scene & Interpretation Endpoints**
   - [ ] Implement GET /monitorings/{id}/scenes (list scenes for monitoring)
   - [ ] Implement GET /scenes/{id} (get scene with signed URL)
   - [ ] Implement GET /monitorings/{id}/interpretations (list interpretations)
   - [ ] Implement GET /interpretations/{id} (get single interpretation)
   - [ ] Write API tests for scene/interpretation endpoints

5. **Notification Endpoints**
   - [ ] Implement GET /notifications (list user's notifications)
   - [ ] Implement GET /notifications/{id} (get single notification)
   - [ ] Implement PATCH /users/me/preferences (update notification preferences)
   - [ ] Write API tests for notification endpoints

6. **Admin Endpoints**
   - [ ] Implement GET /admin/users (list all users, admin only)
   - [ ] Implement GET /admin/stats (system statistics)
   - [ ] Implement POST /admin/jobs/trigger (manually trigger background jobs)
   - [ ] Add admin-only access control
   - [ ] Write API tests for admin endpoints

7. **API Documentation**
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
