"""Monitoring utilities."""

from collections import defaultdict

from sqlmodel import Session, select

from skyglass_backend.core.logging import get_logger
from skyglass_backend.models.image import Image, ImageCreate
from skyglass_backend.models.monitoring_aoi import MonitoringAOI
from skyglass_backend.models.scene import Scene
from skyglass_backend.models.scene_image import SceneImage

logger = get_logger(__name__)


def group_images_by_datatake(images: list[ImageCreate]) -> dict[str, list[ImageCreate]]:
    """Group images by their datatake_id (same satellite pass).

    Args:
        images: List of image creation models.

    Returns:
        Dictionary mapping datatake_id to list of images.
    """
    groups: dict[str, list[ImageCreate]] = defaultdict(list)

    for image in images:
        if image.datatake_id:
            groups[image.datatake_id].append(image)
        else:
            # Fallback for images without datatake_id: use product_id as key
            logger.warning(
                "image has no datatake_id, using product_id",
                product_id=image.product_id,
            )
            groups[image.product_id].append(image)

    return groups


def add_or_get_image(session: Session, image_create: ImageCreate) -> Image:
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
    logger.info("created new image", product_id=image.product_id)

    return image


def add_or_get_scene_for_datatake(
    session: Session,
    images: list[Image],
    aoi: MonitoringAOI,
    datatake_id: str,
) -> Scene:
    """Add or get Scene for a datatake (group of images from same pass).

    Args:
        session: Database session.
        images: List of images from the same datatake.
        aoi: Monitoring AOI.
        datatake_id: Datatake identifier.

    Returns:
        Scene object
    """
    # Check for existing scene with same datatake and AOI
    existing_scene = session.exec(
        select(Scene).where(
            Scene.datatake_id == datatake_id,
            Scene.monitoring_aoi_id == aoi.id,
        )
    ).first()

    if existing_scene:
        logger.info(
            "found existing scene",
            scene_id=str(existing_scene.id),
            datatake_id=datatake_id,
            aoi_id=str(aoi.id),
        )
        return existing_scene

    # Create new scene
    scene = Scene(
        monitoring_aoi_id=aoi.id,
        datatake_id=datatake_id,
    )
    session.add(scene)
    session.flush()

    # Link images to scene via association table
    for image in images:
        scene_image = SceneImage(
            scene_id=scene.id,
            image_id=image.id,
        )
        session.add(scene_image)

    session.flush()
    session.refresh(scene)

    logger.info(
        "created new scene",
        scene_id=str(scene.id),
        datatake_id=datatake_id,
        image_count=len(images),
    )

    return scene
