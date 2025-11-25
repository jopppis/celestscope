# Skyglass Frontend Requirements

## Overview

The Skyglass frontend is a React-based Progressive Web Application (PWA) that provides a user-friendly interface for satellite imagery monitoring. The application consists of a public landing page and an authenticated dashboard for monitoring management.

## Technical Stack (Existing)

- **Framework**: React 18 + TypeScript + Vite
- **Routing**: TanStack Router v1.19.1
- **State Management**: TanStack Query v5.28.14
- **UI Framework**: Chakra UI v3.8.0
- **Forms**: React Hook Form 7.49.3
- **HTTP Client**: Axios 1.9.0
- **Testing**: Playwright
- **Linting**: Biome

## Already Implemented Features

- Authentication flow (login, signup, password reset)
- Protected routes with JWT authentication
- Responsive layout with Navbar and Sidebar
- User settings (profile, password change, account deletion, appearance)
- Admin section (for superusers)
- Items CRUD (template placeholder to be replaced)
- API client auto-generated from OpenAPI spec
- Dark mode support
- Pagination components
- Error handling and toast notifications

## Required Features

### 1. Landing Page (Public)

**Purpose**: Convince new visitors why they should use Skyglass

**Requirements**:
- Compelling hero section explaining the value proposition
- Key features showcase with visual examples
- Use case examples (construction monitoring, agriculture, forestry, disaster response)
- How it works section (3-4 step process)
- Pricing tiers (FREE, PRO, ENTERPRISE)
- Call-to-action buttons (Sign Up, Get Started)
- Responsive design for mobile and desktop
- Links to documentation, blog, support
- Footer with legal links (Privacy Policy, Terms of Service)

**Design Notes**:
- Should be visually appealing with satellite imagery examples
- Fast loading, minimal dependencies
- SEO-optimized
- Accessible route at `/` for non-authenticated users (authenticated users redirect to dashboard)

### 2. Dashboard (Authenticated)

#### 2.1 Overview Page (`/`)

**Purpose**: Quick summary of user's monitoring activities

**Components**:
- Welcome message with user name
- Statistics cards:
  - Total monitorings (active/inactive count)
  - Total AOIs
  - Total scenes processed
  - Alerts triggered (last 7 days, last 30 days)
  - Notifications sent
- Recent alerts list (last 5-10)
- Recent scenes list (last 5-10 with thumbnails)
- Active monitorings overview with status
- Quick actions (Create Monitoring, View Map, View Notifications)

**Data Fetching**:
- Use existing `GET /users/me/stats` endpoint
- Use existing `GET /users/me/monitorings/summary` endpoint
- Fetch recent interpretations with `GET /interpretations?limit=10&alert_triggered=true`
- Fetch recent scenes with `GET /scenes?limit=10`

#### 2.2 Map View (`/map`)

**Purpose**: Interactive map for visualizing and managing AOIs and scenes

**Technology Choice**: **MapLibre GL JS**
- Free and open-source (no API keys needed)
- Excellent WebGL performance for satellite imagery
- Native GeoJSON support
- Raster tile support for displaying scenes
- Active maintenance and modern API

**Drawing Tool**: **@maplibre/maplibre-gl-geocoder** and **@mapbox/mapbox-gl-draw** (compatible with MapLibre)
- Polygon drawing for AOIs
- Edit existing geometries
- Validation (max area, valid polygons)

**Base Map Options**:
- OpenStreetMap tiles (free)
- Satellite tiles from publicly available sources
- Option to toggle between street and satellite view

**Features**:

1. **AOI Visualization**:
   - Display all user's monitoring AOIs as polygons on map
   - Color-code by monitoring status (active=green, inactive=gray)
   - Different colors/patterns for different monitoring types
   - Click on AOI to show popup with:
     - Monitoring name and description
     - Monitoring type
     - Creation date
     - Number of scenes processed
     - Number of alerts triggered
     - Actions: Edit, Delete, View Monitoring Details

