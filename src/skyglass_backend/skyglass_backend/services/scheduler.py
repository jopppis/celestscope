"""Background task scheduler for periodic image fetching and processing.

This module provides a scheduler service that periodically checks active monitorings,
searches for new satellite images, and processes them for scene interpretation.
"""

import logging
from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from geoalchemy2.functions import ST_Centroid, ST_DWithin, ST_GeogFromText
from sqlmodel import Session, col, or_, select

from skyglass_backend.constants import (
    DAILY_DIGEST_HOURS,
    IMAGERY_FETCHING_INTERVAL_HOURS,
    IMAGERY_LOOKBACK_DAYS,
    MAX_NOTIFICATIONS_PER_DIGEST,
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
    SENTINEL_2_DUPLICATE_DISTANCE_M,
    WEEKLY_DIGEST_HOURS,
)
from skyglass_backend.core.config import settings
from skyglass_backend.core.logging import set_user_id
from skyglass_backend.db.engine import get_engine
from skyglass_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Notification,
    Scene,
    User,
)
from skyglass_backend.models.image import ImageCreate
from skyglass_backend.models.monitoring_type import (
    AI_MONITORING_TYPES,
    is_ai_monitoring_type,
)
from skyglass_backend.models.scene import SceneCreate
from skyglass_backend.models.user import NotificationFrequency
from skyglass_backend.services.interpretation_service import InterpretationService
from skyglass_backend.services.llm.anthropic_provider import AnthropicLLMProvider
from skyglass_backend.services.notification_service import NotificationService
from skyglass_backend.services.scene_processing import SceneProcessingService
from skyglass_backend.services.stac_client import STACClient
from skyglass_backend.utils.email import DeliveryStatus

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
        notification_service: NotificationService | None = None,
    ) -> None:
        """Initialize the scheduler service.

        Args:
            stac_client: STAC client for searching satellite imagery.
            scene_processing_service: Service for processing scenes.
            interpretation_service: Service for interpreting scenes.
            notification_service: Service for sending notifications.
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
        self.notification_service = notification_service or NotificationService()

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
        self.scheduler.add_job(
            self.send_pending_notification_digests,
            trigger=IntervalTrigger(
                hours=1,
                start_date=datetime.now(UTC),
                timezone=UTC,
            ),
            id="send_pending_notification_digests",
        )
        self.scheduler.start()
        logger.info("Scheduler started")

    def shutdown(self) -> None:
        """Shutdown the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler shut down")

    def send_pending_notification_digests(self, session: Session | None = None) -> None:
        """Send pending notification digests based on user preferences.

        This job:
        1. Groups pending notifications by user
        2. For each user with pending notifications:
           - If DAILY_DIGEST and 24+ hours since last digest, send digest
           - If WEEKLY_DIGEST and 7+ days since last digest, send digest
           - If IMMEDIATE and rate limit cleared (15+ minutes), send digest
        3. Respects rate limits and user preferences
        4. Limits digest size to MAX_NOTIFICATIONS_PER_DIGEST
        """
        if session is None:
            with Session(get_engine()) as context_session:
                self._send_pending_notification_digests(context_session)
        else:
            self._send_pending_notification_digests(session)

    def _send_pending_notification_digests(self, session: Session) -> None:
        """Send pending notification digests for all eligible users."""
        logger.info("Starting send_pending_notification_digests job")

        users_with_pending = self._get_users_with_pending_notifications(session)
        logger.info(f"Found {len(users_with_pending)} users with pending notifications")

        for user in users_with_pending:
            try:
                self._process_user_pending_notifications(session, user)
                session.commit()
            except Exception:
                logger.exception(
                    f"Error processing pending notifications for user {user.id}"
                )
                session.rollback()

        logger.info("Completed send_pending_notification_digests job")

    def _get_users_with_pending_notifications(self, session: Session) -> list[User]:
        """Get all users that have pending notifications and email enabled.

        Returns:
            List of users with pending notifications.
        """
        statement = (
            select(User)
            .join(Monitoring)
            .join(MonitoringAOI)
            .join(Scene)
            .join(Notification)
            .where(Notification.delivery_status == DeliveryStatus.PENDING)
            .where(User.email_notifications_enabled == True)
            .where(
                or_(
                    Monitoring.email_notifications_enabled == True,
                    col(Monitoring.email_notifications_enabled).is_(None),
                )
            )
            .distinct()
        )
        return list(session.exec(statement).all())

    def _process_user_pending_notifications(self, session: Session, user: User) -> None:
        """Process pending notifications for a single user.

        Args:
            session: Database session.
            user: User to process notifications for.
        """
        set_user_id(str(user.id))
        try:
            if not self._should_send_digest(session, user):
                logger.debug(
                    f"Not time to send digest for user {user.id} "
                    f"(frequency: {user.notification_frequency})"
                )
                return

            pending_notifications = (
                self.notification_service._get_pending_notifications(session, user)
            )

            if not pending_notifications:
                logger.debug(f"No pending notifications for user {user.id}")
                return

            notifications_to_send = pending_notifications[:MAX_NOTIFICATIONS_PER_DIGEST]

            logger.info(
                f"Sending digest with {len(notifications_to_send)} notifications "
                f"for user {user.id} (frequency: {user.notification_frequency})"
            )

            self.notification_service._send_digest_email(
                session, user, notifications_to_send
            )
        finally:
            set_user_id(None)

    def _should_send_digest(self, session: Session, user: User) -> bool:
        """Determine if a digest should be sent for a user.

        Args:
            session: Database session.
            user: User to check.

        Returns:
            True if digest should be sent, False otherwise.
        """
        if user.notification_frequency == NotificationFrequency.IMMEDIATE:
            interval_seconds = settings.EMAIL_RATE_LIMIT_MINUTES * 60
        elif user.notification_frequency == NotificationFrequency.DAILY_DIGEST:
            interval_seconds = DAILY_DIGEST_HOURS * 3600
        elif user.notification_frequency == NotificationFrequency.WEEKLY_DIGEST:
            interval_seconds = WEEKLY_DIGEST_HOURS * 3600
        else:
            return False

        # Check time since last sent notification for consistent intervals
        last_sent_time = self.notification_service._get_last_notification_time(
            session, user
        )
        if last_sent_time is None:
            return True  # First-time user: send immediately

        seconds_since_sent = (datetime.now(UTC) - last_sent_time).total_seconds()
        return seconds_since_sent >= interval_seconds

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

            for image in images:
                self._process_image_for_aoi(session, image, monitoring, aoi)

        except Exception:
            logger.exception(
                f"Error processing AOI {aoi.id} (user_id={monitoring.user_id})"
            )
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
    ) -> Scene | None:
        """Add Scene to DB or get existing Scene from the DB.
        
        Returns None if a duplicate scene already exists either from same image 
        or from different utm tile from the same acquisition.
        """
        # Check for exact match (same image and AOI)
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
    
        # Check for duplicate scene from same acquisition
        # Sentinel-2 images can be reprojected to multiple UTM zones
        # or be duplicated due to image overlap, creating different
        # product IDs for the same underlying acquisition
        duplicate_scene = session.exec(
            select(Scene)
            .join(Image)
            .where(
                Scene.monitoring_aoi_id == aoi.id,
                Image.satellite_platform == image.satellite_platform,
                Image.relative_orbit_number == image.relative_orbit_number,
                Image.instrument == image.instrument,
                Image.acquisition_datetime == image.acquisition_datetime,
            )
        ).first()
    
        if duplicate_scene:
            logger.info(
                f"Found duplicate scene {duplicate_scene.id} for same acquisition "
                f"for AOI {aoi.id}, skipping image {image.product_id}"
            )
            return None
    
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
        monitoring: Monitoring,
        aoi: MonitoringAOI,
    ) -> None:
        """Process an image by creating/updating Image and creating Scene for an AOI.

        Args:
            session: Database session.
            image_create: Image creation model from STAC search.
            monitoring: Monitoring that owns this AOI.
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
        scene = self._add_or_get_scene(session, image,     if scene is None:
        if scene is None:
            return
        if scene.processed or scene.skipped:
            logger.debug(
                f"Processed or skipped scene already exists for image {image.product_id} and AOI {aoi.id}"
            )
            return

        # process scene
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
                self.notification_service.send_ai_alert_notification(
                    session, interpretation
                )
                logger.info(
                    f"Sent notification for interpretation {interpretation.id} (user_id={monitoring.user_id})"
                )
        else:
            # Non-AI monitoring: send image notification directly
            self.notification_service.send_image_notification(session, scene)
            logger.info(
                f"Sent image notification for scene {scene.id} (user_id={monitoring.user_id})"
            )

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

        logger.info(f"Found {len(uninterpreted_scenes)} uninterpreted scenes")

        for scene in uninterpreted_scenes:
            user_id = (
                scene.monitoring_aoi.monitoring.user_id
                if scene.monitoring_aoi
                else None
            )
            set_user_id(str(user_id) if user_id else None)
            try:
                interpretation = self.interpretation_service.interpret_scene(
                    session, scene
                )
                session.commit()
                logger.info(f"Interpreted scene {scene.id} (user_id={user_id})")

                if interpretation.alert_triggered:
                    self.notification_service.send_ai_alert_notification(
                        session, interpretation
                    )
                    session.commit()
                    logger.info(
                        f"Sent notification for interpretation {interpretation.id} (user_id={user_id})"
                    )

            except Exception:
                logger.exception(
                    f"Error handling uninterpreted scene {scene.id} (user_id={user_id})"
                )
                session.rollback()
            finally:
                set_user_id(None)

        logger.info("Completed process_uninterpreted_scenes job")
