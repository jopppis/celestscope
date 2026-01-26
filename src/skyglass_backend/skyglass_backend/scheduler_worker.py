"""Standalone scheduler worker process.

This module runs the background job scheduler in a dedicated process,
separate from the web API workers. It exposes an internal HTTP API
for the main backend to query and control scheduled jobs.
"""

import time
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlmodel import Session

from skyglass_backend.core.logging import (
    bind_context,
    clear_context,
    configure_logging,
    get_logger,
)
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import Monitoring, Scene
from skyglass_backend.models.admin import SchedulerJob, SchedulerJobsPublic
from skyglass_backend.models.base import Message
from skyglass_backend.models.health import SchedulerHealthResponse
from skyglass_backend.services.scheduler import SchedulerService

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage scheduler worker lifespan."""
    logger.info("starting scheduler worker")
    app.state.scheduler = SchedulerService()
    app.state.scheduler.start()

    yield

    logger.info("shutting down scheduler worker")
    if hasattr(app.state, "scheduler") and app.state.scheduler:
        app.state.scheduler.shutdown()
    app.state.scheduler = None


app = FastAPI(
    title="Skyglass Scheduler Worker",
    lifespan=lifespan,
)


@app.get("/health")
def health(request: Request) -> SchedulerHealthResponse:
    """Health check endpoint for the scheduler worker."""
    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")

    running = scheduler.scheduler.running
    jobs_count = len(scheduler.scheduler.get_jobs())

    return SchedulerHealthResponse(
        status="healthy" if running else "unhealthy",
        running=running,
        jobs_count=jobs_count,
    )


@app.get("/metrics")
def metrics() -> Response:
    """Expose Prometheus metrics for scraping."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


@app.get("/jobs")
def list_jobs(request: Request) -> SchedulerJobsPublic:
    """List all scheduled jobs."""
    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")

    jobs = []
    for job in scheduler.scheduler.get_jobs():
        next_run_time = job.next_run_time
        jobs.append(
            SchedulerJob(
                id=job.id,
                name=job.name,
                next_run_time=next_run_time.isoformat() if next_run_time else None,
                trigger=str(job.trigger),
            )
        )
    return SchedulerJobsPublic(data=jobs, count=len(jobs))


@app.post("/jobs/{job_id}/run")
def run_job(job_id: str, request: Request) -> Message:
    """Manually trigger a job to run now."""
    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")

    job = scheduler.scheduler.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    job.modify(next_run_time=datetime.now())
    return Message(message=f"Job '{job_id}' triggered successfully")


@app.patch("/jobs/{job_id}/pause")
def pause_job(job_id: str, request: Request) -> Message:
    """Pause a scheduled job."""
    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")

    job = scheduler.scheduler.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    job.pause()
    return Message(message=f"Job '{job_id}' paused successfully")


@app.patch("/jobs/{job_id}/resume")
def resume_job(job_id: str, request: Request) -> Message:
    """Resume a paused scheduled job."""
    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")

    job = scheduler.scheduler.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    job.resume()
    return Message(message=f"Job '{job_id}' resumed successfully")


@app.post("/trigger/monitoring/{monitoring_id}")
def trigger_monitoring(
    monitoring_id: uuid.UUID, request: Request, background_tasks: BackgroundTasks
) -> Message:
    """Trigger processing of a single monitoring."""
    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")

    background_tasks.add_task(
        _run_single_monitoring,
        scheduler_service=scheduler,
        monitoring_id=monitoring_id,
    )

    return Message(message=f"Processing monitoring '{monitoring_id}' triggered")


def _run_single_monitoring(
    scheduler_service: SchedulerService, monitoring_id: uuid.UUID
) -> None:
    """Run a single monitoring in the background."""
    try:
        with Session(get_engine()) as session:
            monitoring = session.get(Monitoring, monitoring_id)
            # Maybe the db is not yet updated.
            # There was once an issue with monitoring not being found despite
            # data being commited before triggering the job.
            # Make sure that does not happen by giving some time for the data
            # to show up.
            if not monitoring:
                # Log first attempt failure for diagnostics
                logger.warning(
                    "monitoring not found on first attempt, retrying",
                    monitoring_id=str(monitoring_id),
                )
                time.sleep(1)
                session.expire_all()
                monitoring = session.get(Monitoring, monitoring_id)
            if not monitoring:
                logger.error(
                    "monitoring not found after retry",
                    monitoring_id=str(monitoring_id),
                )
                return

            bind_context(user_id=str(monitoring.user_id))
            logger.info(
                "triggering immediate process for monitoring",
                monitoring_id=str(monitoring_id),
            )
            scheduler_service.monitoring_job_service.process_monitoring(
                session, monitoring
            )
            session.commit()
    except Exception:
        logger.exception(
            "error processing monitoring", monitoring_id=str(monitoring_id)
        )
    finally:
        clear_context()


@app.post("/trigger/scene/{scene_id}/reprocess")
def trigger_scene_reprocess(
    scene_id: uuid.UUID, request: Request, background_tasks: BackgroundTasks
) -> Message:
    """Trigger reprocessing of a single scene."""
    scheduler = getattr(request.app.state, "scheduler", None)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="Scheduler not initialized")

    background_tasks.add_task(
        _reprocess_scene,
        scheduler_service=scheduler,
        scene_id=scene_id,
    )

    return Message(message=f"Reprocessing scene '{scene_id}' triggered")


def _reprocess_scene(scheduler_service: SchedulerService, scene_id: uuid.UUID) -> None:
    """Reprocess a single scene in the background."""
    try:
        with Session(get_engine()) as session:
            scene = session.get(Scene, scene_id)
            if not scene:
                logger.error("scene not found", scene_id=str(scene_id))
                return

            bind_context(user_id=str(scene.monitoring_aoi.monitoring.user_id))
            logger.info(
                "triggering reprocess for scene",
                scene_id=str(scene_id),
            )
            scheduler_service.monitoring_job_service.reprocess_scene(session, scene)
            session.commit()
    except Exception:
        logger.exception("error reprocessing scene", scene_id=str(scene_id))
    finally:
        clear_context()
