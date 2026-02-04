"""Tests for push subscription API routes."""

from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from celestscope_backend.core.config import settings
from celestscope_backend.models.push_subscription import PushSubscription
from celestscope_backend.models.user import User
from celestscope_backend.tests.testing_utils.user import (
    authentication_token_from_email,
)


def test_get_push_config(
    client: TestClient,
    db_session: Session,
    test_user: User,
) -> None:
    """Test getting push configuration (VAPID public key)."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    with patch(
        "celestscope_backend.core.config.settings.VAPID_PUBLIC_KEY", "test-public-key"
    ):
        response = client.get(
            f"{settings.API_V1_STR}/notifications/push/config",
            headers=headers,
        )
        assert response.status_code == 200
        content = response.json()
        assert content["publicKey"] == "test-public-key"


def test_subscribe_push(
    client: TestClient,
    db_session: Session,
    test_user: User,
) -> None:
    """Test subscribing to push notifications."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    subscription_data = {
        "endpoint": "https://fcm.googleapis.com/fcm/send/test-endpoint",
        "p256dh": "test-p256dh-key",
        "auth": "test-auth-key",
    }

    response = client.post(
        f"{settings.API_V1_STR}/notifications/push/subscribe",
        headers=headers,
        json=subscription_data,
    )

    assert response.status_code == 200
    content = response.json()
    assert content["message"] == "Subscribed successfully"

    # Verify existing subscriptions in DB
    stmt = select(PushSubscription).where(
        PushSubscription.user_id == test_user.id,
        PushSubscription.endpoint == subscription_data["endpoint"],
    )
    result = db_session.exec(stmt).first()
    assert result is not None
    assert result.p256dh == "test-p256dh-key"
    assert result.auth == "test-auth-key"


def test_subscribe_push_updates_existing(
    client: TestClient,
    db_session: Session,
    test_user: User,
) -> None:
    """Test that subscribing with same endpoint updates keys."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    # Create initial subscription
    subscription = PushSubscription(
        user_id=test_user.id,
        endpoint="https://fcm.googleapis.com/fcm/send/test-endpoint-update",
        p256dh="old-key",
        auth="old-auth",
    )
    db_session.add(subscription)
    db_session.commit()

    new_data = {
        "endpoint": "https://fcm.googleapis.com/fcm/send/test-endpoint-update",
        "p256dh": "new-key",
        "auth": "new-auth",
    }

    response = client.post(
        f"{settings.API_V1_STR}/notifications/push/subscribe",
        headers=headers,
        json=new_data,
    )

    assert response.status_code == 200

    db_session.refresh(subscription)
    assert subscription.p256dh == "new-key"
    assert subscription.auth == "new-auth"


def test_unsubscribe_push(
    client: TestClient,
    db_session: Session,
    test_user: User,
) -> None:
    """Test unsubscribing from push notifications."""
    from celestscope_backend.tests.testing_utils.user import (
        authentication_token_from_email,
    )

    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    endpoint = "https://fcm.googleapis.com/fcm/send/test-endpoint-delete"
    subscription = PushSubscription(
        user_id=test_user.id,
        endpoint=endpoint,
        p256dh="key",
        auth="auth",
    )
    db_session.add(subscription)
    db_session.commit()
    sub_id = subscription.id

    response = client.delete(
        f"{settings.API_V1_STR}/notifications/push/subscribe",
        headers=headers,
        params={"endpoint": endpoint},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Unsubscribed successfully"

    db_session.expire_all()
    result = db_session.get(PushSubscription, sub_id)
    assert result is None


def test_unsubscribe_push_nonexistent(
    client: TestClient,
    test_user: User,
    db_session: Session,
) -> None:
    """Test unsubscribing a non-existent endpoint doesn't fail."""
    headers = authentication_token_from_email(
        client=client, email=test_user.email, db_session=db_session
    )

    response = client.delete(
        f"{settings.API_V1_STR}/notifications/push/subscribe",
        headers=headers,
        params={"endpoint": "https://nonexistent.com"},
    )
    assert response.status_code == 200
