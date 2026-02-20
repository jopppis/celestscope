"""Tests for admin API routes."""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

import httpx
from fastapi.testclient import TestClient
from sqlmodel import Session

from celestscope_backend.core.config import settings
from celestscope_backend.models import (
    Interpretation,
    Monitoring,
    MonitoringAOI,
    MonitoringType,
    Notification,
    Scene,
    User,
)


def test_list_all_monitorings_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    test_monitoring: Monitoring,
    test_monitoring_alt: Monitoring,
) -> None:
    """Test that only admins can list all monitorings."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403

    response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 2
    assert len(data["data"]) >= 2


def test_list_all_monitorings_with_filters(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_monitoring: Monitoring,
    test_inactive_monitoring: Monitoring,
    test_user: User,
) -> None:
    """Test filtering monitorings by user_id and active status."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings?user_id={test_user.id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 2
    for monitoring in data["data"]:
        assert monitoring["user_id"] == str(test_user.id)

    response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings?active=true",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    for monitoring in data["data"]:
        assert monitoring["active"] == True

    response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings?active=false",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    for monitoring in data["data"]:
        assert monitoring["active"] == False


def test_list_all_monitorings_with_search(
    client: TestClient,
    db_session: Session,
    superuser_token_headers: dict[str, str],
    test_user: User,
) -> None:
    """Test admin monitoring search filter."""
    monitorings = [
        Monitoring(
            user_id=test_user.id,
            name="Alpha Admin Monitoring",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition="alpha",
            active=True,
        ),
        Monitoring(
            user_id=test_user.id,
            name="Zulu Admin Monitoring",
            monitoring_type=MonitoringType.WILDFIRE_DETECTION,
            active=True,
        ),
    ]
    db_session.add_all(monitorings)
    db_session.commit()

    search_response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings?search=alpha admin",
        headers=superuser_token_headers,
    )
    assert search_response.status_code == 200
    search_data = search_response.json()
    assert search_data["count"] == 1
    assert search_data["data"][0]["name"] == "Alpha Admin Monitoring"


def test_list_all_monitorings_with_name_sort(
    client: TestClient,
    db_session: Session,
    superuser_token_headers: dict[str, str],
    test_user: User,
) -> None:
    """Test admin monitoring sorting by name."""
    monitorings = [
        Monitoring(
            user_id=test_user.id,
            name="Gamma Admin Monitoring",
            monitoring_type=MonitoringType.WILDFIRE_DETECTION,
            active=True,
        ),
        Monitoring(
            user_id=test_user.id,
            name="Alpha Admin Monitoring",
            monitoring_type=MonitoringType.NATURAL_LANGUAGE,
            monitoring_definition="alpha",
            active=True,
        ),
        Monitoring(
            user_id=test_user.id,
            name="Zulu Admin Monitoring",
            monitoring_type=MonitoringType.WILDFIRE_DETECTION,
            active=True,
        ),
    ]
    db_session.add_all(monitorings)
    db_session.commit()

    sort_response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings?sort_by=name&sort_order=asc",
        headers=superuser_token_headers,
    )
    assert sort_response.status_code == 200
    sort_data = sort_response.json()
    assert sort_data["data"][0]["name"] <= sort_data["data"][1]["name"]
    assert sort_data["data"][1]["name"] <= sort_data["data"][2]["name"]