2. **Scene Visualization**:
   - Display scene footprints as polygons
   - Color-code by processing status:
     - Processed with alert = red
     - Processed without alert = green
     - Not processed = yellow
   - Click on scene to show popup with:
     - Acquisition date and time
     - Cloud cover percentage
     - Processing status
     - Interpretation summary (if available)
     - Actions: View Full Scene, View Interpretation, Download GeoTIFF
   - Load scene as overlay on map (COG/Cloud Optimized GeoTIFF)
   - Scene thumbnail preview in popup

3. **Creating Monitorings**:
   - Button: "Create New Monitoring"
   - Opens multi-step wizard in modal/drawer:
     - Step 1: Basic Info (name, description)
     - Step 2: Select Monitoring Type (dropdown with descriptions)
     - Step 3: Draw AOI on map
       - Validation: max 1000 sq km (configurable by user tier)
       - Show area calculation in real-time
       - Allow editing geometry
     - Step 4: Review and confirm
   - After creation, zoom to new AOI

4. **Adding AOIs to Existing Monitoring**:
   - Select existing monitoring from dropdown
   - Click "Add AOI"
   - Draw new polygon on map
   - Validate and save

5. **Editing/Deleting**:
   - Click on AOI, select "Edit Geometry"
   - Modify polygon points
   - Save or cancel
   - Delete with confirmation dialog
   - Option to delete monitoring (cascades to all AOIs)

6. **Filtering**:
   - Toggle layers on/off:
     - Active monitorings
     - Inactive monitorings
     - Scenes with alerts
     - Scenes without alerts
     - Unprocessed scenes
   - Filter by monitoring type
   - Filter by date range
   - Search by monitoring name
   - Filter by alert status

7. **Map Controls**:
   - Zoom in/out
   - Reset view (fit all AOIs)
   - Geolocation (zoom to user location)
   - Layer switcher (street/satellite)
   - Fullscreen toggle
   - Draw tools (polygon, edit, delete)
   - Measure tool (optional)

8. **GeoTIFF Visualization**:
   - When user clicks "View Scene", fetch signed URL
   - Load Cloud Optimized GeoTIFF (COG) to map
   - Use libraries like `geotiff.js` and `plotty` for rendering
   - Allow opacity adjustment
   - Allow band selection (for multi-band imagery)
   - Show legend/color scale
   - Compare mode (before/after scenes)

**Performance Considerations**:
- Cluster markers when zoomed out (for many AOIs)
- Lazy load scene data (only fetch when needed)
- Use vector tiles if AOI count is very high
- Implement debouncing for map interactions
- Progressive loading of GeoTIFF tiles

#### 2.3 Monitoring List View (`/monitorings`)

**Purpose**: List and manage all monitorings

**Features**:
- Table view with columns:
  - Name
  - Monitoring Type
  - Status (Active/Inactive toggle)
  - AOI Count
  - Scene Count
  - Alert Count
  - Last Check Time
  - Actions (View, Edit, Delete)
- Pagination (reuse existing components)
- Filters: status, monitoring type, creation date
- Search by name
- Sort by: name, created date, alert count
- Bulk actions: activate/deactivate, delete
- Click row to navigate to monitoring detail page

**Actions**:
- Create New Monitoring (opens wizard)
- Edit monitoring (name, description, type)
- Toggle active/inactive
- Delete with confirmation
- Export monitoring data

#### 2.4 Monitoring Detail View (`/monitorings/:id`)

**Purpose**: Detailed view of single monitoring

**Components**:
- Header with monitoring name, status, actions
- Tabs:
  1. **Overview**:
     - Monitoring metadata (name, description, type, created date)
     - Statistics (scenes processed, alerts triggered)
     - Mini map showing AOIs
     - Recent alerts
  2. **AOIs**:
     - List of AOIs with geometries
     - Add/Edit/Delete AOI
     - Mini map for each AOI
  3. **Scenes**:
     - Table of scenes for this monitoring
     - Thumbnail, date, cloud cover, processing status
     - Link to full scene view
  4. **Interpretations**:
     - List of interpretations
     - Interpretation text, confidence, alert status
     - Link to source scene
  5. **Notifications**:
     - Notifications sent for this monitoring
     - Delivery status
     - Email preview

