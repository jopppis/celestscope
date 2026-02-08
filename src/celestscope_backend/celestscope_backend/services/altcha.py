"""ALTCHA CAPTCHA service.

Provides challenge generation and solution verification using proof-of-work.
ALTCHA is a European, GDPR-compliant CAPTCHA alternative that uses
computational proof-of-work instead of user tracking.
"""

import base64
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from altcha import ChallengeOptions, create_challenge, verify_solution

from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import get_logger

logger = get_logger(__name__)

# In-memory cache for used challenge salts (replay protection)
# Should use redis because this is worker specific
_used_salts: set[str] = set()
_salt_expiry: dict[str, datetime] = {}


def _cleanup_expired_salts() -> None:
    """Remove expired salts from the replay protection cache."""
    now = datetime.now(UTC)
    expired = [salt for salt, expiry in _salt_expiry.items() if expiry < now]
    for salt in expired:
        _used_salts.discard(salt)
        _salt_expiry.pop(salt, None)


def _is_salt_used(salt: str) -> bool:
    """Check if a salt has already been used (replay protection)."""
    _cleanup_expired_salts()
    return salt in _used_salts


def _mark_salt_used(salt: str) -> None:
    """Mark a salt as used to prevent replay attacks."""
    _used_salts.add(salt)
    # Keep salt in cache for the challenge expiration period
    _salt_expiry[salt] = datetime.now(UTC) + timedelta(
        minutes=settings.ALTCHA_EXPIRE_MINUTES
    )


@dataclass
class CaptchaChallenge:
    """ALTCHA challenge data for API response."""

    algorithm: str
    challenge: str
    maxnumber: int
    salt: str
    signature: str


def generate_challenge() -> CaptchaChallenge:
    """Generate a new ALTCHA challenge.

    Returns:
        CaptchaChallenge containing the challenge data to send to client.
    """
    options = ChallengeOptions(
        expires=datetime.now(UTC) + timedelta(minutes=settings.ALTCHA_EXPIRE_MINUTES),
        max_number=settings.ALTCHA_MAX_NUMBER,
        hmac_key=settings.altcha_hmac_key,
    )

    challenge = create_challenge(options)

    logger.debug("generated captcha challenge", salt=challenge.salt[:8])

    return CaptchaChallenge(
        algorithm=challenge.algorithm,
        challenge=challenge.challenge,
        maxnumber=challenge.max_number,
        salt=challenge.salt,
        signature=challenge.signature,
    )


def verify_captcha(payload: str) -> tuple[bool, str | None]:  # noqa: PLR0911
    """Verify an ALTCHA solution payload.

    Args:
        payload: Base64-encoded JSON payload from the ALTCHA widget.

    Returns:
        Tuple of (is_valid, error_message).
        If is_valid is True, error_message is None.
        If is_valid is False, error_message contains the reason.
    """
    if not settings.ALTCHA_ENABLED:
        logger.debug("captcha verification skipped (disabled)")
        return True, None

    if not payload:
        return False, "CAPTCHA verification required"

    try:
        # Decode payload to extract salt for replay check
        try:
            payload_data = json.loads(base64.b64decode(payload))
            salt = payload_data.get("salt", "")
        except (json.JSONDecodeError, ValueError):
            return False, "Invalid CAPTCHA payload"

        # Check for replay attack
        if _is_salt_used(salt):
            logger.warning("captcha replay attack detected", salt=salt[:8])
            return False, "CAPTCHA already used"

        ok, err = verify_solution(payload, settings.altcha_hmac_key, check_expires=True)

        if err:
            logger.warning("captcha verification failed", error=err)
            return False, "CAPTCHA verification failed"

        if not ok:
            logger.warning("captcha verification invalid")
            return False, "Invalid CAPTCHA solution"

        # Mark salt as used to prevent replay
        _mark_salt_used(salt)

    except Exception:
        logger.exception("captcha verification error")
        return False, "Internal verification error"

    else:
        logger.debug("captcha verified successfully")
        return True, None
