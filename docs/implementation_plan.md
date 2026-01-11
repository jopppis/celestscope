# Skyglass Implementation Plan

## Overview

This document outlines the phased implementation plan for Skyglass, a satellite-imagery powered monitoring platform. The plan is organized into milestones with specific tasks that should be completed sequentially.

> **Note**: For detailed frontend requirements, specifications, and design decisions, see [docs/agents/frontend.md](docs/agents/frontend.md). This document focuses on the implementation tasks and progress tracking.


## Frontend Application ⏳

### Infrastructure ✅

1. **Frontend Setup** ✅
   - [x] Set up React + Vite project structure
   - [x] Configure TanStack Router (file-based routing)
   - [x] Set up TanStack Query for data fetching
   - [x] Configure API client with OpenAPI code generation
   - [x] Set up environment configuration
   - [x] Add linting and formatting (Biome)
   - [x] Set up Chakra UI v3 component library
   - [x] Configure dark mode support

2. **Authentication UI** ✅
   - [x] Create login page
   - [x] Create registration page
   - [x] Create password reset page
   - [x] Implement JWT token storage
   - [x] Add protected route wrapper
   - [x] Add logout functionality
   - [x] Error handling for auth flows

3. **User Settings** ✅
   - [x] Create user profile page
   - [x] Implement profile editing
   - [x] Add password change functionality
   - [x] Add account deletion with confirmation
   - [x] Add appearance settings (dark mode toggle)

4. **Admin Section** ✅
   - [x] Create admin layout
   - [x] Add admin user management
   - [x] Add role-based access control

### Core User Experience ✅

1. **Landing Page (Public)** ✅
   - [x] Create public landing page route at `/` (redirect authenticated users to `/dashboard`)
   - [x] Design and implement hero section with compelling value proposition
   - [x] Create features showcase section with icons and descriptions
   - [x] Add use case examples section (construction, agriculture, forestry, disaster response)
   - [x] Implement "How It Works" section (3-4 steps with visuals)
   - [x] Add pricing tiers section (FREE, PRO, ENTERPRISE)
   - [x] Create footer with links (Privacy Policy, Terms, Documentation, Support)
   - [x] Add call-to-action buttons (Sign Up, Get Started, Learn More)
   - [x] Optimize for SEO (meta tags, semantic HTML, schema.org)
   - [x] Ensure responsive design for mobile/tablet/desktop

2. **Dashboard Overview** ✅
   - [x] Create statistics cards component (total monitorings, AOIs, scenes, alerts)
   - [x] Add API hook `useUserStats()` calling `GET /users/me/stats`
   - [x] Implement recent alerts widget (last 10 alerts)
   - [x] Add recent scenes grid with thumbnails
   - [x] Create active monitorings summary component
   - [x] Add quick action buttons (Create Monitoring, View Map, View Notifications)
   - [x] Implement data refresh on mount and interval
   - [x] Add loading states and error handling
   - [x] Make responsive for mobile devices

### Map and Spatial Features ✅

1. **Map Library Setup** ✅
   - [x] Install MapLibre GL JS: `npm install maplibre-gl`
   - [x] Install drawing tools: `npm install @mapbox/mapbox-gl-draw`
   - [x] Install geospatial utilities: `npm install @turf/turf`
   - [x] Create MapView component wrapper around maplibre-gl
   - [x] Set up OpenStreetMap base tiles (free)
   - [x] Configure map styles (light/dark mode compatible)
   - [x] Add map controls (zoom, navigation, fullscreen)
   - [x] Test map rendering performance
   - [x] Create useMap hook for map state management

2. **Map View improvements (`/map`)** ✅
   - [x] Add layer switcher (street/satellite if available)
   - [x] Add selectors for showing monitorings, scenes and AOIs

3. **AOI Visualization on Map** ✅
   - [x] Create AOILayer component
   - [x] Fetch all user monitorings with AOIs: `GET /monitorings`
   - [x] Parse AOI geometries (WKT to GeoJSON using custom wktUtils)
   - [x] Render AOI polygons on map with maplibre
   - [x] Color-code by monitoring status (active=green, inactive=gray)
   - [x] Implement polygon click handler
   - [x] Create AOI popup component with monitoring metadata
   - [x] Add actions in popup (View Details, Edit, Delete)

