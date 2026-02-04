"""Background job for processing uninterpreted scenes."""

import time

from sqlmodel import Session, col, select

from celestscope_backend.core.logging import bind_context, clear_context, get_logger
from celestscope_backend.core.metrics import (
    SCHEDULER_JOB_DURATION_SECONDS,
    SCHEDULER_JOB_EXECUTIONS_TOTAL,
)
from celestscope_backend.db.engine import get_engine
from celestscope_backend.models import (
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Scene,
)
from celestscope_backend.models.monitoring_type import AI_MONITORING_TYPES
from celestscope_backend.services.interpretation_service import InterpretationService
from celestscope_backend.services.llm.anthropic_provider import AnthropicLLMProvider
from celestscope_backend.services.notification_service import NotificationService

logger = get_logger(__name__)


class InterpretationJobService:
    """Service for processing uninterpreted scenes.

    This job:
    1. Queries all processed scenes that haven't been interpreted yet
    2. Runs the interpretation service for each scene
    3. Handles failures gracefully (logs but doesn't crash)
    """

    def __init__(
        self,
        interpretation_service: InterpretationService | None = None,
        notification_service: NotificationService | None = None,
    ) -> None:
        """Initialize the interpretation job service.

        Args:
            interpretation_service: Service for interpreting scenes.
            notification_service: Service for sending notifications.
        """
        self.interpretation_service = interpretation_service or InterpretationService(
            llm_provider=AnthropicLLMProvider()
        )
        self.notification_service = notification_service or NotificationService()

    def run(self, session: Session | None = None) -> None:
        """Process uninterpreted scenes by running interpretation analysis.

        Args:
            session: Database session. If None, creates a new session.
        """
        start_time = time.time()
        job_name = "process_uninterpreted_scenes"
        status = "success"

        try:
            if session is None:
                with Session(get_engine()) as context_session:
                    # rollback to clear any stale transaction state from pooled connection
                    context_session.rollback()
                    self._process_uninterpreted_scenes(context_session)
            else:
                self._process_uninterpreted_scenes(session)
        except Exception:
            status = "failure"
            raise
        finally:
            duration = time.time() - start_time
            SCHEDULER_JOB_DURATION_SECONDS.labels(job_name=job_name).observe(duration)
            SCHEDULER_JOB_EXECUTIONS_TOTAL.labels(
                job_name=job_name, status=status
            ).inc()

    def _process_uninterpreted_scenes(self, session: Session) -> None:
        """Process all uninterpreted scenes.

        A scene is considered uninterpreted if it has been processed but has no
        associated Interpretation record. This allows retrying failed interpretations.
        """
        # Find all processed scenes from AI monitorings that don't have an interpretation
        uninterpreted_scenes = session.exec(
            select(Scene)
            .join(MonitoringAOI)
            .join(Monitoring)
            .join(Interpretation, isouter=True)
            .where(
                Scene.processed == True,
                col(Interpretation.id).is_(None),
                col(Monitoring.monitoring_type).in_(AI_MONITORING_TYPES),
            )
        ).all()

        scenes_processed = 0
        alerts_triggered = 0
        errors = 0

        for scene in uninterpreted_scenes:
            user_id = (
                scene.monitoring_aoi.monitoring.user_id
                if scene.monitoring_aoi
                else None
            )
            bind_context(user_id=str(user_id) if user_id else None)
            try:
                interpretation = self.interpretation_service.interpret_scene(
                    session, scene
                )
                session.commit()
                scenes_processed += 1

                if interpretation.alert_triggered:
                    self.notification_service.schedule_ai_alert_notification(
                        session, interpretation
                    )
                    session.commit()
                    alerts_triggered += 1

            except Exception:
                logger.exception(
                    "error handling uninterpreted scene", scene_id=str(scene.id)
                )
                session.rollback()
                errors += 1
            finally:
                clear_context()

        logger.info(
            "interpretation job completed",
            scene_count=len(uninterpreted_scenes),
            scenes_processed=scenes_processed,
            alerts_triggered=alerts_triggered,
            errors=errors,
        )