**Actions**:
- Edit monitoring settings
- Add AOI
- Pause/Resume monitoring
- Delete monitoring
- Export monitoring data

#### 2.5 Scenes List View (`/scenes`)

**Purpose**: Browse all scenes across all monitorings

**Features**:
- Grid or table view (toggle)
- Grid view: cards with thumbnail, date, monitoring name, status
- Table view: detailed columns (date, monitoring, AOI, cloud cover, processing status, alert)
- Filters: date range, monitoring, AOI, processing status, alert status
- Sort by: acquisition date, processing date, cloud cover
- Pagination
- Click to view scene detail

#### 2.6 Scene Detail View (`/scenes/:id`)

**Purpose**: Detailed view of single scene

**Components**:
- Scene metadata (acquisition date, product ID, cloud cover, geometry)
- Full-size scene image viewer
- Map showing scene footprint and AOI
- Processing information (timestamp, status)
- Interpretation (if available):
  - Full interpretation text
  - Confidence score
  - Alert status
  - Monitoring definition used
- Related scenes (same AOI, different dates)
- Download options (GeoTIFF, PNG, metadata JSON)

**Actions**:
- View on map
- Download scene
- Reprocess (admin only)
- View interpretation
- View related scenes

#### 2.7 Interpretations List View (`/interpretations`)

**Purpose**: Browse all interpretations across all monitorings

**Features**:
- Table view with columns:
  - Monitoring Name
  - Scene Date
  - Interpretation Summary (truncated)
  - Alert Status
  - Confidence
  - Created Date
  - Actions (View, View Scene)
- Filters: monitoring, alert status, date range, confidence
- Sort by: date, confidence, monitoring
- Pagination
- Click to view full interpretation

#### 2.8 Notifications List View (`/notifications`)

**Purpose**: View notification history

**Features**:
- Table view with columns:
  - Subject
  - Monitoring
  - Sent Date
  - Delivery Status
  - Actions (View, Mark as Read, Delete)
- Filters: read/unread, date range, monitoring, delivery status
- Mark all as read button
- Bulk delete old notifications
- Pagination
- Click to view full notification

#### 2.9 Settings Page (`/settings`)

**Already Implemented**:
- User profile (name, email)
- Change password
- Account deletion
- Appearance (dark mode)

**Need to Add**:
- **Notification Preferences** tab:
  - Email notifications enabled (toggle)
  - Notification frequency (immediate, hourly digest, daily digest)
  - Alert threshold (notify only for high confidence alerts)
  - Monitoring-specific preferences
- **Data Export** tab:
  - Export all user data (GDPR)
  - Export monitoring data
  - Export scenes/interpretations
  - Download buttons with progress indicators
- **API Keys** tab (future):
  - Generate API keys for programmatic access
  - View/revoke keys

#### 2.10 Admin Pages (`/admin/*`)

**Already Implemented**: Admin user management

**Need to Add**:
- **System Dashboard**:
  - System statistics (total users, monitorings, scenes, interpretations)
  - Recent activity
  - Error logs
  - Background job status
- **Monitoring Management**:
  - List all monitorings across all users
  - Pause/resume/delete any monitoring
  - View processing history
- **Scene Management**:
  - List all scenes with processing status
  - Reprocess failed scenes
  - View processing errors
- **Scheduler Management**:
  - List scheduled jobs
  - Manually trigger jobs
  - Pause/resume jobs
  - View job execution history

### 3. Mobile/PWA Support

**Requirements**:
- Responsive design for all pages (mobile-first approach)
- Service worker for offline support (basic caching)
- Web app manifest (manifest.json)
- Install prompt for PWA
- Touch-friendly map interactions
- Optimized for small screens
- Push notifications (future)

**Testing**:
- Test on iOS Safari, Android Chrome
- Test offline functionality
- Test install flow
- Test touch gestures on map

