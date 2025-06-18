# Skyglass Architecture

## 1. High-Level View

The platform follows a classic event-driven microservice architecture. Each component focuses on a single responsibility and communicates via asynchronous queues (e.g. Redis Streams) and shared storage (object store + relational DB).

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

1. **Image Fetcher**
   - Polls imagery catalogues (Copernicus Data Space Ecosystem, Planet API, etc.) on a rolling basis for AOIs required by users.
   - Fetches images from the provider.
   - Does cloud masking using SCL.
   - (Later) Super-resolution model (e.g. Swin-IR).
   - Stores the processed images in the object store.
   - Stores the metadata in the database.
   - Emits `NEW_IMAGE_AVAILABLE` events.

1. **Scene Interpreter (LLM)**
   - Prompt-engineering around a vision-language model (e.g. GPT-4o, Claude 4) to tell if a monitored thing has happened in JSON strictly following a schema.
   - Can optionally receive the SCL layer to augment the understanding of the image surroundings.
   - Stores the results in the database.
   - Emits `NEW_IMAGE_INTERPRETED` events.

1. **Notification Service**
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

| Concern               | Candidate Tech |
| --------------------- | -------------- |
| API / Business Logic  | FastAPI |
| Database              | PostgreSQL + PostGIS |
| Object Storage        | S3-compatible (MinIO, Backblaze B2) |
| Messaging             | Redis Streams / NATS / ? |
| Workflow Orchestration| Temporal or Celery / ? |
| LLM Access            | OpenAI API, Anyscale / ? |
| CI/CD                 | GitHub Actions + Terraform |
| Infra                 | Kubernetes (k3s local, k8s prod) / ? |

## 5. Security & Privacy Notes

- All user AOIs and results are private by default.
- Signed URLs for imagery in storage expire after N minutes.
- Minimal PII (email address) stored in the DB.

## 6. Scaling Considerations

- **Compute**: stateless services allow horizontal scaling.
- **Storage**: imagery is large; implement lifecycle rules & compression.
- **LLM Cost**: batch requests and caching for repeated prompts.
