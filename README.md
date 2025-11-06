# Skyglass

[![CI](https://github.com/jopppis/skyglass/workflows/CI/badge.svg)](https://github.com/jopppis/skyglass/actions/workflows/ci.yml)
[![Backend tests](https://github.com/jopppis/skyglass/actions/workflows/test_backend.yml/badge.svg)](https://github.com/jopppis/skyglass/actions/workflows/test_backend.yml)
[![Backend coverage](.github/badges/coverage-badge.svg)](https://github.com/jopppis/skyglass/actions/workflows/test_backend.yml)

Spyglass in the sky: satellite-imagery powered monitoring for everyone.

## Overview

Skyglass lets users monitor small areas using satellite imagery. Users can define an Area of Interest (AOI) and specify a thing to be monitored. The platform automatically fetches the newest satellite imagery (initially Sentinel-2, possibly commercial high-resolution sources in the future), processes it, and notifies the user whenever the defined event is detected.

Key objectives:

- Make it easy to monitor changes on the ground using satellite imagery.
- Help preserve the environment by detecting harmful activities and notify people who keep watch on our planet.

## Architecture Highlights

- Cheap to run
- Privacy conscious
- Simple deployment
- Monolithic architecture

The monolithic backend is meant to be fast and easy to run and deploy. The whole system should be possibly to run on cheap VPS with minimal price tag. Scaling is considered but not a primary goal at this stage.

## Core Features (MVP)

1. Monitoring management (AOI, monitoring definition, etc.) via web UI.
2. High-level or natural-language monitoring definitions ("alert me when new construction appears" / list of possible events to monitor).
3. Automatic image acquisition and pre-processing (cloud masking).
4. Foundation-model / LLM-based scene interpretation with structured JSON output.
5. Event detection.
6. User notifications via e-mail.

## Planned Extensions

- Super-resolution processing for the imagery.
- Multi-channel notifications.
- Fetching data from commercial EO-constellations.

## How It Works

1. A scheduled job polls for fresh imagery intersecting existing AOIs.
2. New images are pre-processed and stored in (European) object storage.
3. The pre-processed images are passed to an LLM that follows a strict schema to check if the monitored thing has happened.
4. Analyse the LLM output and if no LLM-based detection observed, stop.
5. Notify the user via Resend (or similar) email service.

## Infrastructure plans

- VM: CX22 (2 vCPU, 4GB RAM) - €10.00/month
- Object Storage: 1TB - €6.00/month
- Domain: €1.00/month
- Total: €17.00/month

## Documentation

- Backend: [src/skyglass_backend/README.md](src/skyglass_backend/README.md)
- Frontend: [src/skyglass_frontend/README.md](src/skyglass_frontend/README.md)
- Implementation plan: [docs/implementation_plan.md](docs/implementation_plan.md)
- Contribution guidelines: TBA
- Claude code: [CLAUDE.md](CLAUDE.md)

## Development URLs

Development URLs, for local development.

Frontend: http://localhost:5173

Backend: http://localhost:8000

Automatic Interactive Docs (Swagger UI): http://localhost:8000/docs

Automatic Alternative Docs (ReDoc): http://localhost:8000/redoc

Adminer: http://localhost:8080

Traefik UI: http://localhost:8090

MailCatcher: http://localhost:1080