4. **Scene Visualization on Map** ✅
   - [x] Create SceneLayer component
   - [x] Fetch scenes for all user monitorings: `GET /scenes`
   - [x] Render scene footprints as polygons
   - [x] Color-code by processing status (processed with alert=red, without=green, unprocessed=yellow)
   - [x] Implement scene polygon click handler
   - [x] Create scene popup with metadata (date, cloud cover, processing status)
   - [x] Add scene thumbnail preview in popup (fetch from signed URL)
   - [x] Add actions in popup (View Full Scene, View Interpretation, Download)

5. **Drawing and Creating Monitorings** ✅
   - [x] Integrate drawing method
   - [x] Add drawing controls to map (draw polygon button)
   - [x] Implement polygon drawing mode
   - [x] Add real-time area calculation using @turf/area
   - [x] Validate AOI size (max based on user tier)
   - [x] Show validation errors on map
   - [x] Create MonitoringWizard component (modal or drawer)
   - [x] Step 1: Basic info form (name, description)
   - [x] Step 2: Select monitoring type dropdown (`GET /monitoring-types`)
   - [x] Step 3: Draw AOI (or edit existing drawing)
   - [x] Step 4: Review and confirm (show summary)
   - [x] Submit to `POST /monitorings` and `POST /monitorings/{id}/aois`
   - [x] Handle API errors with user-friendly messages
   - [x] Clear drawing mode and refresh map data

### Monitoring Management ✅

11. **Monitoring List View (`/monitorings`)** ✅
    - [x] Replace existing Items route with Monitorings route
    - [x] Create MonitoringList component
    - [x] Fetch monitorings: `GET /monitorings`
    - [x] Display table with columns: Name, Type, Status, Created
    - [x] Implement row click to navigate to detail page
    - [x] Add actions menu (View, Edit, Delete)
    - [x] Add filters (status, type, creation date)
    - [x] Add search by name
    - [x] Add sorting (by name, created date, alert count)
    - [x] Implement pagination (reuse existing components)
    - [x] Add "Create Monitoring" button
    - [x] Add loading states and error handling

12. **Monitoring Detail View (`/monitorings/$id`)** ✅
    - [x] Create monitoring detail route
    - [x] Fetch monitoring: `GET /monitorings/{id}`
    - [x] Create header with name, status badge, action buttons
    - [x] Implement tabs component with 5 tabs
    - [x] Tab 1 - Overview:
      - [x] Display monitoring metadata
      - [x] Show statistics cards
      - [x] Add mini map with AOIs
      - [x] List recent alerts (last 10)
    - [x] Tab 2 - AOIs:
      - [x] Fetch AOIs: `GET /monitorings/{id}/aois`
      - [x] Display AOI list with geometries
      - [x] Show mini map for each AOI
      - [x] Add "Add AOI" button (opens map in modal)
      - [x] Add edit/delete actions per AOI
    - [x] Tab 3 - Scenes:
      - [x] Fetch scenes: `GET /monitorings/{id}/scenes`
      - [x] Display scene table with thumbnails
      - [x] Link to scene detail page
    - [x] Tab 4 - Interpretations:
      - [x] Fetch interpretations: `GET /monitorings/{id}/interpretations`
      - [x] Display interpretation cards
      - [x] Show alert badge, confidence, date
      - [x] Link to scene
    - [x] Tab 5 - Notifications:
      - [x] Fetch notifications: `GET /monitorings/{id}/notifications`
      - [x] Display notification table
      - [x] Show delivery status
    - [x] Add edit monitoring button (opens form modal)
    - [x] Add delete monitoring button (with confirmation)
    - [x] Add export monitoring data button

13. **Edit Monitoring Modal** ✅
    - [x] Create EditMonitoring component
    - [x] Load monitoring data into form
    - [x] Allow editing name, description, monitoring definition
    - [x] Add form validation
    - [x] Submit: `PATCH /monitorings/{id}`
    - [x] Update UI on success
    - [x] Handle errors

14. **Delete Monitoring Confirmation** ✅
    - [x] Create DeleteMonitoring component
    - [x] Show warning about cascade delete (AOIs, scenes, interpretations)
    - [x] Submit: `DELETE /monitorings/{id}`
    - [x] Handle errors

15. **Improvements** ✅
    - [x] Add optional names to AOIs
    - [x] Use AOI names in tables
    - [x] Add active/inactive toggle switch to monitoring edit
    - [x] Rename Satellite layer to Aerial

