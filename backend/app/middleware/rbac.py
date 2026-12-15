"""Role-Based Access Control middleware.

Enforces a permission map of (path_prefix, HTTP method) → required_role.
Any route not covered by the map defaults to requiring at minimum the "user"
role (i.e. any authenticated user).

Requirements: 1.4
Property 3: RBAC Authorization Consistency
"""

from __future__ import annotations

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# ---------------------------------------------------------------------------
# Permission map
# (path_prefix, method) → minimum required role
# "user" means any authenticated user; "admin" means admin-only.
# ---------------------------------------------------------------------------
_PERMISSION_MAP: list[tuple[str, str, str]] = [
    # Admin-only write operations on constructoras.
    ("/v1/constructoras", "POST", "admin"),
    ("/v1/constructoras/", "PATCH", "admin"),
    ("/v1/constructoras/", "DELETE", "admin"),
    # Admin-only batch import.
    ("/v1/import/", "POST", "admin"),
    # Audit log export — admin only.
    ("/v1/audit", "GET", "admin"),
    # Revoke tokens — authenticated user (their own tokens).
    ("/v1/auth/revoke", "POST", "user"),
]

_PUBLIC_PATHS: frozenset[str] = frozenset(
    {"/v1/auth/login", "/v1/auth/refresh", "/health"}
)


def _required_role(path: str, method: str) -> str:
    for prefix, m, role in _PERMISSION_MAP:
        if path.startswith(prefix) and (m == "*" or m == method.upper()):
            return role
    return "user"  # default: any authenticated user


_ROLE_ORDER = {"user": 0, "admin": 1}


class RBACMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in _PUBLIC_PATHS:
            return await call_next(request)

        user = getattr(request.state, "user", None)
        if user is None:
            # JWTAuthMiddleware should have handled this first; fail safe.
            return JSONResponse(
                status_code=401,
                content={"error": "AUTH_TOKEN_MISSING", "detail": "Not authenticated"},
            )

        required = _required_role(request.url.path, request.method)
        user_level = _ROLE_ORDER.get(user.role, 0)
        required_level = _ROLE_ORDER.get(required, 0)

        if user_level < required_level:
            return JSONResponse(
                status_code=403,
                content={
                    "error": "RBAC_FORBIDDEN",
                    "detail": f"Role '{user.role}' is not permitted to perform this action",
                },
            )

        return await call_next(request)
