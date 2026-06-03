"""
request_id.py
-------------
Middleware that attaches a unique X-Request-ID to every request and response.

- Reads X-Request-ID from the incoming request header if present.
- Generates a UUID4 if the header is missing.
- Stores the ID in request.state.request_id for use in logs and error responses.
- Echoes the ID in the X-Request-ID response header.
"""

import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
