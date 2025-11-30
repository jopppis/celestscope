# Skyglass Implementation Plan

## Overview

This document outlines the phased implementation plan for Skyglass, a satellite-imagery powered monitoring platform. The plan is organized into milestones with specific tasks that should be completed sequentially.

> **Note**: For detailed frontend requirements, specifications, and design decisions, see [frontend_requirements.md](frontend_requirements.md). This document focuses on the implementation tasks and progress tracking.

## Current Status

✅ Repository structure and documentation
✅ Core infrastructure (Docker, DB)
✅ FastAPI service with auth
✅ DB models and migrations
✅ Image acquisition pipeline
✅ Scene interpretation in the backend
✅ Notification system in the backend
⏳ Frontend application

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

### Core User Experience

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

2. **Enhanced Dashboard Overview**
   - [ ] Replace placeholder "Items" with Monitoring-focused dashboard
   - [ ] Create statistics cards component (total monitorings, AOIs, scenes, alerts)
   - [ ] Add API hook `useUserStats()` calling `GET /users/me/stats`
   - [ ] Implement recent alerts widget (last 10 alerts)
   - [ ] Add recent scenes grid with thumbnails
   - [ ] Create active monitorings summary component
   - [ ] Add quick action buttons (Create Monitoring, View Map, View Notifications)
   - [ ] Implement data refresh on mount and interval
   - [ ] Add loading states and error handling
   - [ ] Make responsive for mobile devices

### Map and Spatial Features

3. **Map Library Setup**
   - [ ] Install MapLibre GL JS: `npm install maplibre-gl`
   - [ ] Install drawing tools: `npm install @mapbox/mapbox-gl-draw`
   - [ ] Install geospatial utilities: `npm install @turf/turf`
   - [ ] Create MapView component wrapper around maplibre-gl
   - [ ] Set up OpenStreetMap base tiles (free)
   - [ ] Configure map styles (light/dark mode compatible)
   - [ ] Add map controls (zoom, navigation, fullscreen)
   - [ ] Test map rendering performance
   - [ ] Create useMap hook for map state management

4. **Map View Page (`/map`)**
   - [ ] Create map route at `/_layout/map.tsx`
   - [ ] Implement fullscreen map layout
   - [ ] Add sidebar for filters and controls (collapsible)
   - [ ] Integrate MapView component
   - [ ] Add layer switcher (street/satellite if available)
   - [ ] Add geolocation control
   - [ ] Implement map resize handling
   - [ ] Add loading states during data fetch
   - [ ] Handle map initialization errors gracefully

5. **AOI Visualization on Map**
   - [ ] Create AOILayer component
   - [ ] Fetch all user monitorings with AOIs: `GET /monitorings`
   - [ ] Parse AOI geometries (WKT to GeoJSON using @turf/turf)
   - [ ] Render AOI polygons on map with maplibre
   - [ ] Color-code by monitoring status (active=green, inactive=gray)
   - [ ] Add different patterns/styles for monitoring types
   - [ ] Implement polygon click handler
   - [ ] Create AOI popup component with monitoring metadata
   - [ ] Add actions in popup (View Details, Edit, Delete)
   - [ ] Implement zoom-to-AOI functionality
   - [ ] Optimize rendering for many AOIs (clustering if > 50)

6. **Scene Visualization on Map**
   - [ ] Create SceneLayer component
   - [ ] Fetch scenes for visible map bounds: `GET /scenes?bbox=...`
   - [ ] Render scene footprints as polygons
   - [ ] Color-code by processing status (processed with alert=red, without=green, unprocessed=yellow)
   - [ ] Implement scene polygon click handler
   - [ ] Create scene popup with metadata (date, cloud cover, processing status)
   - [ ] Add scene thumbnail preview in popup (fetch from signed URL)
   - [ ] Add actions in popup (View Full Scene, View Interpretation, Download)
   - [ ] Implement lazy loading (only fetch scenes when zoomed in enough)
   - [ ] Test performance with many scenes

7. **Drawing and Creating Monitorings**
   - [ ] Integrate @mapbox/mapbox-gl-draw plugin
   - [ ] Add drawing controls to map (draw polygon button)
   - [ ] Implement polygon drawing mode
   - [ ] Add real-time area calculation using @turf/area
   - [ ] Validate AOI size (max based on user tier)
   - [ ] Show validation errors on map
   - [ ] Create MonitoringWizard component (modal or drawer)
   - [ ] Step 1: Basic info form (name, description)
   - [ ] Step 2: Select monitoring type dropdown (`GET /monitoring-types`)
   - [ ] Step 3: Draw AOI (or edit existing drawing)
   - [ ] Step 4: Review and confirm (show summary)
   - [ ] Submit to `POST /monitorings` and `POST /monitorings/{id}/aois`
   - [ ] Handle API errors with user-friendly messages
   - [ ] After creation, zoom to new AOI and close wizard
   - [ ] Clear drawing mode and refresh map data

