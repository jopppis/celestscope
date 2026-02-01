# CelestScope Frontend Requirements

## Overview

The CelestScope frontend is a React-based Progressive Web Application (PWA) that provides a user-friendly interface for satellite imagery monitoring. The application consists of a public landing page and an authenticated dashboard for monitoring management.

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

- Run lint with: `make frontend-lint`
- Build with: `make frontend-build`
- Run tests with: `make frontend-test`
- Type check with: `make frontend-type-check`
- Generate frontend client with: `make generate-client`. Do not manually generate the frontend client.
- See [docs/frontend/styling-system.md](docs/frontend/styling-system.md) for the styling system.

## Components

### Landing Page (Public)

**Purpose**: Convince new visitors why they should use CelestScope

**Design Notes**:

- Should be visually appealing with satellite imagery examples
- Fast loading, minimal dependencies
- SEO-optimized
- Accessible route at `/` for non-authenticated users (authenticated users redirect to dashboard)

### Dashboard (Authenticated)

#### Overview Page (`/`)

**Purpose**: Quick summary of user's monitoring activities


#### Map View (`/map`)

**Purpose**: Interactive map for visualizing and managing AOIs and scenes

**Technology Choice**: **MapLibre GL JS**
**Drawing Tool**: **@mapbox/mapbox-gl-draw**

**Features**:

1. AOI Visualization
2. Creating Monitorings
3. Map Controls

#### Monitoring List View (`/monitorings`)

**Purpose**: List and manage all monitorings

#### Monitoring Detail View (`/monitorings/:id`)

**Purpose**: Detailed view and management of single monitoring

#### Scene List View (`/scenes`)

**Purpose**: List and manage all scenes

#### Scene Detail View (`/scenes/:id`)

**Purpose**: Detailed view of single scene

#### Alert List View (`/alerts`)

**Purpose**: List and manage all alerts

#### Settings Page (`/settings`)

**Purpose**: Manage user settings

#### Admin Pages (`/admin/*`)

**Purpose**: Manage administration tasks

### Mobile/PWA Support

**Purpose**: Support mobile devices in absence of an app

### Performance Requirements

- Fast loading, good performance score in Lighthouse audits
- Fast processing of monitorings yielding small operational costs

### Accessibility Requirements

**Purpose**: Support users with disabilities

### Error Handling

**Purpose**: Handle errors gracefully

### Security

**Purpose**: Secure the application

## Design System

See [docs/frontend/styling-system.md](docs/frontend/styling-system.md)

## Testing Strategy

### Unit Tests

### Unit Tests

- Implemented using **Vitest**.
- Run with `make frontend-test`.

### E2E Tests (Playwright)

- Planned.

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
- Historical scene comparison
- Time-lapse generation
