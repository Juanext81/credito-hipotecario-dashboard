"""FastAPI application entry point.

Assembles the full middleware stack and registers all routers.

Middleware order (outer → inner):
  1. TrustedHostMiddleware         — block requests with invalid Host header
  2. HTTPSRedirectMiddleware        — redirect HTTP → HTTPS (disabled in dev)
  3. DeprecationHeaderMiddleware    — attach Deprecation header to /v0/* responses
  4. InputSanitizationMiddleware    — strip HTML/script from request bodies
  5. RateLimitMiddleware            — 1,000 req/min per authenticated client
  6. JWTAuthMiddleware              — validate RS256 token; populate request.state.user
  7. RBACMiddleware                 — enforce role-based access per route

Requirements: 5.4, 5.5, 6.1, 7.4
"""

from __future__ import annotations

import os

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.httpsredirect import HTTPSRedirectMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.middleware.auth import JWTAuthMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.rbac import RBACMiddleware
from app.middleware.sanitize import InputSanitizationMiddleware
from app.routers import ai, auth, batch_import, constructoras, credit_answers, health

# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Crédito Hipotecario API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ---------------------------------------------------------------------------
# Deprecation warning middleware (class-based so it wraps ALL inner layers)
# ---------------------------------------------------------------------------

class DeprecationHeaderMiddleware(BaseHTTPMiddleware):
    """Attach Deprecation headers to any response for /v0/* paths.

    Registered as the outermost application middleware so it fires even when
    inner middleware (e.g. JWTAuthMiddleware) short-circuits with a 401.
    Requirements: 5.4
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        if request.url.path.startswith("/v0/"):
            response.headers["Deprecation"] = "true"
            response.headers["Sunset"] = "Sat, 01 Jan 2025 00:00:00 GMT"
            response.headers["Link"] = '</v1/>; rel="successor-version"'
        return response

# ---------------------------------------------------------------------------
# Middleware stack (registered in reverse; last-added = outermost)
# ---------------------------------------------------------------------------

# Innermost first.
app.add_middleware(RBACMiddleware)
app.add_middleware(JWTAuthMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(InputSanitizationMiddleware)
app.add_middleware(DeprecationHeaderMiddleware)   # outermost app middleware

# HTTPS redirect — only in production.
if os.environ.get("ENVIRONMENT", "development") == "production":
    app.add_middleware(HTTPSRedirectMiddleware)

allowed_hosts = os.environ.get("ALLOWED_HOSTS", "*").split(",")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(constructoras.router)
app.include_router(credit_answers.router)
app.include_router(batch_import.router)
app.include_router(ai.router)

# Version prefix root.
@app.get("/v1/", tags=["meta"])
async def api_root():
    return {"version": "1.0.0", "status": "ok"}