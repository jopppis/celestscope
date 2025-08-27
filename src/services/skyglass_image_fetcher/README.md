# Image Fetcher Service

Service responsible for acquiring and processing satellite imagery from various providers.

## Responsibilities

- Query Sentinel-2 STAC API (Copernicus Data Space Ecosystem)
- Download raw satellite scenes
- Apply cloud masking using SCL (Scene Classification Layer)
- Clip images to AOI bounding boxes
- Store processed images in object storage
- Emit `NEW_IMAGE_AVAILABLE` events via message queue

## Key Features

- STAC API integration for image discovery
- Cloud mask extraction and application
- Coordinate transformation and image clipping
- Hetzner Cloud object storage integration
- Redis message queue integration
- Metadata ingestion and database linkage

## Structure

```
image_fetcher/
├── app/
│   ├── fetchers/     # Provider-specific fetchers (Sentinel-2, etc.)
│   ├── processors/   # Image processing utilities
│   ├── storage/      # Object storage interfaces
│   ├── scheduler/    # Polling and scheduling logic
│   └── main.py       # Service entry point
├── tests/
├── Dockerfile
└── requirements.txt
```
