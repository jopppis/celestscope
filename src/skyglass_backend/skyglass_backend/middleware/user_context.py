"""Middleware to set user ID in logging context."""

import logging
from collections.abc import Awaitable, Callable

import jwt
from fastapi import Request, Response
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from starlette.middleware.base import BaseHTTPMiddleware

from skyglass_backend.core import security
from skyglass_backend.core.config import settings
from skyglass_backend.core.logging import set_user_id
from skyglass_backend.models.token import TokenPayload

logger = logging.getLogger(__name__)


class UserContextMiddleware(BaseHTTPMiddleware):
    """Middleware to extract user ID from JWT token and set it in logging context."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Extract user ID from token and set in context."""
        user_id: str | None = None

        authorization = request.headers.get("Authorization")
        if authorization:
            try:
                scheme, token = authorization.split()
                if scheme.lower() == "bearer":
                    payload = jwt.decode(
                        token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
                    )
                    token_data = TokenPayload(**payload)
                    user_id = str(token_data.sub)
            except (ValueError, InvalidTokenError, ValidationError):
                pass

        set_user_id(user_id)
        response = await call_next(request)
        set_user_id(None)
        return response