8. **Editing and Deleting AOIs**
   - [ ] Enable edit mode for selected AOI
   - [ ] Allow moving polygon points
   - [ ] Recalculate area on edit
   - [ ] Save geometry changes: `PATCH /aois/{id}`
   - [ ] Add delete confirmation dialog
   - [ ] Implement delete: `DELETE /aois/{id}`
   - [ ] Refresh map after edit/delete
   - [ ] Handle errors (concurrent edits, permission issues)

9. **Map Filtering Controls**
   - [ ] Create FilterSidebar component
   - [ ] Add toggle checkboxes for layer visibility:
     - [ ] Active monitorings
     - [ ] Inactive monitorings
     - [ ] Scenes with alerts
     - [ ] Scenes without alerts
     - [ ] Unprocessed scenes
   - [ ] Add monitoring type filter (multi-select dropdown)
   - [ ] Add date range picker for scenes
   - [ ] Add search input for monitoring name
   - [ ] Update map layers based on filters (reactive)
   - [ ] Persist filter state in URL query params
   - [ ] Add "Reset Filters" button

10. **GeoTIFF Scene Loading**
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

### Monitoring Management

11. **Monitoring List View (`/monitorings`)**
    - [ ] Replace existing Items route with Monitorings route
    - [ ] Create MonitoringList component
    - [ ] Fetch monitorings: `GET /monitorings`
    - [ ] Display table with columns: Name, Type, Status, AOI Count, Scene Count, Alert Count, Last Check, Actions
    - [ ] Add active/inactive toggle switch per row: `PATCH /monitorings/{id}`
    - [ ] Implement row click to navigate to detail page
    - [ ] Add actions menu (View, Edit, Delete)
    - [ ] Add filters (status, type, creation date)
    - [ ] Add search by name
    - [ ] Add sorting (by name, created date, alert count)
    - [ ] Implement pagination (reuse existing components)
    - [ ] Add "Create Monitoring" button
    - [ ] Add loading states and error handling

12. **Monitoring Detail View (`/monitorings/$id`)**
    - [ ] Create monitoring detail route
    - [ ] Fetch monitoring: `GET /monitorings/{id}`
    - [ ] Create header with name, status badge, action buttons
    - [ ] Implement tabs component with 5 tabs
    - [ ] Tab 1 - Overview:
      - [ ] Display monitoring metadata
      - [ ] Show statistics cards
      - [ ] Add mini map with AOIs
      - [ ] List recent alerts (last 10)
    - [ ] Tab 2 - AOIs:
      - [ ] Fetch AOIs: `GET /monitorings/{id}/aois`
      - [ ] Display AOI list with geometries
      - [ ] Show mini map for each AOI
      - [ ] Add "Add AOI" button (opens map in modal)
      - [ ] Add edit/delete actions per AOI
    - [ ] Tab 3 - Scenes:
      - [ ] Fetch scenes: `GET /monitorings/{id}/scenes`
      - [ ] Display scene table with thumbnails
      - [ ] Link to scene detail page
    - [ ] Tab 4 - Interpretations:
      - [ ] Fetch interpretations: `GET /monitorings/{id}/interpretations`
      - [ ] Display interpretation cards
      - [ ] Show alert badge, confidence, date
      - [ ] Link to scene and full interpretation
    - [ ] Tab 5 - Notifications:
      - [ ] Fetch notifications: `GET /monitorings/{id}/notifications`
      - [ ] Display notification table
      - [ ] Show delivery status
    - [ ] Add edit monitoring button (opens form modal)
    - [ ] Add delete monitoring button (with confirmation)
    - [ ] Add export monitoring data button

13. **Edit Monitoring Modal**
    - [ ] Create EditMonitoring component
    - [ ] Load monitoring data into form
    - [ ] Allow editing name, description, monitoring type
    - [ ] Add form validation
    - [ ] Submit: `PATCH /monitorings/{id}`
    - [ ] Update UI on success
    - [ ] Handle errors

14. **Delete Monitoring Confirmation**
    - [ ] Create DeleteMonitoring component
    - [ ] Show warning about cascade delete (AOIs, scenes, interpretations)
    - [ ] Require confirmation (type monitoring name)
    - [ ] Submit: `DELETE /monitorings/{id}`
    - [ ] Navigate back to list on success
    - [ ] Handle errors

