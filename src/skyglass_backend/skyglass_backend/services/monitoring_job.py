"""Background job for processing active monitorings and fetching satellite imagery."""

import logging
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from skyglass_backend.constants import (
    IMAGERY_LOOKBACK_DAYS,
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.core.logging import set_user_id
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

logger = logging.getLogger(__name__)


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
        if session is None:
            with Session(get_engine()) as context_session:
                self._process_monitorings(context_session)
        else:
            self._process_monitorings(session)

    def _process_monitorings(self, session: Session) -> None:
        """Process all active monitorings."""
        logger.info("Starting process_active_monitorings job")
        active_monitorings = session.exec(
            select(Monitoring).where(Monitoring.active == True)
        ).all()

        logger.info(f"Found {len(active_monitorings)} active monitorings")

        for monitoring in active_monitorings:
            try:
                set_user_id(str(monitoring.user_id))
                self.process_monitoring(session, monitoring)
                session.commit()
            except Exception:
                logger.exception(
                    f"Error in processing monitoring job {monitoring.id} (user_id={monitoring.user_id})"
                )
                session.rollback()
            finally:
                set_user_id(None)
        logger.info("Completed process_active_monitorings job")

    def process_monitoring(self, session: Session, monitoring: Monitoring) -> None:
        """Process a single monitoring by searching for new images and creating scenes.

        Args:
            session: Database session.
            monitoring: Monitoring to process.
        """
        if not monitoring.aois:
            logger.info(
                f"Monitoring {monitoring.id} has no AOIs, skipping (user_id={monitoring.user_id})",
            )
            return

        logger.info(
            f"Processing monitoring {monitoring.id} ({monitoring.name}) "
            f"with {len(monitoring.aois)} AOIs (user_id={monitoring.user_id})"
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
            f"Searching STAC for images from {start_datetime} to {end_datetime} "
            f"for AOI {aoi.id} (user_id={monitoring.user_id})"
        )

        try:
            images = self.stac_client.search_images(
                geometry=aoi.geometry_shape,
                start_datetime=start_datetime,
                end_datetime=end_datetime,
            )

            logger.info(
                f"Found {len(images)} images for AOI {aoi.id} (user_id={monitoring.user_id})"
            )

            # Group images by datatake to mosaic images from the same satellite pass
            datatake_groups = group_images_by_datatake(images)

            logger.info(
                f"Grouped into {len(datatake_groups)} datatakes for AOI {aoi.id} "
                f"(user_id={monitoring.user_id})"
            )

            for datatake_id, group_images in datatake_groups.items():
                self._process_datatake_for_aoi(
                    session, datatake_id, group_images, monitoring, aoi
                )

        except Exception:
            logger.exception(
                f"Error processing AOI {aoi.id} (user_id={monitoring.user_id})"
            )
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
                    f"Image {db_image.product_id} does not intersect AOI {aoi.id} despite STAC API returning intersection"
                )
                continue
            db_images.append(db_image)

        if not db_images:
            logger.warning(
                f"No images from datatake {datatake_id} intersect AOI {aoi.id}"
            )
            return

        # Get or create scene for this datatake + AOI combination
        scene = add_or_get_scene_for_datatake(session, db_images, aoi, datatake_id)

        if scene.processed or scene.skipped:
            logger.debug(
                f"Scene {scene.id} already processed/skipped for datatake {datatake_id}"
            )
            return

        # Process scene with all images
        self.scene_processing_service.process_scene(session, monitoring, scene)
        logger.info(f"Processed scene {scene.id} (user_id={monitoring.user_id})")

        if scene.skipped:
            logger.info(
                f"Scene {scene.id} skipped, skipping notification (user_id={monitoring.user_id})"
            )
            return

        if is_ai_monitoring_type(monitoring.monitoring_type):
            # AI monitoring: interpret and notify on alert
            interpretation = self.interpretation_service.interpret_scene(session, scene)
            logger.info(f"Interpreted scene {scene.id} (user_id={monitoring.user_id})")

            if interpretation.alert_triggered:
                self.notification_service.schedule_ai_alert_notification(
                    session, interpretation
                )
                logger.info(
                    f"Created alert notification for interpretation {interpretation.id} "
                    f"(user_id={monitoring.user_id})"
                )
        else:
            # Non-AI monitoring: schedule image notification
            self.notification_service.schedule_image_notification(session, scene)
            logger.info(
                f"Created image notification for scene {scene.id} (user_id={monitoring.user_id})"
            )
