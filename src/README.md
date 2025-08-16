# Source Code

This directory contains all the source code for the Skyglass platform.

## Structure

- **`services/`** - Individual microservices that make up the platform
- **`shared/`** - Code shared across multiple services

## Services

- **`backend_api/`** - FastAPI service for user management, AOIs, and monitoring jobs
- **`image_fetcher/`** - Service for acquiring and processing satellite imagery
- **`scene_interpreter/`** - LLM-powered service for analyzing satellite scenes
- **`notification_service/`** - Service for sending alerts and notifications
- **`frontend/`** - React/Vite web application

## Shared Components

- **`database/`** - Database models, migrations, and connection utilities
- **`schemas/`** - Shared data schemas and validation (Pydantic models, JSON schemas)
- **`utils/`** - Common utilities and helper functions used across services
