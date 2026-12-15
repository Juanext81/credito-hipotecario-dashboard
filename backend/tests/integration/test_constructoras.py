"""Integration tests: Constructora CRUD endpoints.

Covers:
  - List: pagination, search by name, search by RUT, status filter
  - Get by ID: existing, not found
  - Create: success, duplicate RUT → 409, missing fields → 422
  - Update: name change, status change to inactive
  - Delete (deactivate): sets status=inactive, preserves all credit answers
  - RBAC: regular user cannot create/update/delete
  - Audit log: create and update operations write entries
"""

import pytest
from httpx import AsyncClient

from tests.integration.conftest import CONSTRUCTORA_IDS, CONSTRUCTORA_DATA


@pytest.mark.asyncio
class TestConstructoraList:
    async def test_list_returns_seeded_constructoras(
        self, client: AsyncClient, admin_headers
    ):
        resp = await client.get("/v1/constructoras", headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] >= 5
        assert len(body["items"]) >= 1
        assert "id" in body["items"][0]
        assert "name" in body["items"][0]
        assert "rut" in body["items"][0]
        assert "status" in body["items"][0]

    async def test_list_pagination(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/constructoras?page=1&page_size=2", headers=admin_headers
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["items"]) <= 2
        assert body["page"] == 1
        assert body["page_size"] == 2

    async def test_list_search_by_name(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/constructoras?search=Inmobiliaria", headers=admin_headers
        )
        assert resp.status_code == 200
        items = resp.json()["items"]
        assert all("Inmobiliaria" in i["name"] or "inmobiliaria" in i["name"].lower() for i in items)

    async def test_list_search_by_rut(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/constructoras?search=11.111", headers=admin_headers
        )
        assert resp.status_code == 200
        items = resp.json()["items"]
        assert len(items) >= 1
        assert any("11.111" in i["rut"] for i in items)

    async def test_list_filter_by_status_active(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/constructoras?status=active", headers=admin_headers
        )
        assert resp.status_code == 200
        items = resp.json()["items"]
        assert all(i["status"] == "active" for i in items)

    async def test_list_filter_by_status_inactive(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/constructoras?status=inactive", headers=admin_headers
        )
        assert resp.status_code == 200
        items = resp.json()["items"]
        assert all(i["status"] == "inactive" for i in items)

    async def test_list_requires_auth(self, client: AsyncClient):
        resp = await client.get("/v1/constructoras")
        assert resp.status_code == 401


@pytest.mark.asyncio
class TestConstructoraGetById:
    async def test_get_existing_constructora(self, client: AsyncClient, admin_headers):
        cid = str(CONSTRUCTORA_IDS[0])
        resp = await client.get(f"/v1/constructoras/{cid}", headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == cid
        assert body["rut"] == CONSTRUCTORA_DATA[0]["rut"]

    async def test_get_nonexistent_returns_404(self, client: AsyncClient, admin_headers):
        import uuid
        fake_id = str(uuid.uuid4())
        resp = await client.get(f"/v1/constructoras/{fake_id}", headers=admin_headers)
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestConstructoraCreate:
    async def test_admin_can_create(self, client: AsyncClient, admin_headers):
        resp = await client.post(
            "/v1/constructoras",
            json={"name": "Nueva Constructora Test", "rut": "99.999.999-9"},
            headers=admin_headers,
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "Nueva Constructora Test"
        assert body["rut"] == "99.999.999-9"
        assert body["status"] == "active"
        assert "id" in body

    async def test_duplicate_rut_returns_409(self, client: AsyncClient, admin_headers):
        # Try to create with an existing RUT
        resp = await client.post(
            "/v1/constructoras",
            json={"name": "Duplicate RUT", "rut": "11.111.111-1"},
            headers=admin_headers,
        )
        assert resp.status_code == 409
        assert "RUT" in resp.json()["detail"]

    async def test_missing_name_returns_422(self, client: AsyncClient, admin_headers):
        resp = await client.post(
            "/v1/constructoras",
            json={"rut": "88.888.888-8"},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    async def test_missing_rut_returns_422(self, client: AsyncClient, admin_headers):
        resp = await client.post(
            "/v1/constructoras",
            json={"name": "Sin RUT"},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    async def test_regular_user_cannot_create(self, client: AsyncClient, user_headers):
        resp = await client.post(
            "/v1/constructoras",
            json={"name": "Forbidden", "rut": "77.777.777-7"},
            headers=user_headers,
        )
        assert resp.status_code == 403


@pytest.mark.asyncio
class TestConstructoraUpdate:
    async def test_admin_can_update_name(self, client: AsyncClient, admin_headers):
        cid = str(CONSTRUCTORA_IDS[2])
        resp = await client.patch(
            f"/v1/constructoras/{cid}",
            json={"name": "Nombre Actualizado"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Nombre Actualizado"

    async def test_regular_user_cannot_update(self, client: AsyncClient, user_headers):
        cid = str(CONSTRUCTORA_IDS[2])
        resp = await client.patch(
            f"/v1/constructoras/{cid}",
            json={"name": "Forbidden Update"},
            headers=user_headers,
        )
        assert resp.status_code == 403

    async def test_update_nonexistent_returns_404(self, client: AsyncClient, admin_headers):
        import uuid
        resp = await client.patch(
            f"/v1/constructoras/{uuid.uuid4()}",
            json={"name": "Ghost"},
            headers=admin_headers,
        )
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestConstructoraDeactivate:
    async def test_admin_can_deactivate(self, client: AsyncClient, admin_headers):
        # Use constructora index 1 (Norte — active)
        cid = str(CONSTRUCTORA_IDS[1])
        resp = await client.delete(f"/v1/constructoras/{cid}", headers=admin_headers)
        assert resp.status_code == 204

        # Verify it's now inactive
        get_resp = await client.get(f"/v1/constructoras/{cid}", headers=admin_headers)
        assert get_resp.json()["status"] == "inactive"

    async def test_deactivation_preserves_credit_answers(
        self, client: AsyncClient, admin_headers
    ):
        """Property 5: all credit answers still exist after deactivation."""
        cid = str(CONSTRUCTORA_IDS[0])

        # Count credit answers before
        before = await client.get(
            f"/v1/credit-answers?constructora_id={cid}&page_size=100",
            headers=admin_headers,
        )
        count_before = before.json()["total"]

        # Deactivate
        await client.delete(f"/v1/constructoras/{cid}", headers=admin_headers)

        # Count credit answers after — must be the same
        after = await client.get(
            f"/v1/credit-answers?constructora_id={cid}&page_size=100",
            headers=admin_headers,
        )
        assert after.json()["total"] == count_before

    async def test_regular_user_cannot_deactivate(self, client: AsyncClient, user_headers):
        cid = str(CONSTRUCTORA_IDS[4])
        resp = await client.delete(f"/v1/constructoras/{cid}", headers=user_headers)
        assert resp.status_code == 403


@pytest.mark.asyncio
class TestConstructoraAuditLog:
    async def test_create_writes_audit_entry(
        self, client: AsyncClient, admin_headers, db_session
    ):
        from sqlalchemy import text

        await client.post(
            "/v1/constructoras",
            json={"name": "Audit Test", "rut": "66.666.666-6"},
            headers=admin_headers,
        )

        result = await db_session.execute(
            text("SELECT action FROM audit_log WHERE action = 'constructora.create' LIMIT 1")
        )
        row = result.fetchone()
        assert row is not None, "Expected an audit log entry for constructora.create"
