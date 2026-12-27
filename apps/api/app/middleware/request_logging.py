"""
request_logging.py
------------------
Logs and counts every request, and turns unexpected errors into a clean 500.

The 500 is built here, inside CORS and request-id, and not by the outermost
Starlette handler: otherwise the browser gets it without CORS headers and only
sees "network error", and it never reaches the metrics.

Never logs the Authorization header, bodies or query parameters.
"""

import logging
import time

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings
from app.core.metrics import metrics


logger = logging.getLogger("app.request")


class RequestLoggingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.perf_counter()
        request_id = scope.get("state", {}).get("request_id", "-")
        status = None

        async def watch(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, watch)
        except Exception as exc:
            logger.exception(
                "unhandled_error path=%s request_id=%s exc_type=%s",
                scope["path"], request_id, type(exc).__name__,
            )
            if status is not None:
                raise
            body = {"detail": "Internal server error", "request_id": request_id}
            await JSONResponse(body, status_code=500)(scope, receive, watch)
        finally:
            final = status or 500
            metrics.record(final)
            if settings.request_logging:
                logger.log(
                    logging.ERROR if final >= 500 else logging.INFO,
                    "request_completed method=%s path=%s status=%s duration_ms=%s request_id=%s",
                    scope["method"], scope["path"], final,
                    round((time.perf_counter() - start) * 1000, 1), request_id,
                )
