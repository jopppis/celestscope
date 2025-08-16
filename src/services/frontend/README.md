# Frontend Service

React/Vite web application providing the user interface for the Skyglass platform.

## Responsibilities

- User authentication and signup flows
- Interactive AOI drawing with map integration
- Natural language monitoring wizard
- Monitoring dashboard and alert history
- User settings and notification preferences
- Mobile-responsive design

## Key Features

- React/Vite with TypeScript
- Interactive mapping with Leaflet/MapBox/OpenLayers/Maplibre
- GraphQL client integration with the backend API
- Progressive Web App (PWA) support
- Responsive design for mobile compatibility
- Real-time updates for monitoring status

## Structure

```
frontend/
├── src/
│   ├── components/   # Reusable UI components
│   ├── pages/        # React/Vite pages and routes
│   ├── hooks/        # Custom React hooks
│   ├── utils/        # Frontend utilities
│   ├── graphql/      # GraphQL queries and mutations
│   ├── types/        # TypeScript type definitions
│   └── styles/       # CSS/styled-components
├── public/           # Static assets
├── tests/
├── Dockerfile
├── package.json
└── vite.config.js
```
