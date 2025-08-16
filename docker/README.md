# Docker Infrastructure

Docker Compose configurations and related infrastructure files for the Skyglass platform.

## Files

- **`docker-compose.yml`** - Development environment with all services
- **`docker-compose.prod.yml`** - Production deployment configuration
- **`docker-compose.test.yml`** - Testing environment for CI/CD
- **`.env.example`** - Example environment variables
- **`init-scripts/`** - Database initialization and setup scripts

## Development

```bash
# Start all services for development
docker compose -f docker/docker-compose.yml up -d

# Start with hot reload for development
docker compose -f docker/docker-compose.yml up -d --build
```

## Production

```bash
# Deploy to production
docker compose -f docker/docker-compose.prod.yml up -d
```

## Services

- **PostgreSQL + PostGIS**: Database with spatial extensions
- **Redis**: Message queue and caching
- **backend_api**: FastAPI service
- **image_fetcher**: Satellite imagery acquisition
- **scene_interpreter**: LLM-based analysis
- **notification_service**: Alert delivery
- **frontend**: React/Next.js web app
- **Nginx**: Reverse proxy and static file serving (production)

## Environment Variables

Copy `docker/.env.example` to `docker/.env` and configure:

- Database credentials
- Redis configuration
- Object storage keys (Hetzner)
- LLM API keys (OpenAI, Anthropic)
- Email service keys (Resend)
- JWT secrets
