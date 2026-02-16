"""Background job for processing active monitorings and fetching satellite imagery."""

import time
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from celestscope_backend.constants import (
    IMAGERY_LOOKBACK_DAYS,
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from celestscope_backend.core.logging import bind_context, clear_context, get_logger
from celestscope_backend.core.metrics import (
    INTERPRETATIONS_CREATED_TOTAL,
    MONITORING_AOIS_ACTIVE,
    MONITORINGS_ACTIVE,
    SCENES_PROCESSED_TOTAL,
    SCHEDULER_JOB_DURATION_SECONDS,
    SCHEDULER_JOB_EXECUTIONS_TOTAL,
)
from celestscope_backend.db.engine import get_engine
from celestscope_backend.models import (
    Image,
    Monitoring,
    MonitoringAOI,
    Scene,
)
from celestscope_backend.models.image import ImageCreate
from celestscope_backend.models.monitoring_type import is_ai_monitoring_type
from celestscope_backend.services.interpretation_service import InterpretationService
from celestscope_backend.services.llm.anthropic_provider import AnthropicLLMProvider
from celestscope_backend.services.notification_service import NotificationService
from celestscope_backend.services.scene_processing import SceneProcessingService
from celestscope_backend.services.stac_client import STACClient
from celestscope_backend.services.storage_service import StorageService
from celestscope_backend.utils.monitoring import (
    add_or_get_image,
    add_or_get_scene_for_datatake,
    group_images_by_datatake,
)

logger = get_logger(__name__)


class MonitoringJobService:
    """Service for processing active monitorings by fetching new images and creating scenes.

    This job:
    1. Queries all active monitorings with their AOIs
    2. Searches STAC API for new images in the last IMAGERY_LOOKBACK_DAYS days
    3. Creates Image records for new images
    4. Creates Scene records for each Image-AOI combination
    5. Processes scenes using SceneProcessingService
    """

    def __init__(
        self,
        stac_client: STACClient | None = None,
        scene_processing_service: SceneProcessingService | None = None,
        interpretation_service: InterpretationService | None = None,
        notification_service: NotificationService | None = None,
        storage_service: StorageService | None = None,
    ) -> None:
        """Initialize the monitoring job service.

        Args:
            stac_client: STAC client for searching satellite imagery.
            scene_processing_service: Service for processing scenes.
            interpretation_service: Service for interpreting scenes.
            notification_service: Service for sending notifications.
            storage_service: Service for storage operations.
        """
        self.storage_service = storage_service or StorageService()
        self.stac_client = stac_client or STACClient(
            api_url=PLANETARY_COMPUTER_STAC_API_URL,
            collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
        )
        self.scene_processing_service = (
            scene_processing_service
            or SceneProcessingService(storage_service=self.storage_service)
        )
        self.interpretation_service = interpretation_service or InterpretationService(
            llm_provider=AnthropicLLMProvider(),
            storage_service=self.storage_service,
        )
        self.notification_service = notification_service or NotificationService(
            storage_service=self.storage_service
        )

    def run(self, session: Session | None = None) -> None:
        """Process all active monitorings by fetching new images and creating scenes.

        Args:
            session: Database session. If None, creates a new session.
        """
        start_time = time.time()
        job_name = "process_active_monitorings"
        status = "success"

        try:
            if session is None:
                with Session(get_engine()) as context_session:
                    # rollback to clear any stale transaction state from pooled connection
                    context_session.rollback()
                    self._process_monitorings(context_session)
            else:
                self._process_monitorings(session)
        except Exception:
            status = "failure"
            raise
        finally:
            duration = time.time() - start_time
            SCHEDULER_JOB_DURATION_SECONDS.labels(job_name=job_name).observe(duration)
            SCHEDULER_JOB_EXECUTIONS_TOTAL.labels(
                job_name=job_name, status=status
            ).inc()

    def _process_monitorings(self, session: Session) -> None:
        """Process all active monitorings."""
        active_monitorings = session.exec(
            select(Monitoring).where(Monitoring.active == True)
        ).all()

        # Update active entity metrics
        total_aois = sum(len(m.aois) for m in active_monitorings)
        MONITORINGS_ACTIVE.set(len(active_monitorings))
        MONITORING_AOIS_ACTIVE.set(total_aois)

        monitorings_processed = 0
        errors = 0

        for monitoring in active_monitorings:
            try:
                bind_context(user_id=str(monitoring.user_id))
                self.process_monitoring(session, monitoring)
                session.commit()
                monitorings_processed += 1
            except Exception:
                logger.exception(
                    "error in processing monitoring job",
                    monitoring_id=str(monitoring.id),
                )
                session.rollback()
                errors += 1
            finally:
                clear_context()

        logger.info(
            "monitoring job completed",
            monitoring_count=len(active_monitorings),
            monitorings_processed=monitorings_processed,
            total_aois=total_aois,
            errors=errors,
        )

    def process_monitoring(self, session: Session, monitoring: Monitoring) -> None:
        """Process a single monitoring by searching for new images and creating scenes.

        Args:
            session: Database session.
            monitoring: Monitoring to process.
        """
        if not monitoring.aois:
            return

        end_datetime = datetime.now(UTC)

        # Limit search to monitoring_end_time if set and in the past
        if (
            monitoring.monitoring_end_time
            and monitoring.monitoring_end_time < end_datetime
        ):
            end_datetime = monitoring.monitoring_end_time

        for aoi in monitoring.aois:
            start_datetime = self._get_search_start_datetime(
                monitoring, aoi, end_datetime
            )
            self._process_aoi(session, monitoring, aoi, start_datetime, end_datetime)

        # Auto-deactivate if end time has passed
        if (
            monitoring.monitoring_end_time
            and monitoring.monitoring_end_time < datetime.now(UTC)
        ):
            monitoring.active = False
            logger.info(
                "monitoring auto-deactivated due to end time",
                monitoring_id=str(monitoring.id),
            )

    def _get_search_start_datetime(
        self, monitoring: Monitoring, aoi: MonitoringAOI, end_datetime: datetime
    ) -> datetime:
        """Calculate the start datetime for image search.

        Args:
            monitoring: Monitoring object.
            aoi: AOI object.
            end_datetime: The end datetime for image search (usually now).

        Returns:
            The start datetime for image search.
        """
        lookback_limit = end_datetime - timedelta(days=IMAGERY_LOOKBACK_DAYS)
        if not monitoring.monitoring_start_time:
            # no start time set, look for last week but not before monitoring was created
            return max(monitoring.created_at, lookback_limit)

        if aoi.scenes:
            # the monitoring has already started, no need to look back beyond newest images
            # but do not look back beyond the monitoring start time
            return max(monitoring.monitoring_start_time, lookback_limit)

        # the monitoring has not started yet, look back to the monitoring start time
        return monitoring.monitoring_start_time

    def _process_aoi(
        self,
        session: Session,
        monitoring: Monitoring,
        aoi: MonitoringAOI,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> None:
        """Process a single AOI by searching for new images and creating scenes.

        Args:
            session: Database session.
            monitoring: Monitoring to process.
            aoi: AOI to process.
            start_datetime: Start of time range to search.
            end_datetime: End of time range to search.
        """
        try:
            images = self.stac_client.search_images(
                geometry=aoi.geometry_shape,
                start_datetime=start_datetime,
                end_datetime=end_datetime,
            )

            # Group images by datatake to mosaic images from the same satellite pass
            datatake_groups = group_images_by_datatake(images)

            logger.info(
                "aoi processed",
                aoi_id=str(aoi.id),
                image_count=len(images),
                datatake_count=len(datatake_groups),
                start_datetime=start_datetime.isoformat(),
                end_datetime=end_datetime.isoformat(),
            )

            for datatake_id, group_images in datatake_groups.items():
                self._process_datatake_for_aoi(
                    session, datatake_id, group_images, monitoring, aoi
                )

        except Exception:
            logger.exception("error processing AOI", aoi_id=str(aoi.id))
            raise

    def _process_datatake_for_aoi(
        self,
        session: Session,
        datatake_id: str,
        images: list[ImageCreate],
        monitoring: Monitoring,
        aoi: MonitoringAOI,
    ) -> None:
        """Process a datatake for an AOI.

        A datatake is a group of images from the same satellite pass as grouped
        by the image provider.

        Args:
            session: Database session.
            datatake_id: Datatake identifier.
            images: List of images from the same datatake.
            monitoring: Monitoring that owns this AOI.
            aoi: Monitoring AOI to process.
        """
        # Store all images and get DB references
        db_images: list[Image] = []
        for image_create in images:
            db_image = add_or_get_image(session, image_create)
            if not db_image.geometry_shape.intersects(aoi.geometry_shape):
                logger.warning(
                    "image does not intersect AOI despite STAC API returning intersection",
                    product_id=db_image.product_id,
                    aoi_id=str(aoi.id),
                )
                continue
            db_images.append(db_image)

        if not db_images:
            logger.warning(
                "no images from datatake intersect AOI",
                datatake_id=datatake_id,
                aoi_id=str(aoi.id),
            )
            return

        # Get or create scene for this datatake + AOI combination
        scene = add_or_get_scene_for_datatake(session, db_images, aoi, datatake_id)

        if scene.processed or scene.skipped:
            return

        self.scene_processing_service.process_scene(session, monitoring, scene)

        if scene.skipped:
            SCENES_PROCESSED_TOTAL.labels(status="skipped").inc()
            logger.info(
                "scene processed",
                scene_id=str(scene.id),
                status="skipped",
            )
            return

        SCENES_PROCESSED_TOTAL.labels(status="success").inc()

        alert_triggered = False
        notification_type = None

        if is_ai_monitoring_type(monitoring.monitoring_type):
            interpretation = self.interpretation_service.interpret_scene(session, scene)
            INTERPRETATIONS_CREATED_TOTAL.labels(
                alert_triggered=str(interpretation.alert_triggered).lower()
            ).inc()

            if interpretation.alert_triggered:
                self.notification_service.schedule_ai_alert_notification(
                    session, interpretation
                )
                alert_triggered = True
                notification_type = "alert"
        else:
            self.notification_service.schedule_image_notification(session, scene)
            notification_type = "image"

        logger.info(
            "scene processed",
            scene_id=str(scene.id),
            status="success",
            interpreted=is_ai_monitoring_type(monitoring.monitoring_type),
            alert_triggered=alert_triggered,
            notification_type=notification_type,
        )

    def reprocess_scene(self, session: Session, scene: Scene) -> None:
        """Reprocess a scene by re-running scene processing, interpretation, and notifications.

        This is used for admin reprocessing of scenes that need to be re-evaluated.

        Args:
            session: Database session.
            scene: Scene to reprocess.
        """
        monitoring = scene.monitoring_aoi.monitoring

        self.scene_processing_service.process_scene(session, monitoring, scene)

        if scene.interpretation:
            session.delete(scene.interpretation)
            session.flush()

        if is_ai_monitoring_type(monitoring.monitoring_type):
            interpretation = self.interpretation_service.interpret_scene(session, scene)

            if interpretation.alert_triggered:
                self.notification_service.schedule_ai_alert_notification(
                    session, interpretation
                )

        logger.info(
            "scene reprocessed",
            scene_id=str(scene.id),
            monitoring_id=str(monitoring.id),
        )
