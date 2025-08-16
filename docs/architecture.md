# Skyglass Architecture

## High-Level View

The platform follows a classic event-driven microservice architecture deployed via Docker Compose. Each component focuses on a single responsibility and communicates via asynchronous queues (e.g. Redis Streams) and shared storage (object store + relational DB).

```mermaid
flowchart TD
    subgraph User Land
        UI["Web / Mobile UI"]
    end

    UI -->|GraphQL / REST| API[Backend API]

    API <--> DB[(PostGIS)]

    Fetcher[Image Fetcher] --> MQ((Message Queue))
    Fetcher -->|pre-processed image| Store[(Object Storage)]
    Fetcher <--> DB

    MQ <--> LLM[Scene Interpreter LLM]
    DB <--> LLM
    Store -->|pre-processed image| LLM

    MQ --> Notifier[Notification Service]
    DB <--> Notifier
    Notifier --> RC(Email / Webhooks / …)
```

## Component Summary

1. **Backend API & Auth**
   - CRUD for AOIs and monitoring jobs.
   - Issues JWT tokens for downstream services.

2. **Image Fetcher**
   - Polls imagery catalogues (Copernicus Data Space Ecosystem, Planet API, etc.) on a rolling basis for AOIs required by users.
   - Fetches images from the provider.
   - Does cloud masking using SCL.
   - (Later) Super-resolution model (e.g. Swin-IR).
   - Stores the processed images in the object store.
   - Stores the metadata in the database.
   - Emits `NEW_IMAGE_AVAILABLE` events.

3. **Scene Interpreter (LLM)**
   - Prompt-engineering around a vision-language model (e.g. GPT-4o, Claude 4) to tell if a monitored thing has happened in JSON strictly following a schema.
   - Supports natural-language monitoring definitions and converts them to structured monitoring rules.
   - Can optionally receive the SCL layer to augment the understanding of the image surroundings.
   - Stores the results in the database.
   - Emits `NEW_IMAGE_INTERPRETED` events.

4. **Notification Service**
   - Checks the interpreter output.
   - Sends templated emails via Resend integration if LLM-based detection is observed.
   - Includes rate-limit safeguards and user notification preferences.

## Data Model (simplified)

```text
users(id, email, …)
monitorings(id, user_id FK, aoi_geom, detector_type, parameters, created_at, valid_until, valid_after_detection)
images(id, provider, acquired_at, footprint_geom, cloud_cover, path, …)
scenes(id, image_id FK, monitoring_id FK, footprint_geom, cloud_cover, path, …)
interpretations(id, scene_id FK, monitoring_id FK, llm_json, detected, created_at)
notifications(id, interpretation_id FK, sent_at, created_at)
```

Geometries use SRID = 4326 for consistency.

## Database Migration Strategy

The project uses **Alembic** for database schema versioning and migrations, providing:

- **Version Control**: All schema changes tracked with migration files
- **Team Collaboration**: Merge-safe database evolution
- **Production Safety**: Tested rollback capabilities and transactional migrations
- **PostGIS Support**: Spatial-aware migrations for geometry columns and indices

### Migration Structure
```
backend-api/
├── alembic/
│   ├── versions/           # Migration files (001_initial.py, 002_add_monitoring.py, ...)
│   ├── env.py             # Alembic environment configuration
│   └── alembic.ini        # Migration settings
└── app/
    ├── models/            # SQLAlchemy models
    └── database.py        # Database connection
```

### Migration Workflow
```bash
# Development: Create new migration
alembic revision --autogenerate -m "Add new feature"

# Apply migrations
alembic upgrade head

# Rollback if needed
alembic downgrade -1
```

### Production Deployment
Migrations run automatically on application startup via Docker health checks ensuring database readiness before service initialization.

## Technology Stack