16. **Improve Overview Dashboard** ✅
    - [x] Make the count cards smaller
    - [x] Make recent alerts clickable so that user can jump to monitoring scene detail view to inspect the alert
    - [x] Make active monitorings summary clickable to jump to monitoring detail view
    - [x] Remove view all from recent scenes and instead make the thumbnails clickable to jump to scene detail view
    - [x] Show images in recent scenes thumbnails like in scene list view
    - [x] Make create monitoring button open map view with create monitoring wizard open
    - [x] Make view map button actually open the map
    - [x] Remove view notifications button

### Notifications and Settings ✅

1.  **Notification Preferences in Settings** ✅
    - [x] Add new "Notifications" tab in settings page
    - [x] Fetch current preferences: `GET /users/me` (or add preferences endpoint)
    - [x] Add email notifications enabled toggle
    - [x] Add frequency selector (immediate, daily digest, weekly digest)
    - [x] Submit changes: `PATCH /users/me/preferences`
    - [x] Show success toast on save
    - [x] Handle errors

2.  **Data Export in Settings** ✅
    - [x] Add "Data Export" tab in settings page
    - [x] Add export all user data button (GDPR): `GET /users/me/export`
    - [x] Add export specific monitoring button: `GET /monitorings/{id}/export`
    - [x] Show download progress indicator
    - [x] Trigger browser download of JSON file
    - [x] Add explanatory text about what's included
    - [x] Handle errors and show user-friendly messages

### Admin Enhancements ✅

1. **Admin System Dashboard** ✅
    - [x] Create admin dashboard route
    - [x] Fetch system stats: `GET /admin/stats`
    - [x] Display statistics cards (total users, monitorings, scenes, interpretations, notifications)
    - [x] Display background job status: `GET /admin/scheduler/jobs`
    - [x] Add refresh button
    - [x] Make responsive

2. **Admin Monitoring Management** ✅
    - [x] Create admin monitorings route
    - [x] Fetch all monitorings: `GET /admin/monitorings`
    - [x] Display table with user ID, monitoring name, status, etc.
    - [x] Add filters (user, status)
    - [x] Add activate/deactivate actions
    - [x] Add delete action with confirmation

3. **Admin Scene Management** ✅
    - [x] Create admin scenes route
    - [x] Fetch all scenes: `GET /admin/scenes`
    - [x] Display table with processing status, errors
    - [x] Add filter for failed scenes
    - [x] Add "Reprocess" button: `POST /admin/scenes/{id}/reprocess`
    - [x] Batch reprocess failed scenes

4. **Admin Scheduler Management** ✅
    - [x] Create admin scheduler route
    - [x] Fetch scheduled jobs: `GET /admin/scheduler/jobs`
    - [x] Display job list with status, last run, next run
    - [x] Add "Run Now" button: `POST /admin/scheduler/jobs/{job_id}/run`
    - [x] Add pause/resume buttons

### Performance and Polish ✅

1. **Performance Optimization** ✅
    - [x] Optimize images (responsive images, lazy loading)
    - [x] Add debouncing for search inputs (300ms delay on monitoring/scene search)
    - [x] Optimize API data fetching (caching, deduplication via TanStack Query)
    - [x] Analyze bundle size and reduce if > large gzipped
    - [x] Add loading skeletons for better perceived performance (dashboard, lists, tables)

2. **Accessibility Improvements** ✅
    - [x] Audit with axe DevTools
    - [x] Ensure keyboard navigation works for all features
    - [x] Add ARIA labels where needed
    - [x] Improve focus management
    - [x] Ensure color contrast meets WCAG 2.1 AA
    - [x] Add alt text for all images
    - [x] Use semantic HTML throughout
    - [x] Add skip links for navigation

3. **Error Handling and UX Polish** ✅
    - [x] Add error boundary components for route sections
    - [x] Improve API error messages (user-friendly)
    - [x] Add retry mechanisms for failed requests
    - [x] Handle network errors gracefully
    - [x] Add empty states for all lists
    - [x] Add loading states for all async operations
    - [x] Add success toasts for user actions
    - [x] Add confirmation dialogs for destructive actions

### PWA and Mobile Support ✅

1. **PWA Configuration** ✅
    - [x] Create manifest.json with app metadata
    - [x] Add app icons (multiple sizes)
    - [x] Set up service worker with Workbox
    - [x] Implement basic caching strategy (cache-first for static assets)
    - [x] Add offline fallback page
    - [x] Add install prompt UI

2. **Mobile Optimization** ✅
    - [x] Improve touch targets (min 44x44px) - MapControls with 44px touch areas
    - [x] Optimize map touch gestures
    - [x] Ensure tables are responsive (horizontal scroll)
    - [x] Make drawing mode cards responsive for small screens
    - [x] Make monitoring detail header responsive
    - [x] Ensure nav menu works on mobile

