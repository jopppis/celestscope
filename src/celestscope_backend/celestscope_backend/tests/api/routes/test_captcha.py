"""Tests for CAPTCHA route."""

from fastapi.testclient import TestClient

from celestscope_backend.core.config import settings


def test_get_captcha_challenge(client: TestClient) -> None:
    """Test getting a CAPTCHA challenge."""
    r = client.get(f"{settings.API_V1_STR}/captcha/challenge")

    assert r.status_code == 200
    data = r.json()
    assert "algorithm" in data
    assert data["algorithm"] == "SHA-256"
    assert "challenge" in data
    assert "maxnumber" in data
    assert "salt" in data
    assert "signature" in data


def test_get_captcha_challenge_unique(client: TestClient) -> None:
    """Test that each challenge is unique."""
    r1 = client.get(f"{settings.API_V1_STR}/captcha/challenge")
    r2 = client.get(f"{settings.API_V1_STR}/captcha/challenge")

    assert r1.status_code == 200
    assert r2.status_code == 200

    data1 = r1.json()
    data2 = r2.json()

    # Challenges should be different
    assert data1["challenge"] != data2["challenge"]
    assert data1["salt"] != data2["salt"]
