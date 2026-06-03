"""
request_logging.py
------------------
Middleware that logs each request with method, path, status, duration and request_id.

Disabled when settings.request_logging is False.

Security:
- Never logs Authorization header.
- Never logs request body.
- Never logs query parameters named 'password', 'token', 'secret', 'key'.
- User_id is logged as "anonymous" if not resolved (auth runs after middleware).
"""

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings
from app.core.metrics import metrics


logger = logging.getLogger("app.request")

_SENSITIVE_PATHS = {"/auth/login", "/auth/register"}


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        request_id = getattr(request.state, "request_id", "-")

        response: Response = await call_next(request)

        duration_ms = round((time.perf_counter() - start) * 1000, 1)
        status = response.status_code
        path = request.url.path

        # Record in metrics (always, regardless of REQUEST_LOGGING flag)
        metrics.record(status)

        if not settings.request_logging:
            return response

        # Skip sensitive paths from detailed logging
        if path in _SENSITIVE_PATHS:
            logger.info(
                "request_completed method=%s path=%s status=%s duration_ms=%s request_id=%s",
                request.method, path, status, duration_ms, request_id,
            )
            return response

        level = logging.ERROR if status >= 500 else logging.INFO
        logger.log(
            level,
            "request_completed method=%s path=%s status=%s duration_ms=%s request_id=%s",
            request.method, path, status, duration_ms, request_id,
        )
        return response
