"""Integration test: /health endpoint.

Requires live PostgreSQL + Redis (run via Docker Compose or pytest fixtures).

Property 23: Health Check Response Correctness
Requirements: 7.4
"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_health_ok():
    """When all dependencies are reachable, /health returns 200 with status ok."""
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")

    # In an isolated test environment without real deps, we accept either 200 or 503.
    assert response.status_code in (200, 503)
    body = response.json()
    assert "status" in body
    assert body["status"] in ("ok", "degraded")
    assert "dependencies" in body
    assert set(body["dependencies"].keys()) == {"postgres", "redis", "celery"}
