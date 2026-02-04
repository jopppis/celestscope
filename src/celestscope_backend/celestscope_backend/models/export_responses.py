"""GDPR export data models."""

from datetime import datetime
from uuid import UUID

from sqlmodel import SQLModel

from celestscope_backend.models.interpretation import InterpretationPublic
from celestscope_backend.models.monitoring import MonitoringPublic
from celestscope_backend.models.monitoring_aoi import MonitoringAOIPublic
from celestscope_backend.models.notification import NotificationPublic
from celestscope_backend.models.scene import ScenePublic
from celestscope_backend.models.user import UserPublic


class MonitoringExport(SQLModel):
    """Complete monitoring data export for GDPR compliance."""

    monitoring: MonitoringPublic
    aois: list[MonitoringAOIPublic]
    scenes: list[ScenePublic]
    interpretations: list[InterpretationPublic]


class UserDataExport(SQLModel):
    """Complete user data export for GDPR compliance."""

    user: UserPublic
    monitorings: list[MonitoringPublic]
    aois: list[MonitoringAOIPublic]
    scenes: list[ScenePublic]
    interpretations: list[InterpretationPublic]
    notifications: list[NotificationPublic]
    export_timestamp: datetime
    export_id: UUID