| Concern | Technology |
|---------|------------|
| **Deployment** | Docker Compose |
| **Compute Platform** | Hetzner Cloud |
| **Object Storage** | Hetzner Cloud S3-compatible |
| **API / Business Logic** | FastAPI |
| **Database** | PostgreSQL + PostGIS |
| **Database Migrations** | Alembic |
| **Message Queue** | Redis Streams |
| **Web Server** | Nginx |
| **LLM Access** | OpenAI API / Alternatives |
| **Email** | Resend |
| **CI/CD** | GitHub Actions |
| **Frontend** | Vite + React + React Router |

## Deployment Architecture

### Infrastructure Setup

**Primary Server: Hetzner Cloud**
- Location: eu-something
- Size: CX22

**Object Storage: Hetzner Cloud**
- S3-compatible storage for satellite imagery
- European data residency

### Docker Compose Configuration

```yaml
services:
  api:
    build: ./backend-api
    container_name: skyglass-api
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://skyglass:secure_password@db:5432/skyglass
      - REDIS_URL=redis://redis:6379
      - ENVIRONMENT=production
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
    restart: unless-stopped

  fetcher:
    build: ./image-fetcher
    container_name: skyglass-fetcher
    environment:
      - DATABASE_URL=postgresql://skyglass:secure_password@db:5432/skyglass
      - REDIS_URL=redis://redis:6379
      - COPERNICUS_USER=${COPERNICUS_USER}
      - COPERNICUS_PASSWORD=${COPERNICUS_PASSWORD}
      - S3_ENDPOINT=${HETZNER_S3_ENDPOINT}
      - S3_BUCKET=skyglass-imagery
    depends_on:
      - db
      - redis
    restart: unless-stopped

  interpreter:
    build: ./scene-interpreter
    container_name: skyglass-interpreter
    environment:
      - DATABASE_URL=postgresql://skyglass:secure_password@db:5432/skyglass
      - REDIS_URL=redis://redis:6379
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    depends_on:
      - db
      - redis
    restart: unless-stopped

  notifier:
    build: ./notification-service
    container_name: skyglass-notifier
    environment:
      - DATABASE_URL=postgresql://skyglass:secure_password@db:5432/skyglass
      - REDIS_URL=redis://redis:6379
      - SMTP_SERVER=smtp.resend.com
      - SMTP_USER=${RESEND_USER}
      - SMTP_PASSWORD=${RESEND_PASSWORD}
    depends_on:
      - db
      - redis
    restart: unless-stopped

  db:
    image: postgis/postgis:17.5
    container_name: skyglass-db
    environment:
      - POSTGRES_DB=skyglass
      - POSTGRES_USER=skyglass
      - POSTGRES_PASSWORD=secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U skyglass -d skyglass"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  redis:
    image: redis:8-alpine
    container_name: skyglass-redis
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    container_name: skyglass-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - api
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

## Security & Privacy

- **No US cloud ties**: Servers and storage in Europe by European providers
- **GDPR Compliance**: All user AOIs and results are private by default
- **Signed URLs**: Imagery access with expiration
- **Minimal PII**: Only email addresses stored
- **Encrypted Storage**: SSL/TLS for all communications

## Scaling Strategy

### Phase 1: MVP (Current Architecture)
- Single server deployment
- All services containerized
- Cost: ~€10/month

### Phase 2: Horizontal Scaling
- Split services across multiple VMs
- Load balancer for API
- Separate database server

### Phase 3: Advanced Scaling
- Consider managed Kubernetes when complexity increases
- Multi-region deployment for global users
- Advanced monitoring and alerting

## Cost Structure

```
Monthly Costs:
├── Hetzner Cloud VM (CX22):              €10.00
├── Hetzner Cloud Object Storage (1TB):   €6.00
├── Domain registration:                  €1.00
├── SSL Certificate:                      Free (Let's Encrypt)
└── Total:                                €17.00/month
```

## Operational Procedures

### Deployment
```bash
# Initial deployment
docker compose up -d

# Updates
git pull origin main
docker compose build [service]
docker compose up -d [service]
```

### Monitoring
```bash
# Service status
docker compose ps

# Logs
docker compose logs -f [service]

# Resource usage
docker stats
```

### Backup
```bash
# Database backup
docker exec skyglass-db pg_dump -U skyglass skyglass > backup.sql

# Configuration backup
tar -czf config-backup.tar.gz docker-compose.yml .env nginx.conf
```

## Authentication & Authorization

Following the [FastAPI OAuth2 with JWT tutorial](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/), we implement secure authentication with password hashing and Bearer tokens.


### Authorization Model

#### **Role-Based Access Control (RBAC)**

```python
# User roles for Skyglass
class UserRole(str, Enum):
    FREE = "free" # Limited monitorings
    PRO = "pro" # More monitorings
    ENTERPRISE = "enterprise" # Somethings maybe someday
    ADMIN = "admin" # Platform administration

class Permission(str, Enum):
    CREATE_MONITORING = "monitoring:create"
    VIEW_MONITORING = "monitoring:view"
    DELETE_MONITORING = "monitoring:delete"
    ACCESS_API = "api:access"
    ADMIN_USERS = "admin:users"

# Role permissions mapping
ROLE_PERMISSIONS = {
    UserRole.FREE: [
        Permission.CREATE_MONITORING,
        Permission.VIEW_MONITORING,
        Permission.DELETE_MONITORING,
    ],
    UserRole.PRO: [
        Permission.CREATE_MONITORING,
        Permission.VIEW_MONITORING,
        Permission.DELETE_MONITORING,
        # Permission.ACCESS_API,
    ],
    UserRole.ENTERPRISE: [
        Permission.CREATE_MONITORING,
        Permission.VIEW_MONITORING,
        Permission.DELETE_MONITORING,
        # Permission.ACCESS_API,
    ],
    UserRole.ADMIN: [
        Permission.CREATE_MONITORING,
        Permission.VIEW_MONITORING,
        Permission.DELETE_MONITORING,
        # Permission.ACCESS_API,
        Permission.ADMIN_USERS,
    ]
}

# Authorization decorator
def require_permission(permission: Permission):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user=Depends(get_current_user), **kwargs):
            user_permissions = ROLE_PERMISSIONS.get(current_user.role, [])
            if permission not in user_permissions:
                raise HTTPException(
                    status_code=403,
                    detail=f"Permission {permission} required"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

# Usage in endpoints
@app.post("/monitorings")
@require_permission(Permission.CREATE_MONITORING)
async def create_monitoring(
    monitoring: MonitoringCreate,
    current_user: User = Depends(get_current_user)
):
    return await create_user_monitoring(monitoring, current_user.id)
```

#### **Resource-Level Authorization**

```python
# Ensure users can only access their own resources
async def get_user_monitoring(
    monitoring_id: int,
    current_user: User = Depends(get_current_user)
):
    monitoring = await fetch_monitoring(monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")

    if monitoring.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Access denied")

    return monitoring
```

### Security Best Practices

#### **Password Security**
```python
def validate_password(password: str) -> bool:
    """
    Password requirements:
    - At least 12 characters
    """
    if len(password) < 12:
        return False

    return True
```

#### **Rate Limiting**
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/auth/login")
@limiter.limit("5/minute")  # 5 login attempts per minute
async def login(request: Request, credentials: UserCredentials):
    # Login logic
    pass
```

#### **Security Headers**
```python
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Security headers
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

### Database Schema for Auth

```sql
-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'free',
    is_active BOOLEAN DEFAULT true,
    email_verified BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

-- Password reset tokens
CREATE TABLE password_reset_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    used BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Email verification tokens
CREATE TABLE email_verification_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    used BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Audit trail
CREATE TABLE auth_events (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    event_type VARCHAR(50) NOT NULL, -- 'login', 'logout', 'password_change', etc.
    ip_address INET,
    user_agent TEXT,
    success BOOLEAN NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```
