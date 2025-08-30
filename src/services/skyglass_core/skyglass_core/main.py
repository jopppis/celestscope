"""Main FastAPI application for Skyglass Core API."""

import time

from fastapi import FastAPI

# Create FastAPI app
app = FastAPI(
    title="Skyglass Core API",
    description="Satellite-imagery powered monitoring platform",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.get("/health")
async def health_check() -> dict[str, str | float]:
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": time.time()}
