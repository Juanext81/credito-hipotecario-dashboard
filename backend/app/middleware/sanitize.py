"""Input sanitization middleware.

Strips HTML/script tags from all string fields in the request body before
they reach route handlers. SQL injection prevention is handled at the
database layer by SQLAlchemy's parameterized queries.

Requirements: 6.6
Property 21: Input Sanitization
"""

from __future__ import annotations

import json
import re
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

_HTML_TAG_RE  = re.compile(r"<[^>]+>", re.IGNORECASE)
_SCRIPT_RE    = re.compile(
    r"<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>",
    re.IGNORECASE | re.DOTALL,
)


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        v = _SCRIPT_RE.sub("", value)
        v = _HTML_TAG_RE.sub("", v)
        return v
    if isinstance(value, dict):
        return {k: _sanitize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    return value


class InputSanitizationMiddleware:
    """Pure ASGI middleware — avoids BaseHTTPMiddleware body-caching issues."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method       = scope.get("method", "").upper()
        content_type = ""
        for name, value in scope.get("headers", []):
            if name.lower() == b"content-type":
                content_type = value.decode("latin-1").lower()
                break

        if method in ("POST", "PUT", "PATCH") and "application/json" in content_type:
            # Read the full body from the original receive
            body_parts: list[bytes] = []
            more_body = True
            while more_body:
                message = await receive()
                body_parts.append(message.get("body", b""))
                more_body = message.get("more_body", False)

            raw_body = b"".join(body_parts)

            try:
                parsed    = json.loads(raw_body)
                sanitized = _sanitize_value(parsed)
                new_body  = json.dumps(sanitized).encode("utf-8")
            except (json.JSONDecodeError, ValueError):
                new_body = raw_body

            # Update content-length header
            new_headers = []
            for name, value in scope.get("headers", []):
                if name.lower() == b"content-length":
                    new_headers.append((b"content-length", str(len(new_body)).encode()))
                else:
                    new_headers.append((name, value))
            scope = dict(scope)
            scope["headers"] = new_headers

            # Create a new receive callable that serves the sanitized body
            body_sent = False

            async def sanitized_receive():
                nonlocal body_sent
                if not body_sent:
                    body_sent = True
                    return {"type": "http.request", "body": new_body, "more_body": False}
                # Subsequent calls fall through (disconnect, etc.)
                return await receive()

            await self.app(scope, sanitized_receive, send)
        else:
            await self.app(scope, receive, send)
