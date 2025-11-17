"""Background task scheduler for periodic image fetching and processing.

This module provides a scheduler service that periodically checks active monitorings,
searches for new satellite images, and processes them for scene interpretation.
"""

import logging
from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from geoalchemy2.shape import from_shape
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union
from sqlmodel import Session, select

from skyglass_backend.constants import (
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models.image import Image, ImageCreate
from skyglass_backend.models.monitoring import Monitoring, MonitoringAOI
from skyglass_backend.models.scene import Scene, SceneCreate
from skyglass_backend.services.scene_processing import SceneProcessingService
from skyglass_backend.services.stac_client import STACClient

logger = logging.getLogger(__name__)

LOOKBACK_DAYS = 7
DEFAULT_MAX_CLOUD_COVER = 90.0


class SchedulerService:
    """Background scheduler service for periodic image fetching and processing."""

    def __init__(
        self,
        stac_client: STACClient | None = None,
        scene_processing_service: SceneProcessingService | None = None,
    ) -> None:
        """Initialize the scheduler service.

        Args:
            stac_client: STAC client for searching satellite imagery.
            scene_processing_service: Service for processing scenes.
        """
        self.scheduler = BackgroundScheduler()
        self.stac_client = stac_client or STACClient(
            api_url=PLANETARY_COMPUTER_STAC_API_URL,
            collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
        )
        self.scene_processing_service = (
            scene_processing_service or SceneProcessingService()
        )

    def start(self) -> None:
        """Start the scheduler."""
        self.scheduler.add_job(
            self.process_active_monitorings,
            "interval",
            hours=3,
            id="process_active_monitorings",
            replace_existing=True,
            next_run_time=datetime.now(UTC),
        )
        self.scheduler.start()
        logger.info("Scheduler started")

    def shutdown(self) -> None:
        """Shutdown the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler shut down")

    def process_active_monitorings(self) -> None:
        """Process all active monitorings by fetching new images and creating scenes.

        This job:
        1. Queries all active monitorings with their AOIs
        2. Searches STAC API for new images in the last LOOKBACK_DAYS days
        3. Creates Image records for new images
        4. Creates Scene records for each Image-AOI combination
        5. Processes scenes using SceneProcessingService
        """
        logger.info("Starting process_active_monitorings job")

        with Session(get_engine()) as session:
            try:
                active_monitorings = session.exec(
                    select(Monitoring).where(Monitoring.active == True)  # noqa: E712
                ).all()

                logger.info(f"Found {len(active_monitorings)} active monitorings")

                for monitoring in active_monitorings:
                    self._process_monitoring(session, monitoring)

                session.commit()
                logger.info("Completed process_active_monitorings job")

            except Exception:
                logger.exception("Error in process_active_monitorings job")
                session.rollback()

    def _process_monitoring(self, session: Session, monitoring: Monitoring) -> None:
        """Process a single monitoring by searching for new images and creating scenes.

        Args:
            session: Database session.
            monitoring: Monitoring to process.
        """
        if not monitoring.aois:
            logger.warning(
                f"Monitoring {monitoring.id} has no AOIs, skipping",
            )
            return

        logger.info(
            f"Processing monitoring {monitoring.id} ({monitoring.name}) "
            f"with {len(monitoring.aois)} AOIs"
        )

        aoi_geometries = [aoi.geometry_shape for aoi in monitoring.aois]
        combined_geometry = unary_union(aoi_geometries)

        if isinstance(combined_geometry, Polygon):
            search_geometry = combined_geometry
        elif isinstance(combined_geometry, MultiPolygon):
            search_geometry = combined_geometry.convex_hull
        else:
            logger.warning(
                f"Monitoring {monitoring.id} has unsupported geometry type "
                f"{type(combined_geometry)}, skipping"
            )
            return

        end_datetime = datetime.now(UTC)
        start_datetime = end_datetime - timedelta(days=LOOKBACK_DAYS)

        logger.info(
            f"Searching STAC for images from {start_datetime} to {end_datetime} "
            f"for monitoring {monitoring.id}"
        )

        try:
            image_creates = self.stac_client.search_images(
                geometry=search_geometry,
                start_datetime=start_datetime,
                end_datetime=end_datetime,
                max_cloud_cover=DEFAULT_MAX_CLOUD_COVER,
            )

            logger.info(
                f"Found {len(image_creates)} images for monitoring {monitoring.id}"
            )

            for image_create in image_creates:
                self._process_image_for_monitoring(
                    session, image_create, monitoring.aois
                )

        except Exception:
            logger.exception(f"Error processing monitoring {monitoring.id}")

    def _process_image_for_monitoring(
        self,
        session: Session,
        image_create: ImageCreate,
        monitoring_aois: list[MonitoringAOI],
    ) -> None:
        """Process an image by creating/updating Image and creating Scenes for AOIs.

        Args:
            session: Database session.
            image_create: Image creation model from STAC search.
            monitoring_aois: List of monitoring AOIs to check for intersection.
        """
        existing_image = session.exec(
            select(Image).where(Image.product_id == image_create.product_id)
        ).first()

        if existing_image:
            image = existing_image
        else:
            image = Image.model_validate(image_create)
            session.add(image)
            session.flush()
            logger.info(f"Created new image {image.product_id}")

        image_geometry = image.geometry_shape

        for aoi in monitoring_aois:
            if not image_geometry.intersects(aoi.geometry_shape):
                continue

            existing_scene = session.exec(
                select(Scene).where(
                    Scene.image_id == image.id, Scene.monitoring_aoi_id == aoi.id
                )
            ).first()

            if existing_scene:
                logger.debug(
                    f"Scene already exists for image {image.product_id} "
                    f"and AOI {aoi.id}"
                )
                continue

            scene_create = SceneCreate(
                image_id=image.id,
                monitoring_aoi_id=aoi.id,
            )
            scene = Scene.model_validate(scene_create)
            session.add(scene)
            session.flush()

            logger.info(
                f"Created scene {scene.id} for image {image.product_id} "
                f"and AOI {aoi.id}"
            )

            try:
                self.scene_processing_service.process_scene(scene)
                logger.info(f"Processed scene {scene.id}")
            except Exception:
                logger.exception(f"Error processing scene {scene.id}")
