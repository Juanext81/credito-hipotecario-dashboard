"""Integration test: deprecated version endpoint returns Deprecation header.

Requirements: 5.4
"""

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_v0_route_has_deprecation_header():
    """Requests to /v0/* should include a Deprecation response header."""
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/v0/anything")

    # Route may 404, but the deprecation middleware should still fire.
    assert "deprecation" in {h.lower() for h in response.headers}
    assert response.headers.get("deprecation", "").lower() == "true"
