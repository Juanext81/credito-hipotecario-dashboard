"""Integration test: OpenAPI spec endpoint access control.

Property: /docs requires authentication (HTTP 401 for unauthenticated).
Requirements: 5.5
"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_openapi_unauthenticated_returns_401():
    """Unauthenticated requests to /docs should return 401."""
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/docs")

    # JWTAuthMiddleware intercepts /docs for unauthenticated users.
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_openapi_json_unauthenticated_returns_401():
    """Unauthenticated requests to /openapi.json should return 401."""
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/openapi.json")

    assert response.status_code == 401
