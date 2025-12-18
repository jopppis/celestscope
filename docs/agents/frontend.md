# Skyglass Frontend Requirements

> **Note**: This document describes the functional and technical requirements for the Skyglass frontend. For the detailed implementation plan with tasks and progress tracking, see [implementation_plan.md](implementation_plan.md).

## Overview

The Skyglass frontend is a React-based Progressive Web Application (PWA) that provides a user-friendly interface for satellite imagery monitoring. The application consists of a public landing page and an authenticated dashboard for monitoring management.

## Technical Stack

- **Framework**: React + TypeScript + Vite
- **Routing**: TanStack Router
- **State Management**: TanStack Query
- **UI Framework**: Chakra UI v3
- **Forms**: React Hook Form
- **HTTP Client**: Axios
- **Testing**: Playwright
- **Linting**: Biome

## Development Guidelines

- Run lint with: `npm run lint`
- Build with: `npm run build`
- See [docs/frontend/styling-system.md](docs/frontend/styling-system.md) for the styling system.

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
- Statistics cards
- Recent alerts list
- Recent scenes list
- Active monitorings overview with status
- Quick actions (Create Monitoring, View Map)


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
- ESRI World Imagery for aerial imagery
- Option to toggle between street and satellite view

**Features**:

1. AOI Visualization
2. Creating Monitorings
3. Map Controls

#### 2.3 Monitoring List View (`/monitorings`)

**Purpose**: List and manage all monitorings

**Features**:

- Table view with monitoring information
- Pagination
- Filters
- Search
- Sort
- Click row to navigate to monitoring detail page

#### 2.4 Monitoring Detail View (`/monitorings/:id`)

**Purpose**: Detailed view of single monitoring

**Components**:
- Header with monitoring name, status, actions
- Tabs:
  1. **Overview**:
     - Monitoring metadata
     - Statistics
     - Mini map showing AOIs
     - Recent alerts
  2. **AOIs**:
     - List of AOIs with geometries
     - Add/Delete AOI
     - Mini map for each AOI
  3. **Scenes**:
     - Table of scenes for this monitoring
     - Thumbnail, date, cloud cover, processing status etc.
     - Link to scene details view
  4. **Interpretations**:
     - List of interpretations
     - Interpretation text, confidence, alert status etc.
     - Link to source scene
  5. **Notifications**:
     - Notifications sent for this monitoring
     - Delivery status
     - Link to source scene

**Actions**:

- Edit monitoring settings
- Add AOI
- Pause/Resume monitoring
- Delete monitoring
- Export monitoring data

#### 2.6 Scene Detail View (`/scenes/:id`)

**Purpose**: Detailed view of single scene

**Components**:

- Scene metadata (acquisition date, product ID, cloud cover, geometry etc.)
- Scene image viewer
- Map showing scene footprint and AOI
- Processing information (timestamp, status)
- Interpretation (if available):
  - Full interpretation text
  - Confidence score
  - Alert status
  - Monitoring definition used

**Actions**:

- View scene on map
- View interpretation


#### 2.9 Settings Page (`/settings`)

**Features**:

- User profile (name, email)
- Change password
- Account deletion
- Appearance (dark mode)
- Notification Preferences
- Data Export

#### 2.10 Admin Pages (`/admin/*`)

**Features**:

- System Dashboard
- User Management
- Monitoring Management
- Scene Management
- Scheduler Management

### 3. Mobile/PWA Support

**Requirements**:

- Responsive design for all pages (mobile-first approach)
- Service worker for offline support (basic caching)
- Web app manifest (manifest.json)
- Install prompt for PWA
- Touch-friendly map interactions
- Optimized for small screens
- Push notifications

### 4. Performance Requirements

- Fast loading, good performance score in Lighthouse audits

### 5. Accessibility Requirements

- WCAG 2.1 Level AA compliance
- Keyboard navigation
- Screen reader support
- Focus management
- ARIA labels
- Color contrast compliance
- Alt text for images

### 6. Error Handling

- Graceful error messages for API failures
- Network error handling
- Form validation errors
- Map rendering errors
- Image loading errors
- Retry mechanisms for failed requests
- Error boundary components

### 7. Security

- XSS prevention (React escapes by default, check for dangerouslySetInnerHTML and non React components)
- CSRF protection (via JWT)
- Secure token storage (localStorage, consider httpOnly cookies future)
- Rate limiting feedback
- Secure API communication (HTTPS)
- Content Security Policy headers
- Input sanitization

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

- Login flow
- Signup flow
- User settings
- Create monitoring flow
- View scenes on map
- Filter and search
- Admin workflows

## Deployment

- Deployed via Docker Compose

## Success Metrics

- User engagement: Daily active users, session duration
- Feature usage: Monitorings created, scenes viewed, alerts triggered
- Performance: Page load times, API response times
- Errors: Error rate, user-reported issues
- Mobile usage: Mobile vs desktop traffic

## Future Enhancements

- Mobile apps (React Native)
- Advanced analytics and reporting
- Custom alert logic (beyond LLM interpretation)
- Integration with third-party services (Slack, Discord, etc.)
- API key management for programmatic access
- Webhook notifications
- Historical scene comparison
- Time-lapse generation
- Multi-user organizations/teams
