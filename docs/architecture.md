# Skyglass Architecture

## 1. High-Level View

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

## 2. Component Summary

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
   - Can optionally receive the SCL layer to augment the understanding of the image surroundings.
   - Stores the results in the database.
   - Emits `NEW_IMAGE_INTERPRETED` events.

4. **Notification Service**
   - Checks the interpreter output.
   - Sends emails (SMTP / SendGrid) if LLM-based detection is observed.

## 3. Data Model (simplified)

```text
users(id, email, …)
monitorings(id, user_id FK, aoi_geom, detector_type, parameters, created_at, valid_until, valid_after_detection)
images(id, provider, acquired_at, footprint_geom, cloud_cover, path, …)
scenes(id, image_id FK, monitoring_id FK, footprint_geom, cloud_cover, path, …)
interpretations(id, scene_id FK, monitoring_id FK, llm_json, detected, created_at)
notifications(id, interpretation_id FK, sent_at, created_at)
```

Geometries use SRID = 4326 for consistency.

## 4. Technology Stack

| Concern | Technology |
|---------|------------|
| **Deployment** | Docker Compose |
| **Compute Platform** | Hetzner Cloud |
| **Object Storage** | Hetzner Could S3-compatible |
| **API / Business Logic** | FastAPI |
| **Database** | PostgreSQL + PostGIS |
| **Message Queue** | Redis Streams |
| **Web Server** | Nginx |
| **LLM Access** | OpenAI API / Alternatives |
| **Email** | Resend |
| **CI/CD** | GitHub Actions |

## 5. Deployment Architecture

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
      - db
      - redis
    restart: unless-stopped

  fetcher:
    build: ./image-fetcher
    container_name: skyglass-fetcher
    environment:
      - DATABASE_URL=postgresql://skyglass:secure_password@db:5432/skyglass
      - REDIS_URL=redis://redis:6379
      - COPERNICUS_USER=${COPERNICUS_USER}
      - COPERNICUS_PASSWORD=${COPERNICUS_PASSWORD}
      - S3_ENDPOINT=https://s3.eu-central-003.cloud.ovh.net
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
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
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

## 6. Security & Privacy

- **No US cloud ties**: Servers and storage in Europe by European providers
- **GDPR Compliance**: All user AOIs and results are private by default
- **Signed URLs**: Imagery access with expiration
- **Minimal PII**: Only email addresses stored
- **Encrypted Storage**: SSL/TLS for all communications

## 7. Scaling Strategy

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

## 8. Cost Structure

```
Monthly Costs:
├── Hetzner Cloud VM (CX22):              €10.00
├── Hetzner Cloud Object Storage (1TB):   €6.00
├── Domain registration:                  €1.00
├── SSL Certificate:                      Free (Let's Encrypt)
└── Total:                                €17.00/month
```

## 9. Operational Procedures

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