### 4. Performance Requirements

- Initial page load: < 3 seconds
- Time to interactive: < 5 seconds
- Bundle size: < 500KB (gzipped) for initial load
- Code splitting for routes
- Lazy loading for heavy components (map, image viewer)
- Image optimization (responsive images, lazy loading)
- Efficient API data fetching (caching, deduplication)
- Debounced search inputs
- Virtual scrolling for long lists (if needed)

### 5. Accessibility Requirements

- WCAG 2.1 Level AA compliance
- Keyboard navigation for all features
- Screen reader support
- Focus management
- ARIA labels where needed
- Color contrast compliance
- Alt text for images
- Semantic HTML

### 6. Error Handling

- Graceful error messages for API failures
- Network error handling
- Form validation errors
- Map rendering errors
- Image loading errors
- Retry mechanisms for failed requests
- Error boundary components
- Logging errors to backend (future)

### 7. Security

- XSS prevention (React escapes by default, but validate for dangerouslySetInnerHTML)
- CSRF protection (via JWT)
- Secure token storage (localStorage, consider httpOnly cookies future)
- Rate limiting feedback
- Secure API communication (HTTPS)
- Content Security Policy headers
- Input sanitization

## Implementation Priorities

### Phase 1: Core Infrastructure (Current)
- [x] Authentication pages
- [x] Dashboard layout
- [x] User settings
- [x] API client generation

### Phase 2: Map and Monitoring Management (Next)
- [ ] Landing page
- [ ] Enhanced overview dashboard
- [ ] Map view with MapLibre GL
- [ ] AOI drawing and editing
- [ ] Monitoring wizard
- [ ] Monitoring list and detail views

### Phase 3: Scene and Interpretation Views
- [ ] Scenes list and detail views
- [ ] Scene image viewer with GeoTIFF support
- [ ] Interpretations list and detail views
- [ ] Notifications list view

### Phase 4: Enhanced Features
- [ ] Advanced filtering and search
- [ ] Data export UI
- [ ] Admin enhancements
- [ ] Performance optimizations

### Phase 5: PWA and Mobile
- [ ] Service worker
- [ ] Offline support
- [ ] PWA install flow
- [ ] Mobile optimization
- [ ] Touch gesture support

## Design System

