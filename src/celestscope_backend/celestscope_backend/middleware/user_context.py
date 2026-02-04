"""Middleware to set user ID and request ID in logging context."""

from collections.abc import Awaitable, Callable

import jwt
from fastapi import Request, Response
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from starlette.middleware.base import BaseHTTPMiddleware

from celestscope_backend.core import security
from celestscope_backend.core.config import settings
from celestscope_backend.core.logging import (
    bind_context,
    clear_context,
    generate_request_id,
)
from celestscope_backend.models.token import TokenPayload

REQUEST_ID_HEADER = "X-Request-ID"


class UserContextMiddleware(BaseHTTPMiddleware):
    """Middleware to extract user ID and request ID for logging context."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Extract user ID from token and set request ID in context."""
        request_id = request.headers.get(REQUEST_ID_HEADER) or generate_request_id()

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

        bind_context(request_id=request_id, user_id=user_id)

        response = await call_next(request)

        response.headers[REQUEST_ID_HEADER] = request_id

        # Clear all context after request completes
        clear_context()

        return response
