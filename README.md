# Skyglass

[![CI](https://github.com/jopppis/skyglass/workflows/CI/badge.svg)](https://github.com/jopppis/skyglass/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/jopppis/skyglass/graph/badge.svg?token=BeoAp6vk3u)](https://codecov.io/gh/jopppis/skyglass)
Spyglass in the sky: satellite-imagery powered monitoring for everyone.

## Overview

Skyglass lets users monitor small areas using satellite imagery. Users can define an Area of Interest (AOI) and specify a thing to be monitored. The platform automatically fetches the newest satellite imagery (initially Sentinel-2, possibly commercial high-resolution sources in the future), processes it, and notifies the user whenever the defined event is detected.

Key objectives:

* Makes it easy to obtain insights from Earth-observation data.
* Hide the complexity of remote-sensing processing pipelines behind a simple user experience.
* Provide timely, reliable notifications about user-defined changes on the ground.
* Help preserve the environment by detecting harmful activities and notify people who keep watch on our planet.

## Architecture Highlights

* **Cost-Optimized**: Complete platform for €17/month using European providers
* **Privacy-First**: No US cloud dependencies, full European data residency
* **Simple Deployment**: Docker Compose on single Hetzner Cloud server
* **Monolithic Backend**: Single FastAPI service with background tasks for simplicity and efficiency
* **Scalable**: Clear migration path from single server to multi-VM to Kubernetes

## Core Features (MVP)

1. Monitoring management (AOI, monitoring definition, etc.) via web UI.
2. High-level or natural-language monitoring definitions ("alert me when new construction appears" / list of possible events to monitor).
3. Automatic image acquisition and pre-processing (cloud masking).
4. Foundation-model / LLM-based scene interpretation with structured JSON output.
5. Event detection.
6. User notifications via e-mail.

## Planned Extensions

* Super-resolution processing for the imagery.
* Multi-channel notifications.
* Fetching data from commercial constellations.

## How It Works

See `docs/architecture.md` for a deep dive. At a glance:

1. A scheduler polls for fresh imagery intersecting existing AOIs.
2. New images are pre-processed and stored in European object storage.
3. The pre-processed images are passed to an LLM that follows a strict schema to check if the monitored thing has happened.
4. Analyse the LLM output and if no LLM-based detection observed, stop.
5. Notify the user via Resend email service.

## Getting Started (development)

```bash
# Clone repository
git clone https://github.com/jopppis/skyglass.git
cd skyglass

# Start development environment
docker compose -f docker/docker-compose.yml up -d
```

## Infrastructure

**Production deployment on Hetzner Cloud:**
- VM: CX22 (2 vCPU, 4GB RAM) - €10.00/month
- Object Storage: 1TB - €6.00/month
- Domain: €1.00/month
- **Total: €17.00/month**

The full implementation plan lives in `docs/implementation_plan.md`.

## Documentation
* Architecture: `docs/architecture.md`
* Implementation plan: `docs/implementation_plan.md`
* Contribution guide: `docs/CONTRIBUTING.md` (coming soon)
