# Skyglass – Architecture

> Version: 0.1 (living document)

## 1. High-Level View

The platform follows a classic event-driven microservice architecture. Each component focuses on a single responsibility and communicates via asynchronous queues (e.g. Redis Streams or NATS) and shared storage (object store + relational DB).

```mermaid
flowchart TD
    subgraph User Land
        UI["Web / Mobile UI"]
    end

    UI -->|GraphQL / REST| API[Backend API]

    API --> DB[(PostgreSQL + PostGIS)]
    API --> MQ((Message Queue))

    Scheduler[[Scene Scheduler]] --> ~~MQ~~
    SensorChecker[[Imagery Provider Adapter]] --> Store[(Object Storage)]
    MQ --> Ingest[[Ingestion Service]]
    Ingest -->|raw scene| Store
    Ingest -->|metadata| DB

    PreProc[[Pre-processing Pipeline]] -->|clean scene| Store
    PreProc --> MQ

    LLM[[Scene Interpreter LLM]] -->|structured JSON| DB
    LLM --> MQ

    Detector[[Detection Engine]] -->|match| MQ

    Notifier[[Notification Service]] --> RC[(Email / Webhooks / …)]
    Detector --> Notifier
```

Legend:
• Rectangles = stateless services (Docker containers / serverless)
• Cylinders = persistent storage
• Double-circles = async messaging
• Rounded = scheduled/batch jobs

## 2. Component Summary

1. **Backend API & Auth**
   • CRUD for AOIs and monitoring jobs.
   • Issues JWT tokens for downstream services.

2. **Scheduler**
   • Polls imagery catalogues (Sentinel-2 Hub, Copernicus Data Space, Planet API, …) on a rolling basis.
   • Emits `NEW_SCENE_AVAILABLE` events.

3. **Imagery Provider Adapter(s)**
   • Wrap provider-specific authentication & download logic.
   • Save raw `.SAFE` or GeoTIFF bundles to object storage.

4. **Ingestion Service**
   • Extracts metadata (footprint, acquisition time, cloud cover).
   • Writes rows to `scenes` table with PostGIS geometry.
   • Triggers downstream pre-processing if AOIs overlap.

5. **Pre-processing Pipeline**
   • Cloud masking using Sen2Cor SCL.
   • (Optional) Super-resolution model (e.g. Swin-IR).
   • Outputs aligned, RGB GeoTIFF cutouts per AOI.

6. **Scene Interpreter (LLM)**
   • Prompt-engineering around a vision-language model (e.g. GPT-4o, Claude 3) to describe the scene in JSON strictly following a schema.
   • Can optionally receive the SCL layer to reason about clouds.

7. **Detection Engine**
   • Compares interpreter output with each monitoring definition.
   • Rules engine (JSONLogic or simple Python functions).
   • Emits `ALERT_TRIGGERED` events.

8. **Notification Service**
   • Sends emails (SMTP / SendGrid) or pushes via FCM / Slack, etc.

## 3. Data Model (simplified)

```text
users(id, email, …)
monitorings(id, user_id FK, aoi_geom, detector_type, parameters, created_at)
scenes(id, provider, scene_id, acquired_at, footprint_geom, cloud_cover, path, …)
scene_results(id, scene_id FK, monitoring_id FK, llm_json, detected, created_at)
```

Geometries use SRID = 4326 for consistency.

## 4. Technology Stack

| Concern               | Candidate Tech |
| --------------------- | -------------- |
| API / Business Logic  | FastAPI, Strawberry GraphQL |
| Database              | PostgreSQL + PostGIS |
| Object Storage        | S3-compatible (MinIO, AWS S3) |
| Messaging             | Redis Streams / NATS |
| Workflow Orchestration| Temporal or Celery |
| LLM Access            | OpenAI API, Anyscale, local Ollama (plug-in) |
| CI/CD                 | GitHub Actions + Terraform / Pulumi |
| Infra                 | Kubernetes (k3s local, EKS prod) |

## 5. Security & Privacy Notes

* All user AOIs and results are private by default.
* Signed URLs for imagery in storage expire after N minutes.
* Minimal PII (email address) stored in the DB.

## 6. Scaling Considerations

* **Compute** – stateless services allow horizontal scaling.
* **Storage** – imagery is large; implement lifecycle rules & compression.
* **LLM Cost** – batch requests and caching for repeated prompts.

## 7. Future Extensions

* Custom, trainable detectors deployed as WebAssembly.
* On-demand tasking of high-resolution commercial satellites.
* Integrations with geospatial data cubes (ODC, Earth Engine).

---
_End of document_