### Color Palette
- Primary: To be defined (blue/green for satellite/earth theme)
- Alert: Red (#E53E3E)
- Success: Green (#38A169)
- Warning: Yellow (#D69E2E)
- Info: Blue (#3182CE)
- Background: Use Chakra's semantic tokens

### Typography
- Use Chakra UI's default typography
- Headings: Clear hierarchy
- Body text: Readable (16px minimum)

### Spacing
- Use Chakra's spacing scale
- Consistent padding/margins
- Responsive spacing

### Components
- Reuse Chakra UI components
- Custom components in `/components`
- Shared UI components in `/components/ui`

## Third-Party Libraries to Add

### Map and Geospatial
- `maplibre-gl` (^3.x) - Core mapping library
- `@mapbox/mapbox-gl-draw` (^1.x) - Drawing tools (compatible with MapLibre)
- `@turf/turf` (^7.x) - Geospatial operations (area calculation, validation)
- `geotiff` (^2.x) - GeoTIFF parsing
- `plotty` (^4.x) - Raster rendering

### Visualization
- `recharts` (^2.x) - Charts for statistics (optional)

### Utilities
- `date-fns` (^3.x) - Date formatting (if not already using)
- `clsx` or `classnames` - Conditional class names

## File Structure

```
src/
├── client/              # Generated API client
├── components/
│   ├── Common/          # Navbar, Sidebar, etc.
│   ├── ui/              # Reusable UI components
│   ├── Map/             # Map-related components
│   │   ├── MapView.tsx
│   │   ├── AOILayer.tsx
│   │   ├── SceneLayer.tsx
│   │   ├── DrawControls.tsx
│   │   └── MapControls.tsx
│   ├── Monitoring/      # Monitoring components
│   │   ├── MonitoringWizard.tsx
│   │   ├── MonitoringList.tsx
│   │   ├── MonitoringCard.tsx
│   │   ├── AddMonitoring.tsx
│   │   ├── EditMonitoring.tsx
│   │   └── DeleteMonitoring.tsx
│   ├── Scene/           # Scene components
│   │   ├── SceneList.tsx
│   │   ├── SceneCard.tsx
│   │   ├── SceneViewer.tsx
│   │   └── SceneDetail.tsx
│   ├── Interpretation/  # Interpretation components
│   │   ├── InterpretationList.tsx
│   │   └── InterpretationDetail.tsx
│   ├── Notification/    # Notification components
│   │   ├── NotificationList.tsx
│   │   └── NotificationItem.tsx
│   ├── Landing/         # Landing page components
│   │   ├── Hero.tsx
│   │   ├── Features.tsx
│   │   ├── HowItWorks.tsx
│   │   └── Pricing.tsx
│   └── Admin/           # Admin components (extend existing)
├── hooks/               # Custom hooks
│   ├── useAuth.ts       # Existing
│   ├── useMap.ts        # Map state management
│   ├── useMonitorings.ts
│   ├── useScenes.ts
│   └── useNotifications.ts
├── routes/              # TanStack Router routes
│   ├── __root.tsx
│   ├── index.tsx        # Landing page (public)
│   ├── login.tsx
│   ├── signup.tsx
│   ├── _layout.tsx      # Authenticated layout
│   └── _layout/
│       ├── index.tsx    # Dashboard overview
│       ├── map.tsx      # Map view
│       ├── monitorings.tsx
│       ├── monitorings.$id.tsx
│       ├── scenes.tsx
│       ├── scenes.$id.tsx
│       ├── interpretations.tsx
│       ├── notifications.tsx
│       ├── settings.tsx
│       └── admin/
├── utils/               # Utility functions
│   ├── geospatial.ts    # Geometry validation, area calculation
│   ├── formatting.ts    # Date, number formatting
│   └── api.ts           # API helpers
├── types/               # TypeScript types (if not generated)
└── main.tsx             # Entry point
```

## Testing Strategy

### Unit Tests
- Component tests with React Testing Library
- Hook tests
- Utility function tests
- Aim for >80% coverage

### Integration Tests
- API integration tests
- Form submission flows
- Authentication flows

### E2E Tests (Playwright)
- [x] Login flow (existing)
- [x] Signup flow (existing)
- [x] User settings (existing)
- [ ] Create monitoring flow
- [ ] View scenes on map
- [ ] Filter and search
- [ ] Admin workflows

## Deployment

- Build: `npm run build`
- Preview: `npm run preview`
- Serve via Nginx (existing Dockerfile)
- Environment variables:
  - `VITE_API_URL` - Backend API URL

## Open Questions

1. Do we need real-time updates (WebSockets) for new scenes/interpretations?
   - Decision: Start with polling, add WebSockets later if needed
2. Should landing page be server-rendered for SEO?
   - Decision: Start with SPA, consider SSR later if needed
3. Map tile server - which provider?
   - Decision: Start with OpenStreetMap tiles, add satellite option later
4. Image size limits for GeoTIFF rendering?
   - Decision: Test with real data, implement chunked loading if needed
5. Offline support scope?
   - Decision: Basic caching for UI, no offline scene processing

## Success Metrics

- User engagement: Daily active users, session duration
- Feature usage: Monitorings created, scenes viewed, alerts triggered
- Performance: Page load times, API response times
- Errors: Error rate, user-reported issues
- Mobile usage: Mobile vs desktop traffic

## Future Enhancements

- Mobile apps (React Native)
- Real-time collaboration (multiple users on same monitoring)
- Advanced analytics and reporting
- Custom alert logic (beyond LLM interpretation)
- Integration with third-party services (Slack, Discord, etc.)
- API key management for programmatic access
- Webhook notifications
- Historical scene comparison
- Time-lapse generation
- Multi-user organizations/teams