def test_list_all_scenes_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    test_scene: Scene,
) -> None:
    """Test that only admins can list all scenes."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/scenes",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403

    response = client.get(
        f"{settings.API_V1_STR}/admin/scenes",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 1


def test_list_all_scenes_with_filters(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_scene: Scene,
    test_scene_alt: Scene,
) -> None:
    """Test filtering scenes by processed status."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/scenes?processed=true",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    for scene in data["data"]:
        assert scene["processed"] == True

    response = client.get(
        f"{settings.API_V1_STR}/admin/scenes?processed=false",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    for scene in data["data"]:
        assert scene["processed"] == False


def test_list_all_scenes_with_skipped_filter(
    client: TestClient,
    db_session: Session,
    superuser_token_headers: dict[str, str],
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test admin scenes skipped filter."""
    unskipped_scene = Scene(
        datatake_id="ADMIN-UNSKIPPED-DATAKE",
        monitoring_aoi_id=test_monitoring_aoi.id,
        skipped=False,
        processed=False,
    )
    db_session.add(unskipped_scene)
    skipped_scene = Scene(
        datatake_id="ADMIN-SKIPPED-DATAKE",
        monitoring_aoi_id=test_monitoring_aoi.id,
        skipped=True,
        processed=False,
    )
    db_session.add(skipped_scene)
    db_session.commit()

    skipped_response = client.get(
        f"{settings.API_V1_STR}/admin/scenes?skipped=true",
        headers=superuser_token_headers,
    )
    assert skipped_response.status_code == 200
    skipped_data = skipped_response.json()
    assert any(scene["id"] == str(skipped_scene.id) for scene in skipped_data["data"])
    assert all(scene["id"] != str(unskipped_scene.id) for scene in skipped_data["data"])


def test_list_all_scenes_with_search_filter(
    client: TestClient,
    db_session: Session,
    superuser_token_headers: dict[str, str],
    test_monitoring_aoi: MonitoringAOI,
) -> None:
    """Test admin scenes search filter."""
    skipped_scene = Scene(
        datatake_id="ADMIN-SKIPPED-DATAKE",
        monitoring_aoi_id=test_monitoring_aoi.id,
        skipped=True,
        processed=False,
    )
    db_session.add(skipped_scene)
    db_session.commit()

    search_response = client.get(
        f"{settings.API_V1_STR}/admin/scenes?search=ADMIN-SKIPPED-DATAKE",
        headers=superuser_token_headers,
    )
    assert search_response.status_code == 200
    search_data = search_response.json()
    assert search_data["count"] == 1
    assert search_data["data"][0]["id"] == str(skipped_scene.id)


def test_list_all_scenes_with_date_filters(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_scene: Scene,
) -> None:
    """Test filtering scenes by date range."""
    from urllib.parse import quote

    start_date = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    end_date = (datetime.now(UTC) + timedelta(days=1)).isoformat()

    response = client.get(
        f"{settings.API_V1_STR}/admin/scenes?start_date={quote(start_date)}&end_date={quote(end_date)}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 1


def test_list_all_interpretations_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    test_interpretation: Interpretation,
) -> None:
    """Test that only admins can list all interpretations."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/interpretations",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403

    response = client.get(
        f"{settings.API_V1_STR}/admin/interpretations",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 1


def test_list_all_interpretations_with_filters(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_interpretation: Interpretation,
    test_interpretation_no_alert: Interpretation,
) -> None:
    """Test filtering interpretations by alert_triggered."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/interpretations?alert_triggered=true",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    for interpretation in data["data"]:
        assert interpretation["alert_triggered"] == True

    response = client.get(
        f"{settings.API_V1_STR}/admin/interpretations?alert_triggered=false",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    for interpretation in data["data"]:
        assert interpretation["alert_triggered"] == False


def test_list_all_notifications_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    test_notification: Notification,
) -> None:
    """Test that only admins can list all notifications."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/notifications",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403

    response = client.get(
        f"{settings.API_V1_STR}/admin/notifications",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 1


def test_list_all_notifications_with_filters(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_notification: Notification,
    test_notification_alt: Notification,
) -> None:
    """Test filtering notifications by delivery_status."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/notifications?email_delivery_status=pending",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    for notification in data["data"]:
        assert notification["email_delivery_status"] == "pending"


def test_get_system_stats_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    test_notification: Notification,
) -> None:
    """Test that only admins can get system stats."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/stats",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403

    response = client.get(
        f"{settings.API_V1_STR}/admin/stats",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "total_users" in data
    assert "total_monitorings" in data
    assert "active_monitorings" in data
    assert "total_scenes" in data
    assert "processed_scenes" in data
    assert "unprocessed_scenes" in data
    assert "total_interpretations" in data
    assert "total_alerts" in data
    assert "total_notifications" in data
    assert "total_images" in data
    assert data["total_monitorings"] >= 1
    assert data["total_scenes"] >= 1
    assert data["total_interpretations"] >= 1
    assert data["total_notifications"] >= 1


def test_list_scheduler_jobs_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test that only admins can list scheduler jobs."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/scheduler/jobs",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403

    with patch("celestscope_backend.api.routes.admin.httpx.AsyncClient") as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.get.return_value = Mock(
            status_code=200,
            json=lambda: {
                "data": [
                    {
                        "id": "test_job",
                        "name": "Test Job",
                        "next_run_time": "2024-01-01T00:00:00Z",
                        "trigger": "interval[0:01:00]",
                    }
                ],
                "count": 1,
            },
        )
        mock_instance.get.return_value.raise_for_status = Mock()

        response = client.get(
            f"{settings.API_V1_STR}/admin/scheduler/jobs",
            headers=superuser_token_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "count" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) > 0
        assert data["count"] > 0
        for job in data["data"]:
            assert "id" in job
            assert "name" in job
            assert "next_run_time" in job
            assert "trigger" in job
        mock_instance.get.assert_called_once()


def test_run_scheduler_job_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test that only admins can run scheduler jobs."""
    response = client.post(
        f"{settings.API_V1_STR}/admin/scheduler/jobs/process_active_monitorings/run",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403


def test_run_scheduler_job_success(
    client: TestClient,
    superuser_token_headers: dict[str, str],
) -> None:
    """Test running a scheduler job."""
    with patch("celestscope_backend.api.routes.admin.httpx.AsyncClient") as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.post.return_value = Mock(
            status_code=200, json=lambda: {"message": "Job triggered successfully"}
        )
        mock_instance.post.return_value.raise_for_status = Mock()

        response = client.post(
            f"{settings.API_V1_STR}/admin/scheduler/jobs/process_active_monitorings/run",
            headers=superuser_token_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "triggered successfully" in data["message"]
        mock_instance.post.assert_called_once()


def test_run_scheduler_job_not_found(
    client: TestClient,
    superuser_token_headers: dict[str, str],
) -> None:
    """Test running a non-existent scheduler job."""
    with patch("celestscope_backend.api.routes.admin.httpx.AsyncClient") as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.post.return_value = Mock(status_code=404)
        mock_instance.post.return_value.raise_for_status.side_effect = (
            httpx.HTTPStatusError(
                "Not Found",
                request=Mock(),
                response=mock_instance.post.return_value,
            )
        )

        response = client.post(
            f"{settings.API_V1_STR}/admin/scheduler/jobs/non_existent_job/run",
            headers=superuser_token_headers,
        )
        assert response.status_code == 404


def test_pause_scheduler_job_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test that only admins can pause scheduler jobs."""
    response = client.patch(
        f"{settings.API_V1_STR}/admin/scheduler/jobs/process_active_monitorings/pause",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403


def test_pause_scheduler_job_success(
    client: TestClient,
    superuser_token_headers: dict[str, str],
) -> None:
    """Test pausing a scheduler job."""
    with patch("celestscope_backend.api.routes.admin.httpx.AsyncClient") as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.patch.return_value = Mock(
            status_code=200, json=lambda: {"message": "Job paused successfully"}
        )
        mock_instance.patch.return_value.raise_for_status = Mock()

        response = client.patch(
            f"{settings.API_V1_STR}/admin/scheduler/jobs/process_active_monitorings/pause",
            headers=superuser_token_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "paused successfully" in data["message"]
        mock_instance.patch.assert_called_once()


def test_resume_scheduler_job_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    """Test that only admins can resume scheduler jobs."""
    response = client.patch(
        f"{settings.API_V1_STR}/admin/scheduler/jobs/process_active_monitorings/resume",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403


def test_resume_scheduler_job_success(
    client: TestClient,
    superuser_token_headers: dict[str, str],
) -> None:
    """Test resuming a scheduler job."""
    with patch("celestscope_backend.api.routes.admin.httpx.AsyncClient") as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.patch.return_value = Mock(
            status_code=200, json=lambda: {"message": "Job resumed successfully"}
        )
        mock_instance.patch.return_value.raise_for_status = Mock()

        response = client.patch(
            f"{settings.API_V1_STR}/admin/scheduler/jobs/process_active_monitorings/resume",
            headers=superuser_token_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "resumed successfully" in data["message"]
        mock_instance.patch.assert_called_once()


def test_reprocess_scene_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    test_scene_alt: Scene,
) -> None:
    """Test that only admins can reprocess scenes."""
    response = client.post(
        f"{settings.API_V1_STR}/admin/scenes/{test_scene_alt.id}/reprocess",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403


def test_reprocess_scene_success(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_scene_alt: Scene,
    test_interpretation_alt: Interpretation,
) -> None:
    """Test reprocessing a scene."""
    with patch("celestscope_backend.api.routes.admin.httpx.AsyncClient") as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.post.return_value = Mock(
            status_code=200,
            json=lambda: {
                "message": f"Reprocessing scene '{test_scene_alt.id}' triggered"
            },
        )
        mock_instance.post.return_value.raise_for_status = Mock()

        response = client.post(
            f"{settings.API_V1_STR}/admin/scenes/{test_scene_alt.id}/reprocess",
            headers=superuser_token_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "triggered" in data["message"].lower()
        mock_instance.post.assert_called_once()


def test_reprocess_scene_not_found(
    client: TestClient,
    superuser_token_headers: dict[str, str],
) -> None:
    """Test reprocessing a non-existent scene."""
    import uuid

    fake_id = uuid.uuid4()
    response = client.post(
        f"{settings.API_V1_STR}/admin/scenes/{fake_id}/reprocess",
        headers=superuser_token_headers,
    )
    assert response.status_code == 404


def test_monitorings_pagination_works(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_monitoring: Monitoring,
    test_monitoring_alt: Monitoring,
) -> None:
    """Test pagination for list endpoints."""
    response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings?skip=0&limit=1",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 1
    assert data["count"] >= 2

    response = client.get(
        f"{settings.API_V1_STR}/admin/monitorings?skip=1&limit=1",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 1


def test_trigger_monitoring_processing_admin_only(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    test_monitoring: Monitoring,
) -> None:
    """Test that only admins can trigger monitoring processing."""
    response = client.post(
        f"{settings.API_V1_STR}/admin/monitorings/{test_monitoring.id}/trigger",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403


def test_trigger_monitoring_processing_success(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_monitoring: Monitoring,
) -> None:
    """Test triggering monitoring processing."""
    with patch("celestscope_backend.api.routes.admin.httpx.AsyncClient") as mock_client:
        mock_instance = mock_client.return_value.__aenter__.return_value
        mock_instance.post.return_value = Mock(
            status_code=200,
            json=lambda: {
                "message": f"Processing monitoring '{test_monitoring.id}' triggered"
            },
        )
        mock_instance.post.return_value.raise_for_status = Mock()

        response = client.post(
            f"{settings.API_V1_STR}/admin/monitorings/{test_monitoring.id}/trigger",
            headers=superuser_token_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "triggered" in data["message"]
        mock_instance.post.assert_called_once()


def test_trigger_monitoring_processing_not_found(
    client: TestClient,
    superuser_token_headers: dict[str, str],
) -> None:
    """Test triggering processing for a non-existent monitoring."""
    import uuid

    fake_id = uuid.uuid4()
    response = client.post(
        f"{settings.API_V1_STR}/admin/monitorings/{fake_id}/trigger",
        headers=superuser_token_headers,
    )
    assert response.status_code == 404
