"""Tests for ALTCHA CAPTCHA service."""

import base64
import hashlib
import hmac
import json
from unittest.mock import patch

from altcha import solve_challenge

from celestscope_backend.core.config import settings
from celestscope_backend.services.altcha import (
    _salt_expiry,
    _used_salts,
    generate_challenge,
    verify_captcha,
)


def _clear_salt_cache() -> None:
    """Clear the salt cache between tests."""
    _used_salts.clear()
    _salt_expiry.clear()


class TestGenerateChallenge:
    """Tests for challenge generation."""

    def test_generate_challenge_returns_valid_structure(self) -> None:
        """Test that generate_challenge returns all required fields."""
        challenge = generate_challenge()

        assert challenge.algorithm == "SHA-256"
        assert isinstance(challenge.challenge, str)
        assert len(challenge.challenge) > 0
        assert isinstance(challenge.maxnumber, int)
        assert challenge.maxnumber > 0
        assert isinstance(challenge.salt, str)
        assert len(challenge.salt) > 0
        assert isinstance(challenge.signature, str)
        assert len(challenge.signature) > 0


class TestVerifyCaptcha:
    """Tests for CAPTCHA verification."""

    def setup_method(self) -> None:
        """Clear salt cache and enable ALTCHA before each test."""
        _clear_salt_cache()
        # Re-enable ALTCHA for these tests (disabled globally in conftest.py)
        self._original_enabled = settings.ALTCHA_ENABLED
        settings.ALTCHA_ENABLED = True

    def teardown_method(self) -> None:
        """Restore original ALTCHA setting after each test."""
        settings.ALTCHA_ENABLED = self._original_enabled

    def test_verify_captcha_empty_payload(self) -> None:
        """Test that empty payload returns error."""
        is_valid, error = verify_captcha("")

        assert is_valid is False
        assert error == "CAPTCHA verification required"

    def test_verify_captcha_invalid_payload(self) -> None:
        """Test that invalid payload returns error."""
        is_valid, error = verify_captcha("invalid-base64-payload")

        assert is_valid is False
        assert error is not None

    @patch("celestscope_backend.services.altcha.settings")
    def test_verify_captcha_disabled(self, mock_settings) -> None:
        """Test that verification is skipped when disabled."""
        mock_settings.ALTCHA_ENABLED = False

        is_valid, error = verify_captcha("")

        assert is_valid is True
        assert error is None

    def test_verify_captcha_valid_solution(self) -> None:
        """Test that a valid solution is verified successfully."""
        # Generate a real challenge
        challenge = generate_challenge()

        # Solve the challenge using ALTCHA's solver
        solution = solve_challenge(
            algorithm=challenge.algorithm,
            challenge=challenge.challenge,
            salt=challenge.salt,
            max_number=challenge.maxnumber,
            start=0,
        )

        # Verify solution was found
        assert solution is not None, "Could not solve challenge"

        # Generate a valid signature for the challenge
        signature = hmac.new(
            settings.altcha_hmac_key.encode(),
            challenge.challenge.encode(),
            hashlib.sha256,
        ).hexdigest()

        payload_data = {
            "algorithm": challenge.algorithm,
            "challenge": challenge.challenge,
            "number": solution.number,
            "salt": challenge.salt,
            "signature": signature,
        }
        payload = base64.b64encode(json.dumps(payload_data).encode()).decode()

        is_valid, error = verify_captcha(payload)

        assert is_valid is True, f"Verification failed: {error}"
        assert error is None

    def test_verify_captcha_replay_attack(self) -> None:
        """Test that the same solution cannot be used twice."""
        # Generate a real challenge
        challenge = generate_challenge()

        # Solve the challenge
        solution = solve_challenge(
            algorithm=challenge.algorithm,
            challenge=challenge.challenge,
            salt=challenge.salt,
            max_number=challenge.maxnumber,
            start=0,
        )
        assert solution is not None

        signature = hmac.new(
            settings.altcha_hmac_key.encode(),
            challenge.challenge.encode(),
            hashlib.sha256,
        ).hexdigest()

        payload_data = {
            "algorithm": challenge.algorithm,
            "challenge": challenge.challenge,
            "number": solution.number,
            "salt": challenge.salt,
            "signature": signature,
        }
        payload = base64.b64encode(json.dumps(payload_data).encode()).decode()

        # First use should succeed
        is_valid1, error1 = verify_captcha(payload)
        assert is_valid1 is True, f"First verification failed: {error1}"

        # Second use (replay) should fail
        is_valid2, error2 = verify_captcha(payload)
        assert is_valid2 is False
        assert error2 == "CAPTCHA already used"