### Scenes and Interpretations

15. **Scenes List View (`/scenes`)**
    - [ ] Create scenes list route
    - [ ] Add view toggle (grid/table)
    - [ ] Grid view:
      - [ ] Display scene cards with thumbnails
      - [ ] Show date, monitoring name, status
      - [ ] Add hover effects
    - [ ] Table view:
      - [ ] Display table with date, monitoring, AOI, cloud cover, processing status, alert
      - [ ] Add sortable columns
    - [ ] Fetch scenes: `GET /scenes`
    - [ ] Add filters (date range, monitoring, AOI, processing status, alert)
    - [ ] Add sorting options
    - [ ] Implement pagination
    - [ ] Click card/row to navigate to scene detail
    - [ ] Add loading states and error handling

16. **Scene Detail View (`/scenes/$id`)**
    - [ ] Create scene detail route
    - [ ] Fetch scene: `GET /scenes/{id}`
    - [ ] Display scene metadata (acquisition date, product ID, cloud cover, geometry)
    - [ ] Create full-size image viewer component
    - [ ] Fetch scene signed URL and display image
    - [ ] Add zoom/pan controls for image
    - [ ] Show mini map with scene footprint and AOI overlay
    - [ ] Display processing information
    - [ ] If interpretation exists:
      - [ ] Fetch interpretation: `GET /scenes/{id}/interpretation`
      - [ ] Display full interpretation text
      - [ ] Show confidence score, alert status, monitoring definition
    - [ ] Show related scenes (same AOI, different dates)
    - [ ] Add download buttons (GeoTIFF, PNG, metadata JSON)
    - [ ] Add "View on Map" button
    - [ ] Add "Reprocess" button (admin only)

17. **Interpretations List View (`/interpretations`)**
    - [ ] Create interpretations list route
    - [ ] Fetch interpretations: `GET /interpretations`
    - [ ] Display table with: Monitoring, Scene Date, Summary, Alert Status, Confidence, Created Date, Actions
    - [ ] Truncate interpretation text in table
    - [ ] Add filters (monitoring, alert status, date range, confidence)
    - [ ] Add sorting (date, confidence, monitoring)
    - [ ] Implement pagination
    - [ ] Click row to view full interpretation
    - [ ] Add link to scene detail

18. **Interpretation Detail Modal**
    - [ ] Create InterpretationDetail component
    - [ ] Display full interpretation text
    - [ ] Show confidence score with visual indicator
    - [ ] Display alert status badge
    - [ ] Show scene thumbnail
    - [ ] Show monitoring definition used
    - [ ] Add link to scene detail
    - [ ] Add link to monitoring detail
    - [ ] Display created timestamp

### Notifications and Settings

19. **Notifications List View (`/notifications`)**
    - [ ] Create notifications list route (replace or extend existing)
    - [ ] Fetch notifications: `GET /notifications`
    - [ ] Display table with: Subject, Monitoring, Sent Date, Delivery Status, Actions
    - [ ] Add read/unread indicator
    - [ ] Add filters (read/unread, date range, monitoring, delivery status)
    - [ ] Add "Mark All as Read" button: `PATCH /notifications/mark-all-read`
    - [ ] Add "Bulk Delete" button for old notifications: `DELETE /notifications/bulk-delete`
    - [ ] Implement pagination
    - [ ] Click row to view notification detail
    - [ ] Add mark as read action: `PATCH /notifications/{id}/read`
    - [ ] Add delete action: `DELETE /notifications/{id}`

20. **Notification Preferences in Settings**
    - [ ] Add new "Notifications" tab in settings page
    - [ ] Fetch current preferences: `GET /users/me` (or add preferences endpoint)
    - [ ] Add email notifications enabled toggle
    - [ ] Add frequency selector (immediate, hourly digest, daily digest)
    - [ ] Add alert threshold slider (confidence level)
    - [ ] Add per-monitoring preferences (future: opt-out specific monitorings)
    - [ ] Submit changes: `PATCH /users/me/preferences`
    - [ ] Show success toast on save
    - [ ] Handle errors

21. **Data Export in Settings**
    - [ ] Add "Data Export" tab in settings page
    - [ ] Add export all user data button (GDPR): `GET /users/me/export`
    - [ ] Add export specific monitoring button: `GET /monitorings/{id}/export`
    - [ ] Show download progress indicator
    - [ ] Trigger browser download of JSON file
    - [ ] Add explanatory text about what's included
    - [ ] Handle errors and show user-friendly messages

