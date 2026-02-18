"""Notification handling module."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.orm import selectinload
from sqlmodel import col, func, select

from celestscope_backend.api.deps import CurrentUser, SessionDep
from celestscope_backend.core.config import settings
from celestscope_backend.models import (
    Message,
    MonitoringAOI,
    Notification,
    Scene,
)
from celestscope_backend.models.interpretation import InterpretationPublic
from celestscope_backend.models.monitoring import Monitoring
from celestscope_backend.models.notification import (
    NotificationPublic,
    NotificationPublicWithRelations,
    NotificationsPublic,
    NotificationsPublicWithRelations,
    PushConfig,
)
from celestscope_backend.models.push_subscription import (
    PushSubscription,
    PushSubscriptionCreate,
)

router = APIRouter(tags=["notifications"])


def _get_notification_owner_user_id(notification: Notification) -> uuid.UUID | None:
    """Get the owner user ID of a notification.

    Handles both AI notifications (via interpretation) and non-AI notifications (via scene).
    """
    if notification.scene:
        return notification.scene.monitoring_aoi.monitoring.user_id
    return None


@router.get("/notifications/push/config")
def get_push_config() -> PushConfig:
    """Get VAPID public key."""
    return PushConfig(public_key=settings.VAPID_PUBLIC_KEY)


@router.post("/notifications/push/subscribe")
def subscribe_push(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    subscription_in: PushSubscriptionCreate,
) -> Message:
    """Subscribe to push notifications."""
    # Check if subscription already exists (deduplicate by endpoint)
    statement = select(PushSubscription).where(
        PushSubscription.user_id == current_user.id,
        col(PushSubscription.endpoint) == subscription_in.endpoint,
    )
    existing = session.exec(statement).first()

    if existing:
        # Update keys if changed
        existing.p256dh = subscription_in.p256dh
        existing.auth = subscription_in.auth
        existing.user_agent = subscription_in.user_agent
        session.add(existing)
    else:
        # Create new
        sub = PushSubscription.model_validate(
            subscription_in, update={"user_id": current_user.id}
        )
        session.add(sub)

    session.commit()
    return Message(message="Subscribed successfully")


@router.delete("/notifications/push/subscribe")
def unsubscribe_push(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    endpoint: str,
) -> Message:
    """Unsubscribe from push notifications."""
    statement = select(PushSubscription).where(
        PushSubscription.user_id == current_user.id,
        col(PushSubscription.endpoint) == endpoint,
    )
    existing = session.exec(statement).first()
    if existing:
        session.delete(existing)
        session.commit()

    return Message(message="Unsubscribed successfully")


@router.get("/notifications")
def read_all_notifications_for_user(  # noqa: PLR0912
    *,
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    read: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    include_relations: Annotated[
        bool, Query(description="Include interpretation data for each notification")
    ] = False,
) -> NotificationsPublic | NotificationsPublicWithRelations:
    """List all notifications for the authenticated user with filtering and pagination.

    Retrieves notification history across all monitorings. Can filter by read status
    and date range. Ordered by creation date (newest first).

    Args:
        session: Database session dependency.
        current_user: Authenticated user.
        skip: Number of records to skip for pagination (default: 0).
        limit: Maximum number of records to return (default: 100).
        read: Filter by read status (True/False/None for all).
        start_date: Filter notifications created after this date.
        end_date: Filter notifications created before this date.
        include_relations: Include interpretation data for each notification (default: False).

    Returns:
        NotificationsPublic | NotificationsPublicWithRelations: Paginated list of notifications.
    """
    count_statement = (
        select(func.count())
        .select_from(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    if read is not None:
        if read:
            count_statement = count_statement.where(
                col(Notification.read_at).isnot(None)
            )
        else:
            count_statement = count_statement.where(col(Notification.read_at).is_(None))
    if start_date is not None:
        count_statement = count_statement.where(Notification.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Notification.created_at <= end_date)
    count = session.exec(count_statement).one()

    statement = (
        select(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
    )
    if read is not None:
        if read:
            statement = statement.where(col(Notification.read_at).isnot(None))
        else:
            statement = statement.where(col(Notification.read_at).is_(None))
    if start_date is not None:
        statement = statement.where(Notification.created_at >= start_date)
    if end_date is not None:
        statement = statement.where(Notification.created_at <= end_date)
    statement = (
        statement.offset(skip)
        .limit(limit)
        .order_by(col(Notification.created_at).desc())
    )

    if include_relations:
        statement = statement.options(
            selectinload(Notification.scene).selectinload(Scene.images),  # type: ignore[arg-type]
            selectinload(Notification.scene).selectinload(Scene.interpretation),  # type: ignore[arg-type]
            selectinload(Notification.scene).selectinload(Scene.monitoring_aoi),  # type: ignore[arg-type]
            selectinload(Notification.interpretation),  # type: ignore[arg-type]
        )

    notifications = session.exec(statement).all()

    if include_relations:
        notification_data_with_relations: list[NotificationPublicWithRelations] = []
        for notification in notifications:
            notification_public = NotificationPublicWithRelations.model_validate(
                notification
            )
            if notification.interpretation:
                notification_public.interpretation = (
                    InterpretationPublic.model_validate(notification.interpretation)
                )
            notification_data_with_relations.append(notification_public)
        return NotificationsPublicWithRelations(
            data=notification_data_with_relations, count=count
        )

    return NotificationsPublic(data=notifications, count=count)


@router.get("/notifications/{notification_id}")
def read_notification(
    notification_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
    include_relations: Annotated[
        bool, Query(description="Include interpretation data")
    ] = False,
) -> NotificationPublic | NotificationPublicWithRelations:
    """Get single notification.

    Args:
        notification_id: UUID of the notification.
        session: Database session dependency.
        current_user: Authenticated user.
        include_relations: Include interpretation data (default: False).

    Returns:
        NotificationPublic | NotificationPublicWithRelations: Notification details.

    Raises:
        HTTPException: 404 if notification not found.
        HTTPException: 403 if user doesn't have access to this notification.
    """
    statement = select(Notification).where(Notification.id == notification_id)
    # Always load relations needed for permission checks
    statement = statement.options(
        selectinload(Notification.scene)  # type: ignore[arg-type]
        .selectinload(Scene.monitoring_aoi)  # type: ignore[arg-type]
        .selectinload(MonitoringAOI.monitoring),  # type: ignore[arg-type]
    )
    if include_relations:
        statement = statement.options(
            selectinload(Notification.scene).selectinload(Scene.images),  # type: ignore[arg-type]
            selectinload(Notification.scene).selectinload(Scene.interpretation),  # type: ignore[arg-type]
            selectinload(Notification.interpretation),  # type: ignore[arg-type]
        )
    notification = session.exec(statement).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    owner_user_id = _get_notification_owner_user_id(notification)
    if not current_user.is_admin and owner_user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this notification",
        )

    if include_relations:
        notification_public = NotificationPublicWithRelations.model_validate(
            notification
        )
        if notification.interpretation:
            notification_public.interpretation = InterpretationPublic.model_validate(
                notification.interpretation
            )
        return notification_public

    return NotificationPublic.model_validate(notification)


@router.get("/monitorings/{monitoring_id}/notifications")
def read_notifications_for_monitoring(  # noqa: PLR0912
    *,
    session: SessionDep,
    monitoring_id: uuid.UUID,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    read: bool | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    include_relations: Annotated[
        bool, Query(description="Include interpretation data for each notification")
    ] = False,
) -> NotificationsPublic | NotificationsPublicWithRelations:
    """List notifications for monitoring.

    Args:
        session: Database session dependency.
        monitoring_id: UUID of the monitoring.
        current_user: Authenticated user.
        skip: Number of records to skip for pagination (default: 0).
        limit: Maximum number of records to return (default: 100).
        read: Filter by read status (True/False/None for all).
        start_date: Filter notifications created after this date.
        end_date: Filter notifications created before this date.
        include_relations: Include interpretation data for each notification (default: False).

    Returns:
        NotificationsPublic | NotificationsPublicWithRelations: Paginated list of notifications.
    """
    monitoring = session.get(Monitoring, monitoring_id)
    if not monitoring:
        raise HTTPException(status_code=404, detail="Monitoring not found")

    if not current_user.is_admin and monitoring.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this monitoring",
        )

    count_statement = (
        select(func.count())
        .select_from(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )
    if read is not None:
        if read:
            count_statement = count_statement.where(
                col(Notification.read_at).isnot(None)
            )
        else:
            count_statement = count_statement.where(col(Notification.read_at).is_(None))
    if start_date is not None:
        count_statement = count_statement.where(Notification.created_at >= start_date)
    if end_date is not None:
        count_statement = count_statement.where(Notification.created_at <= end_date)
    count = session.exec(count_statement).one()

    statement = (
        select(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .where(MonitoringAOI.monitoring_id == monitoring_id)
    )
    if read is not None:
        if read:
            statement = statement.where(col(Notification.read_at).isnot(None))
        else:
            statement = statement.where(col(Notification.read_at).is_(None))
    if start_date is not None:
        statement = statement.where(Notification.created_at >= start_date)
    if end_date is not None:
        statement = statement.where(Notification.created_at <= end_date)
    statement = (
        statement.offset(skip)
        .limit(limit)
        .order_by(col(Notification.created_at).desc())
    )

    if include_relations:
        statement = statement.options(
            selectinload(Notification.scene).selectinload(Scene.images),  # type: ignore[arg-type]
            selectinload(Notification.scene).selectinload(Scene.interpretation),  # type: ignore[arg-type]
            selectinload(Notification.scene).selectinload(Scene.monitoring_aoi),  # type: ignore[arg-type]
            selectinload(Notification.interpretation),  # type: ignore[arg-type]
        )

    notifications = session.exec(statement).all()

    if include_relations:
        notification_data_with_relations: list[NotificationPublicWithRelations] = []
        for notification in notifications:
            notification_public = NotificationPublicWithRelations.model_validate(
                notification
            )
            if notification.interpretation:
                notification_public.interpretation = (
                    InterpretationPublic.model_validate(notification.interpretation)
                )
            notification_data_with_relations.append(notification_public)
        return NotificationsPublicWithRelations(
            data=notification_data_with_relations, count=count
        )

    return NotificationsPublic(data=notifications, count=count)


@router.patch(
    "/notifications/{notification_id}/read", response_model=NotificationPublic
)
def mark_notification_as_read(
    notification_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
) -> Notification:
    """Mark notification as read."""
    notification = session.exec(
        select(Notification)
        .where(Notification.id == notification_id)
        .options(
            selectinload(Notification.scene)  # type: ignore[arg-type]
            .selectinload(Scene.monitoring_aoi)  # type: ignore[arg-type]
            .selectinload(MonitoringAOI.monitoring),  # type: ignore[arg-type]
        )
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    owner_user_id = _get_notification_owner_user_id(notification)
    if not current_user.is_admin and owner_user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this notification",
        )

    if notification.read_at is None:
        notification.read_at = datetime.now(UTC)
        session.add(notification)
        session.commit()
        session.refresh(notification)

    return notification


@router.patch(
    "/notifications/{notification_id}/unread", response_model=NotificationPublic
)
def mark_notification_as_unread(
    notification_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
) -> Notification:
    """Mark notification as unread."""
    notification = session.exec(
        select(Notification)
        .where(Notification.id == notification_id)
        .options(
            selectinload(Notification.scene)  # type: ignore[arg-type]
            .selectinload(Scene.monitoring_aoi)  # type: ignore[arg-type]
            .selectinload(MonitoringAOI.monitoring)  # type: ignore[arg-type]
        )
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    owner_user_id = _get_notification_owner_user_id(notification)
    if not current_user.is_admin and owner_user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to access this notification",
        )

    if notification.read_at is not None:
        notification.read_at = None
        session.add(notification)
        session.commit()
        session.refresh(notification)

    return notification


@router.patch("/notifications/mark-all-read")
def mark_all_notifications_as_read(
    session: SessionDep,
    current_user: CurrentUser,
) -> Message:
    """Mark all notifications as read for current user."""
    statement = (
        select(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
        .where(col(Notification.read_at).is_(None))
    )

    notifications = session.exec(statement).all()
    count = 0
    for notification in notifications:
        notification.read_at = datetime.now(UTC)
        session.add(notification)
        count += 1

    session.commit()

    return Message(message=f"Marked {count} notifications as read")


@router.delete("/notifications/{notification_id}")
def delete_notification(
    notification_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUser,
) -> Message:
    """Delete single notification."""
    notification = session.exec(
        select(Notification)
        .where(Notification.id == notification_id)
        .options(
            selectinload(Notification.scene)  # type: ignore[arg-type]
            .selectinload(Scene.monitoring_aoi)  # type: ignore[arg-type]
            .selectinload(MonitoringAOI.monitoring)  # type: ignore[arg-type]
        )
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    owner_user_id = _get_notification_owner_user_id(notification)
    if not current_user.is_admin and owner_user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not allowed to delete this notification",
        )

    session.delete(notification)
    session.commit()

    return Message(message="Notification deleted successfully")


@router.delete("/notifications/bulk-delete")
def bulk_delete_notifications(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    older_than_days: Annotated[int, Query(ge=-1)] = 30,
) -> Message:
    """Bulk delete old notifications."""
    cutoff_date = datetime.now(UTC).replace(
        hour=0, minute=0, second=0, microsecond=0
    ) - timedelta(days=older_than_days)

    statement = (
        select(Notification)
        .join(Scene)
        .join(MonitoringAOI)
        .join(Monitoring)
        .where(Monitoring.user_id == current_user.id)
        .where(Notification.created_at < cutoff_date)
    )

    notifications = session.exec(statement).all()
    count = len(notifications)

    for notification in notifications:
        session.delete(notification)

    session.commit()

    return Message(
        message=f"Deleted {count} notifications older than {older_than_days} days"
    )
