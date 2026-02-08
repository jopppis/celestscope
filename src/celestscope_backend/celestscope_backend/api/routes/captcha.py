"""CAPTCHA routes for ALTCHA challenge generation."""

from fastapi import APIRouter
from pydantic import BaseModel

from celestscope_backend.services.altcha import generate_challenge

router = APIRouter(prefix="/captcha", tags=["captcha"])


class ChallengeResponse(BaseModel):
    """ALTCHA challenge response."""

    algorithm: str
    challenge: str
    maxnumber: int
    salt: str
    signature: str


@router.get("/challenge")
def get_captcha_challenge() -> ChallengeResponse:
    """Get a new CAPTCHA challenge.

    Returns a proof-of-work challenge that the client widget will solve.
    The solution must be submitted with the registration request.

    Returns:
        ChallengeResponse containing the challenge data.
    """
    challenge = generate_challenge()
    return ChallengeResponse(
        algorithm=challenge.algorithm,
        challenge=challenge.challenge,
        maxnumber=challenge.maxnumber,
        salt=challenge.salt,
        signature=challenge.signature,
    )
