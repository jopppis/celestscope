"""Locust load testing for CelestScope API.

User behavior classes that simulate realistic API usage patterns.
Run with: locust -f locustfile.py --host http://localhost:8000
"""

import secrets
from typing import Any

from config import API_V1, HTTP_OK, TEST_USER_EMAIL, TEST_USER_PASSWORD
from gevent.lock import Semaphore
from locust import HttpUser, between, task

_token_lock = Semaphore()


class TokenCache:
    """Simple cache for shared tokens."""

    access_token: str | None = None
    refresh_token: str | None = None


_token_cache = TokenCache()


class AuthenticatedUser(HttpUser):
    """Base class for authenticated API users."""

    abstract = True
    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks

    access_token: str | None = None
    refresh_token: str | None = None

    def on_start(self) -> None:
        """Login and obtain JWT tokens on user start."""
        # Optimistic check
        if _token_cache.access_token:
            self.access_token = _token_cache.access_token
            self.refresh_token = _token_cache.refresh_token
            return

        with _token_lock:
            # Double check inside lock
            if _token_cache.access_token:
                self.access_token = _token_cache.access_token
                self.refresh_token = _token_cache.refresh_token
                return

            self.login()
            if self.access_token:
                _token_cache.access_token = self.access_token
                _token_cache.refresh_token = self.refresh_token

    def login(self) -> None:
        """Authenticate and store tokens."""
        response = self.client.post(
            f"{API_V1}/login/access-token",
            data={
                "username": TEST_USER_EMAIL,
                "password": TEST_USER_PASSWORD,
            },
            name="/login/access-token",
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            self.access_token = data.get("access_token")
            self.refresh_token = data.get("refresh_token")
        else:
            self.access_token = None
            self.refresh_token = None

    def auth_headers(self) -> dict[str, str]:
        """Return authorization headers."""
        if self.access_token:
            return {"Authorization": f"Bearer {self.access_token}"}
        return {}

    def authenticated_get(
        self, url: str, name: str | None = None, **kwargs: Any
    ) -> Any:
        """Make authenticated GET request."""
        return self.client.get(
            url,
            headers=self.auth_headers(),
            name=name or url,
            **kwargs,
        )

    def authenticated_post(
        self, url: str, name: str | None = None, **kwargs: Any
    ) -> Any:
        """Make authenticated POST request."""
        return self.client.post(
            url,
            headers=self.auth_headers(),
            name=name or url,
            **kwargs,
        )

    def authenticated_patch(
        self, url: str, name: str | None = None, **kwargs: Any
    ) -> Any:
        """Make authenticated PATCH request."""
        return self.client.patch(
            url,
            headers=self.auth_headers(),
            name=name or url,
            **kwargs,
        )


class MonitoringUser(AuthenticatedUser):
    """User that performs monitoring CRUD operations."""

    weight = 2  # Relative weight for mixed workload

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize with empty monitoring IDs list."""
        super().__init__(*args, **kwargs)
        self.monitoring_ids: list[str] = []

    @task(3)
    def list_monitorings(self) -> None:
        """List user's monitorings with pagination."""
        response = self.authenticated_get(
            f"{API_V1}/monitorings/?skip=0&limit=20",
            name="/monitorings/ [LIST]",
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            # Cache monitoring IDs for other operations
            self.monitoring_ids = [m["id"] for m in data.get("data", [])]

    @task(2)
    def get_monitoring_detail(self) -> None:
        """Get details of a specific monitoring."""
        if not self.monitoring_ids:
            return
        monitoring_id = secrets.choice(self.monitoring_ids)
        self.authenticated_get(
            f"{API_V1}/monitorings/{monitoring_id}",
            name="/monitorings/{id} [GET]",
        )

    @task(1)
    def list_monitorings_with_aois(self) -> None:
        """List monitorings including AOI data."""
        self.authenticated_get(
            f"{API_V1}/monitorings/?skip=0&limit=10&include_aois=true",
            name="/monitorings/ [LIST+AOIs]",
        )


class SceneViewerUser(AuthenticatedUser):
    """User that views satellite imagery scenes."""

    weight = 3  # Scene viewing is a common operation

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize with empty ID lists."""
        super().__init__(*args, **kwargs)
        self.monitoring_ids: list[str] = []
        self.scene_ids: list[str] = []

    def on_start(self) -> None:
        """Login and fetch initial monitoring list."""
        super().on_start()
        self._fetch_monitorings()

    def _fetch_monitorings(self) -> None:
        """Fetch user's monitorings to get IDs."""
        response = self.authenticated_get(
            f"{API_V1}/monitorings/?skip=0&limit=50",
            name="/monitorings/ [INIT]",
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            self.monitoring_ids = [m["id"] for m in data.get("data", [])]

    @task(3)
    def list_scenes_for_monitoring(self) -> None:
        """List scenes for a monitoring."""
        if not self.monitoring_ids:
            return
        monitoring_id = secrets.choice(self.monitoring_ids)
        response = self.authenticated_get(
            f"{API_V1}/monitorings/{monitoring_id}/scenes?skip=0&limit=20",
            name="/monitorings/{id}/scenes [LIST]",
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            self.scene_ids = [s["id"] for s in data.get("data", [])]

    @task(2)
    def get_scene_with_signed_url(self) -> None:
        """Get scene details with signed URL for image access."""
        if not self.scene_ids:
            return
        scene_id = secrets.choice(self.scene_ids)
        self.authenticated_get(
            f"{API_V1}/scenes/{scene_id}?include_signed_url=true",
            name="/scenes/{id} [GET+URL]",
        )

    @task(1)
    def list_all_user_scenes(self) -> None:
        """List all scenes across all user's monitorings."""
        self.authenticated_get(
            f"{API_V1}/scenes?skip=0&limit=20&include_relations=false",
            name="/scenes [LIST ALL]",
        )


class NotificationUser(AuthenticatedUser):
    """User that checks and manages notifications."""

    weight = 2

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize with empty notification IDs list."""
        super().__init__(*args, **kwargs)
        self.notification_ids: list[str] = []

    @task(4)
    def list_notifications(self) -> None:
        """List user's notifications."""
        response = self.authenticated_get(
            f"{API_V1}/notifications?skip=0&limit=20",
            name="/notifications [LIST]",
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            self.notification_ids = [n["id"] for n in data.get("data", [])]

    @task(3)
    def check_unread_notifications(self) -> None:
        """Check for unread notifications."""
        self.authenticated_get(
            f"{API_V1}/notifications?read=false&limit=1",
            name="/notifications [UNREAD COUNT]",
        )

    @task(1)
    def mark_notification_read(self) -> None:
        """Mark a notification as read."""
        if not self.notification_ids:
            return
        notification_id = secrets.choice(self.notification_ids)
        self.authenticated_patch(
            f"{API_V1}/notifications/{notification_id}/read",
            name="/notifications/{id}/read [MARK READ]",
        )


class HealthCheckUser(HttpUser):
    """Unauthenticated user that hits health endpoints."""

    weight = 1
    wait_time = between(2, 5)

    @task
    def health_check(self) -> None:
        """Basic health check endpoint."""
        self.client.get(
            f"{API_V1}/utils/health-check/",
            name="/utils/health-check/",
        )


class MixedWorkloadUser(AuthenticatedUser):
    """Simulates realistic mixed API usage patterns."""

    weight = 5  # Higher weight - most common user type

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize with empty ID lists."""
        super().__init__(*args, **kwargs)
        self.monitoring_ids: list[str] = []
        self.scene_ids: list[str] = []

    def on_start(self) -> None:
        """Login and fetch initial data."""
        super().on_start()
        self._fetch_initial_data()

    def _fetch_initial_data(self) -> None:
        """Fetch monitorings and scenes to populate IDs."""
        response = self.authenticated_get(
            f"{API_V1}/monitorings/?skip=0&limit=50",
            name="/monitorings/ [INIT]",
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            self.monitoring_ids = [m["id"] for m in data.get("data", [])]

    @task(5)
    def browse_monitorings(self) -> None:
        """Browse monitoring list - most common action."""
        self.authenticated_get(
            f"{API_V1}/monitorings/?skip=0&limit=20&include_aois=false",
            name="/monitorings/ [BROWSE]",
        )

    @task(4)
    def view_monitoring_scenes(self) -> None:
        """View scenes for a monitoring."""
        if not self.monitoring_ids:
            return
        monitoring_id = secrets.choice(self.monitoring_ids)
        response = self.authenticated_get(
            f"{API_V1}/monitorings/{monitoring_id}/scenes?skip=0&limit=20",
            name="/monitorings/{id}/scenes [VIEW]",
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            self.scene_ids = [s["id"] for s in data.get("data", [])]

    @task(3)
    def check_notifications(self) -> None:
        """Check notification count."""
        self.authenticated_get(
            f"{API_V1}/notifications?read=false&limit=1",
            name="/notifications [UNREAD COUNT]",
        )

    @task(2)
    def view_scene_detail(self) -> None:
        """View individual scene with details."""
        if not self.scene_ids:
            return
        scene_id = secrets.choice(self.scene_ids)
        self.authenticated_get(
            f"{API_V1}/scenes/{scene_id}?include_signed_url=true&include_relations=true",
            name="/scenes/{id} [DETAIL]",
        )

    @task(1)
    def get_monitoring_detail(self) -> None:
        """View monitoring configuration."""
        if not self.monitoring_ids:
            return
        monitoring_id = secrets.choice(self.monitoring_ids)
        self.authenticated_get(
            f"{API_V1}/monitorings/{monitoring_id}",
            name="/monitorings/{id} [DETAIL]",
        )
