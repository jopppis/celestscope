"""Utility routes."""

from fastapi import APIRouter, Depends
from pydantic.networks import EmailStr

from celestscope_backend import utils
from celestscope_backend.api.deps import get_current_active_superuser
from celestscope_backend.models import Message

router = APIRouter(prefix="/utils", tags=["utils"])


@router.post(
    "/test-email/",
    dependencies=[Depends(get_current_active_superuser)],
    status_code=201,
)
def test_email(email_to: EmailStr) -> Message:
    """Test emails."""
    email_data = utils.email.generate_test_email(email_to=email_to)
    utils.email.send_email(
        email_to=email_to,
        subject=email_data.subject,
        html_content=email_data.html_content,
    )
    return Message(message="Test email sent")


@router.get("/health-check/")
async def health_check() -> bool:
    """Health check endpoint."""
    return True