### Admin Enhancements

22. **Admin System Dashboard**
    - [ ] Create admin dashboard route
    - [ ] Fetch system stats: `GET /admin/stats`
    - [ ] Display statistics cards (total users, monitorings, scenes, interpretations, notifications)
    - [ ] Create recent activity feed
    - [ ] Add error logs viewer (if available from API)
    - [ ] Display background job status: `GET /admin/scheduler/jobs`
    - [ ] Add refresh button
    - [ ] Make responsive

23. **Admin Monitoring Management**
    - [ ] Create admin monitorings route
    - [ ] Fetch all monitorings: `GET /admin/monitorings`
    - [ ] Display table with user email, monitoring name, status, etc.
    - [ ] Add filters (user, status, monitoring type)
    - [ ] Add pause/resume actions: `PATCH /admin/scheduler/jobs/{job_id}/pause|resume`
    - [ ] Add delete action with confirmation
    - [ ] View processing history

24. **Admin Scene Management**
    - [ ] Create admin scenes route
    - [ ] Fetch all scenes: `GET /admin/scenes`
    - [ ] Display table with processing status, errors
    - [ ] Add filter for failed scenes
    - [ ] Add "Reprocess" button: `POST /admin/scenes/{id}/reprocess`
    - [ ] View processing error details
    - [ ] Batch reprocess failed scenes

25. **Admin Scheduler Management**
    - [ ] Create admin scheduler route
    - [ ] Fetch scheduled jobs: `GET /admin/scheduler/jobs`
    - [ ] Display job list with status, last run, next run
    - [ ] Add "Run Now" button: `POST /admin/scheduler/jobs/{job_id}/run`
    - [ ] Add pause/resume buttons
    - [ ] View job execution history
    - [ ] Show job logs (if available)

### Performance and Polish

26. **Performance Optimization**
    - [ ] Implement code splitting for routes (verify TanStack Router lazy loading)
    - [ ] Add lazy loading for map component
    - [ ] Add lazy loading for image viewer
    - [ ] Optimize images (responsive images, lazy loading)
    - [ ] Implement virtual scrolling for long lists if needed
    - [ ] Add debouncing for search inputs
    - [ ] Optimize API data fetching (caching, deduplication via TanStack Query)
    - [ ] Analyze bundle size and reduce if > 500KB gzipped
    - [ ] Test page load performance (target < 3 seconds)
    - [ ] Add loading skeletons for better perceived performance

27. **Accessibility Improvements**
    - [ ] Audit with axe DevTools
    - [ ] Ensure keyboard navigation works for all features
    - [ ] Add ARIA labels where needed
    - [ ] Test with screen reader
    - [ ] Improve focus management
    - [ ] Ensure color contrast meets WCAG 2.1 AA
    - [ ] Add alt text for all images
    - [ ] Use semantic HTML throughout
    - [ ] Add skip links for navigation

28. **Error Handling and UX Polish**
    - [ ] Add error boundary components for route sections
    - [ ] Improve API error messages (user-friendly)
    - [ ] Add retry mechanisms for failed requests
    - [ ] Handle network errors gracefully
    - [ ] Add empty states for all lists
    - [ ] Add loading states for all async operations
    - [ ] Add success toasts for user actions
    - [ ] Add confirmation dialogs for destructive actions
    - [ ] Test error scenarios and edge cases

### PWA and Mobile Support

29. **PWA Configuration**
    - [ ] Create manifest.json with app metadata
    - [ ] Add app icons (multiple sizes)
    - [ ] Set up service worker with Workbox
    - [ ] Implement basic caching strategy (cache-first for static assets)
    - [ ] Add offline fallback page
    - [ ] Add install prompt UI
    - [ ] Test PWA install on Chrome/Edge
    - [ ] Test PWA install on iOS Safari
    - [ ] Test offline functionality

30. **Mobile Optimization**
    - [ ] Audit all pages on mobile devices (iOS/Android)
    - [ ] Improve touch targets (min 44x44px)
    - [ ] Optimize map touch gestures
    - [ ] Ensure tables are responsive (horizontal scroll or card layout)
    - [ ] Test forms on mobile keyboards
    - [ ] Optimize image sizes for mobile
    - [ ] Test performance on 3G network
    - [ ] Ensure nav menu works on mobile
    - [ ] Test drawer/modal UX on mobile

### End-to-End Testing

31. **E2E Test Suite with Playwright**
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
- [ ] Use high-quality satellite imagery examples in landing page
- [ ] Test landing page load performance (target < 3 seconds)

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
