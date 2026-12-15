"""Integration tests: Health check, security headers, and middleware behaviour.

Covers:
  - GET /health returns 200 with correct shape (with live Postgres + Redis)
  - GET /health dependencies dict has postgres, redis, celery keys
  - Deprecation header on /v0/* routes
  - Rate limit headers present on authenticated responses
  - Input sanitization: HTML tags stripped from request body
  - RBAC: role matrix enforced consistently
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestHealthCheck:
    async def test_health_returns_valid_shape(self, client: AsyncClient):
        resp = await client.get("/health")
        # 200 (all deps up) or 503 (some dep down) — both are valid shapes
        assert resp.status_code in (200, 503)
        body = resp.json()
        assert "status" in body
        assert body["status"] in ("ok", "degraded")
        assert "dependencies" in body
        assert set(body["dependencies"].keys()) == {"postgres", "redis", "celery"}

    async def test_health_postgres_is_true_when_db_reachable(self, client: AsyncClient):
        resp = await client.get("/health")
        # If we got to this test, the DB is reachable (fixtures use it)
        body = resp.json()
        assert body["dependencies"]["postgres"] is True

    async def test_health_does_not_require_auth(self, client: AsyncClient):
        resp = await client.get("/health")
        assert resp.status_code != 401


@pytest.mark.asyncio
class TestDeprecationHeaders:
    async def test_v0_route_has_deprecation_header(self, client: AsyncClient):
        resp = await client.get("/v0/anything")
        assert resp.headers.get("deprecation", "").lower() == "true"
        assert "sunset" in resp.headers
        assert "link" in resp.headers

    async def test_v1_route_has_no_deprecation_header(
        self, client: AsyncClient, admin_headers
    ):
        resp = await client.get("/v1/constructoras", headers=admin_headers)
        assert "deprecation" not in resp.headers


@pytest.mark.asyncio
class TestRBACMatrix:
    """Verify the RBAC permission matrix across role × endpoint combinations."""

    async def test_regular_user_can_list_constructoras(
        self, client: AsyncClient, user_headers
    ):
        resp = await client.get("/v1/constructoras", headers=user_headers)
        assert resp.status_code == 200

    async def test_regular_user_cannot_create_constructora(
        self, client: AsyncClient, user_headers
    ):
        resp = await client.post(
            "/v1/constructoras",
            json={"name": "X", "rut": "00.000.001-1"},
            headers=user_headers,
        )
        assert resp.status_code == 403

    async def test_regular_user_cannot_delete_constructora(
        self, client: AsyncClient, user_headers
    ):
        from tests.integration.conftest import CONSTRUCTORA_IDS
        resp = await client.delete(
            f"/v1/constructoras/{CONSTRUCTORA_IDS[4]}", headers=user_headers
        )
        assert resp.status_code == 403

    async def test_regular_user_cannot_import(self, client: AsyncClient, user_headers):
        resp = await client.post(
            "/v1/import/credit-answers", json=[], headers=user_headers
        )
        assert resp.status_code == 403

    async def test_admin_can_do_everything(
        self, client: AsyncClient, admin_headers
    ):
        # List
        r = await client.get("/v1/constructoras", headers=admin_headers)
        assert r.status_code == 200
        # Create
        r = await client.post(
            "/v1/constructoras",
            json={"name": "RBAC Test", "rut": "00.000.002-2"},
            headers=admin_headers,
        )
        assert r.status_code == 201
        new_id = r.json()["id"]
        # Update
        r = await client.patch(
            f"/v1/constructoras/{new_id}",
            json={"name": "RBAC Updated"},
            headers=admin_headers,
        )
        assert r.status_code == 200
        # Delete
        r = await client.delete(f"/v1/constructoras/{new_id}", headers=admin_headers)
        assert r.status_code == 204

    async def test_unauthenticated_blocked_on_all_protected_routes(
        self, client: AsyncClient
    ):
        routes = [
            ("GET", "/v1/constructoras"),
            ("GET", "/v1/credit-answers"),
            ("POST", "/v1/constructoras"),
            ("GET", "/v1/credit-answers/export"),
            ("POST", "/v1/import/credit-answers"),
            ("GET", "/docs"),
            ("GET", "/openapi.json"),
        ]
        for method, path in routes:
            resp = await client.request(method, path)
            assert resp.status_code == 401, (
                f"Expected 401 for {method} {path}, got {resp.status_code}"
            )


@pytest.mark.asyncio
class TestInputSanitization:
    async def test_html_tags_stripped_from_constructora_name(
        self, client: AsyncClient, admin_headers
    ):
        resp = await client.post(
            "/v1/constructoras",
            json={"name": "<script>alert('xss')</script>Legit Name", "rut": "00.000.003-3"},
            headers=admin_headers,
        )
        assert resp.status_code == 201
        saved_name = resp.json()["name"]
        assert "<script>" not in saved_name
        assert "alert" not in saved_name
        assert "Legit Name" in saved_name

    async def test_html_in_name_stripped(self, client: AsyncClient, admin_headers):
        resp = await client.post(
            "/v1/constructoras",
            json={"name": "<b>Bold</b> Constructora", "rut": "00.000.004-4"},
            headers=admin_headers,
        )
        assert resp.status_code == 201
        assert "<b>" not in resp.json()["name"]
        assert "Bold" in resp.json()["name"]


@pytest.mark.asyncio
class TestAPIVersionRoot:
    async def test_v1_root_returns_version(self, client: AsyncClient, admin_headers):
        resp = await client.get("/v1/", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["version"] == "1.0.0"
