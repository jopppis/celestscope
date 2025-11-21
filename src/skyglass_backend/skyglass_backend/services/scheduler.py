"""Background task scheduler for periodic image fetching and processing.

This module provides a scheduler service that periodically checks active monitorings,
searches for new satellite images, and processes them for scene interpretation.
"""

import logging
from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlmodel import Session, select

from skyglass_backend.constants import (
    IMAGERY_FETCHING_INTERVAL_HOURS,
    IMAGERY_LOOKBACK_DAYS,
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Scene,
)
from skyglass_backend.models.image import ImageCreate
from skyglass_backend.models.scene import SceneCreate
from skyglass_backend.services.interpretation_service import InterpretationService
from skyglass_backend.services.llm.anthropic_provider import AnthropicLLMProvider
from skyglass_backend.services.scene_processing import SceneProcessingService
from skyglass_backend.services.stac_client import STACClient

logger = logging.getLogger(__name__)


class SchedulerService:
    """Background scheduler service for periodic actions.

    Background scheduling enables things like image fetching and processing on
    regular intervals.
    """

    def __init__(
        self,
        stac_client: STACClient | None = None,
        scene_processing_service: SceneProcessingService | None = None,
        interpretation_service: InterpretationService | None = None,
    ) -> None:
        """Initialize the scheduler service.

        Args:
            stac_client: STAC client for searching satellite imagery.
            scene_processing_service: Service for processing scenes.
            interpretation_service: Service for interpreting scenes.
        """
        self.scheduler = BackgroundScheduler()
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

    def start(self) -> None:
        """Start the scheduler."""
        self.scheduler.add_job(
            self.process_active_monitorings,
            trigger=IntervalTrigger(
                hours=IMAGERY_FETCHING_INTERVAL_HOURS,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="process_active_monitorings",
        )
        self.scheduler.add_job(
            self.process_uninterpreted_scenes,
            trigger=IntervalTrigger(
                hours=12,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="process_uninterpreted_scenes",
        )
        self.scheduler.start()
        logger.info("Scheduler started")

    def shutdown(self) -> None:
        """Shutdown the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler shut down")

    def process_active_monitorings(self, session: Session | None = None) -> None:
        """Process all active monitorings by fetching new images and creating scenes.

        This job:
        1. Queries all active monitorings with their AOIs
        2. Searches STAC API for new images in the last IMAGERY_LOOKBACK_DAYS days
        3. Creates Image records for new images
        4. Creates Scene records for each Image-AOI combination
        5. Processes scenes using SceneProcessingService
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
                self._process_monitoring(session, monitoring)
                session.commit()
            except Exception:
                logger.exception(f"Error in processing monitoring job {monitoring.id}")
                session.rollback()
        logger.info("Completed process_active_monitorings job")

    def _process_monitoring(self, session: Session, monitoring: Monitoring) -> None:
        """Process a single monitoring by searching for new images and creating scenes.

        Args:
            session: Database session.
            monitoring: Monitoring to process.
        """
        if not monitoring.aois:
            logger.info(
                f"Monitoring {monitoring.id} has no AOIs, skipping",
            )
            return

        logger.info(
            f"Processing monitoring {monitoring.id} ({monitoring.name}) "
            f"with {len(monitoring.aois)} AOIs"
        )

        end_datetime = datetime.now(UTC)
        start_datetime = end_datetime - timedelta(days=IMAGERY_LOOKBACK_DAYS)

        for aoi in monitoring.aois:
            self._process_aoi(session, aoi, start_datetime, end_datetime)

    def _process_aoi(
        self,
        session: Session,
        aoi: MonitoringAOI,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> None:
        """Process a single AOI by searching for new images and creating scenes.

        Args:
            session: Database session.
            aoi: AOI to process.
            start_datetime: Start of time range to search.
            end_datetime: End of time range to search.
        """
        logger.info(
            f"Searching STAC for images from {start_datetime} to {end_datetime} "
            f"for AOI {aoi.id}"
        )

        try:
            images = self.stac_client.search_images(
                geometry=aoi.geometry_shape,
                start_datetime=start_datetime,
                end_datetime=end_datetime,
            )

            logger.info(f"Found {len(images)} images for AOI {aoi.id}")

            for image in images:
                self._process_image_for_aoi(session, image, aoi)

        except Exception:
            logger.exception(f"Error processing AOI {aoi.id}")
            raise

    def _add_or_get_image(self, session: Session, image_create: ImageCreate) -> Image:
        """Add Image to DB or get existing Image from the DB."""
        existing_image = session.exec(
            select(Image).where(Image.product_id == image_create.product_id)
        ).first()

        if existing_image:
            return existing_image

        image = Image.model_validate(image_create)
        session.add(image)
        session.flush()
        session.refresh(image)
        logger.info(f"Created new image {image.product_id}")

        return image

    def _add_or_get_scene(
        self, session: Session, image: Image, aoi: MonitoringAOI
    ) -> Scene:
        """Add Scene to DB or get existing Scene from the DB."""
        existing_scene = session.exec(
            select(Scene).where(
                Scene.image_id == image.id, Scene.monitoring_aoi_id == aoi.id
            )
        ).first()

        if existing_scene:
            logger.info(
                f"Found existing Scene {existing_scene.id} for image {image.product_id} and AOI {aoi.id}"
            )

            return existing_scene

        scene_create = SceneCreate(
            image_id=image.id,
            monitoring_aoi_id=aoi.id,
        )
        scene = Scene.model_validate(scene_create)
        session.add(scene)
        session.flush()

        return scene

    def _process_image_for_aoi(
        self,
        session: Session,
        image_create: ImageCreate,
        aoi: MonitoringAOI,
    ) -> None:
        """Process an image by creating/updating Image and creating Scene for an AOI.

        Args:
            session: Database session.
            image_create: Image creation model from STAC search.
            aoi: Monitoring AOI to process.
        """
        # get image
        image = self._add_or_get_image(session, image_create)
        if not image.geometry_shape.intersects(aoi.geometry_shape):
            logger.warning(
                f"Image {image.product_id} does not intersect AOI {aoi.id} despite stac returning it, skipping"
            )
            return

        # get scene
        scene = self._add_or_get_scene(session, image, aoi)
        if scene.processed:
            logger.debug(
                f"Processed scene already exists for image {image.product_id} and AOI {aoi.id}"
            )
            return

        # process scene
        try:
            self.scene_processing_service.process_scene(session, scene)
            logger.info(f"Processed scene {scene.id}")
        except Exception:
            logger.exception(
                f"Error processing scene {scene.id}, leaving unprocessed for retry"
            )
            raise

    def process_uninterpreted_scenes(self, session: Session | None = None) -> None:
        """Process uninterpreted scenes by running interpretation analysis.

        This job:
        1. Queries all processed scenes that haven't been interpreted yet
        2. Runs the interpretation service for each scene
        3. Handles failures gracefully (logs but doesn't crash)
        """
        if session is None:
            with Session(get_engine()) as context_session:
                self._process_uninterpreted_scenes(context_session)
        else:
            self._process_uninterpreted_scenes(session)

    def _process_uninterpreted_scenes(self, session: Session) -> None:
        """Process all uninterpreted scenes.

        A scene is considered uninterpreted if it has been processed but has no
        associated Interpretation record. This allows retrying failed interpretations.
        """
        logger.info("Starting process_uninterpreted_scenes job")

        # Find all processed scenes that don't have an interpretation
        uninterpreted_scenes = session.exec(
            select(Scene)
            .join(Interpretation)
            .where(
                Scene.processed == True,
            )
        ).all()

        logger.info(f"Found {len(uninterpreted_scenes)} uninterpreted scenes")

        for scene in uninterpreted_scenes:
            try:
                self.interpretation_service.interpret_scene(session, scene)
                session.commit()
                logger.info(f"Interpreted scene {scene.id}")
            except Exception:
                logger.exception(f"Error interpreting scene {scene.id}")
                session.rollback()

        logger.info("Completed process_uninterpreted_scenes job")