### Improvements

- [x] Add cloud masking support
- [x] Add possibility to limit monitoring with cloud cover
- [x] Add links to monitorings to main map view
- [x] Show icons on map for monitorings
- [x] Change ugly font on buttons
- [x] Alert on scene detail view if scene is hard to see
- [x] Change ignored flag to skipped in database and UI
- [x] Ignored scenes should show skipped badge instead of unprocessed badge
- [x] Add email notification settings for monitorings (edit in monitoring detail view)
- [x] Add email unsubscribe link in notification email (for instant and digest notifications)
- [x] Only show one instance per item in map info panel when clicking from feature icon
- [x] Show Geotiffs on scene detail view
- [x] Show real time area calculation in drawing mode card
- [x] Allow finalizing drawing by clicking save or next
- [x] Fix scene images visualization on mobile
- [x] Add monitoring information to scene details view
- [x] Add scenes list view
- [x] Refactor scheduler
- [x] Fix private method access
- [ ] Add push notifications
- [x] Improve touch handling in mobile aoi drawing
- [x] Check no zoom thing on mobile

### Multi-image handling
- [x] Support multiple images for each scene
- [x] Mosaic images with odc-stac
- [x] Analyze mosaicked images
- [x] Remove deprecated query calls from tests
- [x] Define nodata at odc-stac load
- [x] Improve colors with https://custom-scripts.sentinel-hub.com/sentinel-2/l2a_optimized/

### Push notifications
- [ ] Support push notifications in addition to email notifications
- [ ] Add push notification settings to user settings
- [ ] Add push notification settings to monitoring model and edit in monitoring detail view
- [ ] Allow user to configure push notifications independently of email notifications
- [ ] Allow user to configure push notification frequency independently of email notification frequency
- [ ] Allow marking notifications as read using push notifications


### End-to-End Testing

1. **E2E Test Suite with Playwright**
    - [x] Login flow (existing)
    - [x] Signup flow (existing)
    - [x] User settings (existing)
    - [ ] Create monitoring flow (map wizard)
    - [ ] View scenes on map
    - [ ] Filter and search monitorings
    - [ ] Admin workflows (user management, system stats)
    - [ ] Scene detail view and download
    - [ ] Interpretation viewing
    - [ ] Notification management
    - [ ] Data export flows
    - [ ] Error handling scenarios

## Security & Privacy Hardening

1. **Authentication Security**
   - [ ] Implement secure password hashing (bcrypt/argon2)
   - [ ] Add password complexity validation (12+ chars, complexity requirements)
   - [ ] Implement account lockout after failed attempts
   - [ ] Document authentication flow
   - [ ] Add CAPTCHA for registration/login
   - [ ] Implement session management
   - [ ] Add security audit logging
   - [ ] Require email verification for registration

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

## Observability & Monitoring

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

## Performance Optimization

1. **Database Optimization** ✅
   - [x] Analyze slow queries
   - [x] Add missing indexes (created migration for created_at and active fields)
   - [x] Add database connection pooling tuning

2. **API Performance** ✅
   - [x] Implement pagination for all list endpoints
   - [x] Add request compression
   - [x] Add API response time monitoring (middleware logs all requests with duration)

3. **Frontend Performance**
   - [x] Implement code splitting (manual chunks for vendor libraries)
   - [x] Optimize bundle size (configured build optimizations in vite.config.ts)
   - [x] Add image optimization (Chakra UI Image component has built-in lazy loading support)
   - [ ] Implement service worker caching
   - [ ] Run lighthouse audits and fix issues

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
- [ ] Use high-quality satellite imagery examples in landing page
- [ ] Test landing page load performance (target < 3 seconds)
- [ ] Add push notifications
- [ ] Check tests in test_tiles.py

**GeoTIFF Scene Loading**
    - [ ] Install GeoTIFF libraries: `npm install geotiff plotty`
    - [ ] Create SceneViewer component
    - [ ] Fetch scene signed URL: `GET /scenes/{id}`
    - [ ] Load Cloud Optimized GeoTIFF (COG) using geotiff.js
    - [ ] Render raster to canvas using plotty
    - [ ] Add as overlay on map
    - [ ] Implement opacity slider
    - [ ] Add band selector (for multi-band imagery)
    - [ ] Add color scale/legend
    - [ ] Implement remove overlay button
    - [ ] Handle loading errors and show fallback
    - [ ] Test with real Sentinel-2 scenes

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
- Performance tests
