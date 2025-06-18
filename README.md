# Skyglass

Satellite-imagery-powered monitoring platform for consumers.

## Overview
Skyglass lets users define an Area of Interest (AOI) and specify what they want to monitor. The platform automatically fetches the newest satellite imagery (initially Sentinel-2, with optional commercial high-resolution sources in the future), processes it, and notifies the user whenever the defined event is detected.

Key objectives:
* Democratise access to Earth-observation insights.
* Hide the complexity of remote-sensing processing pipelines behind a simple user experience.
* Provide timely, reliable notifications about user-defined changes on the ground.

## Core Features (MVP)
1. AOI management via web UI and API.
2. High-level or natural-language monitoring definitions ("alert me when new construction appears").
3. Automatic image acquisition and normalisation (cloud masking, super-resolution).
4. Foundation-model / LLM-based scene interpretation with structured JSON output.
5. Event detection & user notifications via e-mail.

Planned extensions: multi-channel notifications, tasking of commercial constellations, marketplace for third-party detectors, open-source SDK.

## How It Works
See `docs/architecture.md` for a deep dive. At a glance:
1. A scheduler polls for fresh imagery intersecting existing AOIs.
2. New scenes are pre-processed and passed to an LLM that follows a strict schema to describe scene contents.
3. Detection rules compare the LLM output against user monitoring definitions.
4. Matches trigger the notification service.

## Getting Started (development)
```bash
# Clone repository
$ git clone https://github.com/<your-org>/skyglass.git
$ cd skyglass

# (Optional) create virtual environment
$ python -m venv .venv && source .venv/bin/activate

# Install core dependencies
$ pip install -r requirements.txt
```

The full implementation plan lives in `docs/implementation_plan.md`.

## Documentation
* Architecture – `docs/architecture.md`
* Implementation plan – `docs/implementation_plan.md`
* Contribution guide – `docs/CONTRIBUTING.md` (coming soon)

## License
Skyglass is released under the MIT License.
