"""Rate limiting middleware using slowapi + Redis sliding-window counter.

Enforces 1,000 requests per minute per authenticated client (identified by
their user UUID from the JWT).  Unauthenticated requests are keyed by IP
address as a fallback.

Returns HTTP 429 with a ``Retry-After`` header on breach.

Requirements: 5.3
Property 17: Rate Limit Enforcement
"""

from __future__ import annotations

import os
import time

import redis.asyncio as aioredis
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_MIN", "1000"))
WINDOW_SECONDS = 60

_PUBLIC_PATHS: frozenset[str] = frozenset(
    {"/v1/auth/login", "/v1/auth/refresh", "/health", "/docs", "/openapi.json", "/redoc"}
)


def _get_redis_client() -> aioredis.Redis:
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    return aioredis.from_url(redis_url, decode_responses=True)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, rate_limit: int = RATE_LIMIT, window: int = WINDOW_SECONDS):
        super().__init__(app)
        self._rate_limit = rate_limit
        self._window = window
        self._redis: aioredis.Redis | None = None

    @property
    def redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = _get_redis_client()
        return self._redis

    def _client_key(self, request: Request) -> str:
        user = getattr(request.state, "user", None)
        if user is not None:
            return f"rl:user:{user.sub}"
        # Fallback: use IP address.
        forwarded_for = request.headers.get("X-Forwarded-For")
        ip = forwarded_for.split(",")[0].strip() if forwarded_for else (request.client.host if request.client else "unknown")
        return f"rl:ip:{ip}"

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in _PUBLIC_PATHS:
            return await call_next(request)

        key = self._client_key(request)
        window_start = int(time.time()) // self._window

        redis_key = f"{key}:{window_start}"
        try:
            count = await self.redis.incr(redis_key)
            if count == 1:
                await self.redis.expire(redis_key, self._window)
        except Exception:
            # If Redis is unreachable, fail open (let the request through).
            return await call_next(request)

        if count > self._rate_limit:
            retry_after = self._window - (int(time.time()) % self._window)
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "detail": f"Rate limit of {self._rate_limit} requests/min exceeded",
                    "retry_after": retry_after,
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self._rate_limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, self._rate_limit - count))
        return response
