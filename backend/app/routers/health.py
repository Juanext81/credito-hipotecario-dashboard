"""Health check endpoint.

GET /health

Probes PostgreSQL, Redis, and Celery; returns:
  HTTP 200 {"status": "ok", "dependencies": {...}}   — all reachable
  HTTP 503 {"status": "degraded", "dependencies": {...}}  — any critical dep unavailable

Requirements: 5.4, 7.4
"""

from __future__ import annotations

import os

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

router = APIRouter(tags=["health"])


async def _check_postgres() -> bool:
    try:
        from sqlalchemy.ext.asyncio import create_async_engine
        url = os.environ.get("DATABASE_URL", "postgresql+psycopg://localhost/credito")
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg://", 1)
        elif url.startswith("postgresql://") and "+psycopg" not in url:
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        engine = create_async_engine(url, pool_size=1, max_overflow=0)
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        await engine.dispose()
        return True
    except Exception:
        return False


async def _check_redis() -> bool:
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379"))
        await r.ping()
        await r.aclose()
        return True
    except Exception:
        return False


async def _check_celery() -> bool:
    try:
        from app.worker.celery_app import celery_app
        inspect = celery_app.control.inspect(timeout=2.0)
        # ping() returns dict of worker responses; empty means no workers up.
        result = inspect.ping()
        return bool(result)
    except Exception:
        return False


@router.get("/health")
async def health_check():
    deps = {
        "postgres": await _check_postgres(),
        "redis": await _check_redis(),
        "celery": await _check_celery(),
    }
    all_ok = all(deps.values())
    payload = {"status": "ok" if all_ok else "degraded", "dependencies": deps}
    return JSONResponse(content=payload, status_code=200 if all_ok else 503)
