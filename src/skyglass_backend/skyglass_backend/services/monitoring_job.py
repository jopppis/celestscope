"""Background job for processing active monitorings and fetching satellite imagery."""

import time
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from skyglass_backend.constants import (
    IMAGERY_LOOKBACK_DAYS,
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.core.logging import bind_context, clear_context, get_logger
from skyglass_backend.core.metrics import (
    INTERPRETATIONS_CREATED_TOTAL,
    MONITORING_AOIS_ACTIVE,
    MONITORINGS_ACTIVE,
    SCENES_PROCESSED_TOTAL,
    SCHEDULER_JOB_DURATION_SECONDS,
    SCHEDULER_JOB_EXECUTIONS_TOTAL,
)
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import (
    Image,
    Monitoring,
    MonitoringAOI,
)
from skyglass_backend.models.image import ImageCreate
from skyglass_backend.models.monitoring_type import is_ai_monitoring_type
from skyglass_backend.services.interpretation_service import InterpretationService
from skyglass_backend.services.llm.anthropic_provider import AnthropicLLMProvider
from skyglass_backend.services.notification_service import NotificationService
from skyglass_backend.services.scene_processing import SceneProcessingService
from skyglass_backend.services.stac_client import STACClient
from skyglass_backend.utils.monitoring import (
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
    ) -> None:
        """Initialize the monitoring job service.

        Args:
            stac_client: STAC client for searching satellite imagery.
            scene_processing_service: Service for processing scenes.
            interpretation_service: Service for interpreting scenes.
            notification_service: Service for sending notifications.
        """
        self.stac_client = stac_client or STACClient(
            api_url=PLANETARY_COMPUTER_STAC_API_URL,
            collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
        )
        self.scene_processing_service = (
            scene_processing_service or SceneProcessingService()
        )
        self.interpretation_service = interpretation_service or InterpretationService(
            llm_provider=AnthropicLLMProvider()
        )
        self.notification_service = notification_service or NotificationService()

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
        logger.info("starting process_active_monitorings job")
        active_monitorings = session.exec(
            select(Monitoring).where(Monitoring.active == True)
        ).all()

        # Update active entity metrics
        total_aois = sum(len(m.aois) for m in active_monitorings)
        MONITORINGS_ACTIVE.set(len(active_monitorings))
        MONITORING_AOIS_ACTIVE.set(total_aois)

        logger.info(
            "found active monitorings",
            count=len(active_monitorings),
            total_aois=total_aois,
        )

        for monitoring in active_monitorings:
            try:
                bind_context(user_id=str(monitoring.user_id))
                self.process_monitoring(session, monitoring)
                session.commit()
            except Exception:
                logger.exception(
                    "error in processing monitoring job",
                    monitoring_id=str(monitoring.id),
                )
                session.rollback()
            finally:
                clear_context()
        logger.info("completed process_active_monitorings job")

    def process_monitoring(self, session: Session, monitoring: Monitoring) -> None:
        """Process a single monitoring by searching for new images and creating scenes.

        Args:
            session: Database session.
            monitoring: Monitoring to process.
        """
        if not monitoring.aois:
            logger.info(
                "monitoring has no AOIs, skipping",
                monitoring_id=str(monitoring.id),
            )
            return

        logger.info(
            "processing monitoring",
            monitoring_id=str(monitoring.id),
            monitoring_name=monitoring.name,
            aoi_count=len(monitoring.aois),
        )

        end_datetime = datetime.now(UTC)

        for aoi in monitoring.aois:
            start_datetime = self._get_search_start_datetime(
                monitoring, aoi, end_datetime
            )
            self._process_aoi(session, monitoring, aoi, start_datetime, end_datetime)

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
        logger.info(
            "searching STAC for images",
            aoi_id=str(aoi.id),
            start_datetime=start_datetime.isoformat(),
            end_datetime=end_datetime.isoformat(),
        )

        try:
            images = self.stac_client.search_images(
                geometry=aoi.geometry_shape,
                start_datetime=start_datetime,
                end_datetime=end_datetime,
            )

            logger.info(
                "found images for AOI",
                aoi_id=str(aoi.id),
                image_count=len(images),
            )

            # Group images by datatake to mosaic images from the same satellite pass
            datatake_groups = group_images_by_datatake(images)

            logger.info(
                "grouped images into datatakes",
                aoi_id=str(aoi.id),
                datatake_count=len(datatake_groups),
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
            logger.debug(
                "scene already processed/skipped",
                scene_id=str(scene.id),
                datatake_id=datatake_id,
            )
            return

        self.scene_processing_service.process_scene(session, monitoring, scene)
        logger.info("processed scene", scene_id=str(scene.id))

        if scene.skipped:
            logger.info("scene skipped", scene_id=str(scene.id))
            SCENES_PROCESSED_TOTAL.labels(status="skipped").inc()
            return

        SCENES_PROCESSED_TOTAL.labels(status="success").inc()

        if is_ai_monitoring_type(monitoring.monitoring_type):
            # AI monitoring: interpret and notify on alert
            interpretation = self.interpretation_service.interpret_scene(session, scene)
            logger.info("interpreted scene", scene_id=str(scene.id))
            INTERPRETATIONS_CREATED_TOTAL.labels(
                alert_triggered=str(interpretation.alert_triggered).lower()
            ).inc()

            if interpretation.alert_triggered:
                self.notification_service.schedule_ai_alert_notification(
                    session, interpretation
                )
                logger.info(
                    "created alert notification",
                    interpretation_id=str(interpretation.id),
                )
        else:
            # Non-AI monitoring: schedule image notification
            self.notification_service.schedule_image_notification(session, scene)
            logger.info("created image notification", scene_id=str(scene.id))
