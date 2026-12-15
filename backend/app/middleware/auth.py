"""JWT authentication middleware.

Validates RS256 tokens on every non-public route and populates
``request.state.user`` with the decoded payload.

Public routes (no token required):
  - POST /v1/auth/login
  - POST /v1/auth/refresh
  - GET  /health
  - GET  /docs
  - GET  /openapi.json
  - GET  /redoc

Requirements: 1.5, 5.2
Property 4: Unauthenticated Request Rejection
"""

from __future__ import annotations

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from jose import JWTError
from starlette.middleware.base import BaseHTTPMiddleware

from app.auth.tokens import decode_access_token

# Routes that do not require a JWT.
_PUBLIC_PATHS: frozenset[str] = frozenset(
    {
        "/v1/auth/login",
        "/v1/auth/refresh",
        "/health",
    }
)

# OpenAPI routes that require JWT — served by FastAPI but protected here.
_OPENAPI_PATHS: frozenset[str] = frozenset({"/docs", "/openapi.json", "/redoc"})


class JWTAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in _PUBLIC_PATHS:
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"error": "AUTH_TOKEN_MISSING", "detail": "Authorization header missing or malformed"},
            )

        token = auth_header[len("Bearer "):]
        try:
            payload = decode_access_token(token)
        except JWTError:
            return JSONResponse(
                status_code=401,
                content={"error": "AUTH_TOKEN_INVALID", "detail": "Token is invalid or expired"},
            )

        request.state.user = payload
        return await call_next(request)
