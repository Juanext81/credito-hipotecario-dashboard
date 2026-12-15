"""Integration tests: Audit Log immutability and completeness.

Covers:
  - Every constructora mutation writes an audit entry (Property 8)
  - Every credit answer status change writes an audit entry (Property 10)
  - Audit log entries cannot be deleted via any application endpoint
  - Audit log entries contain before/after state snapshots
  - actor_id and actor_role are recorded correctly
"""

import pytest
from sqlalchemy import text
from httpx import AsyncClient

from tests.integration.conftest import CONSTRUCTORA_IDS, ADMIN_ID


@pytest.mark.asyncio
class TestAuditLogCompleteness:
    async def test_constructora_create_writes_audit_entry(
        self, client: AsyncClient, admin_headers, db_session
    ):
        await client.post(
            "/v1/constructoras",
            json={"name": "Audit Create Test", "rut": "10.101.010-1"},
            headers=admin_headers,
        )
        result = await db_session.execute(
            text("""
                SELECT actor_id, actor_role, action, after_state
                FROM audit_log
                WHERE action = 'constructora.create'
                ORDER BY created_at DESC LIMIT 1
            """)
        )
        row = result.fetchone()
        assert row is not None
        assert row.action == "constructora.create"
        assert row.actor_role == "admin"
        assert row.after_state is not None
        assert "name" in row.after_state

    async def test_constructora_update_writes_before_and_after(
        self, client: AsyncClient, admin_headers, db_session
    ):
        cid = str(CONSTRUCTORA_IDS[2])
        await client.patch(
            f"/v1/constructoras/{cid}",
            json={"name": "Updated For Audit"},
            headers=admin_headers,
        )
        from sqlalchemy import UUID as SAUUID
        from sqlalchemy import cast, String
        result = await db_session.execute(
            text("""
                SELECT before_state, after_state
                FROM audit_log
                WHERE action = 'constructora.update'
                  AND resource_id = CAST(:rid AS uuid)
                ORDER BY created_at DESC LIMIT 1
            """),
            {"rid": cid},
        )
        row = result.fetchone()
        assert row is not None
        assert row.before_state is not None
        assert row.after_state is not None
        assert "name" in row.before_state
        assert row.after_state["name"] == "Updated For Audit"

    async def test_credit_answer_status_change_writes_audit(
        self, client: AsyncClient, admin_headers, db_session
    ):
        list_resp = await client.get(
            "/v1/credit-answers?status=conditional&page_size=1",
            headers=admin_headers,
        )
        items = list_resp.json()["items"]
        if not items:
            pytest.skip("No conditional credit answers available")

        item_id = items[0]["id"]
        await client.patch(
            f"/v1/credit-answers/{item_id}/status",
            json={"status": "approved"},
            headers=admin_headers,
        )

        result = await db_session.execute(
            text("""
                SELECT before_state, after_state, actor_role
                FROM audit_log
                WHERE action = 'credit_answer.status_update'
                  AND resource_id = CAST(:rid AS uuid)
                ORDER BY created_at DESC LIMIT 1
            """),
            {"rid": item_id},
        )
        row = result.fetchone()
        assert row is not None
        assert row.before_state["status"] == "conditional"
        assert row.after_state["status"] == "approved"


@pytest.mark.asyncio
class TestAuditLogImmutability:
    async def test_no_delete_endpoint_for_audit_log(self, client: AsyncClient, admin_headers):
        """The API must not expose any delete endpoint for audit_log."""
        resp = await client.delete("/v1/audit-log", headers=admin_headers)
        # Should be 404 (no such route) or 405 (method not allowed), never 2xx
        assert resp.status_code in (404, 405, 401, 403)

    async def test_no_update_endpoint_for_audit_log(self, client: AsyncClient, admin_headers):
        resp = await client.patch("/v1/audit-log/some-id", headers=admin_headers)
        assert resp.status_code in (404, 405, 401, 403)

    async def test_audit_log_rows_are_never_deleted_during_constructora_delete(
        self, client: AsyncClient, admin_headers, db_session
    ):
        """Deactivating a constructora must not delete its audit entries."""
        # Create then immediately deactivate
        create_resp = await client.post(
            "/v1/constructoras",
            json={"name": "To Deactivate", "rut": "12.121.212-1"},
            headers=admin_headers,
        )
        new_id = create_resp.json()["id"]

        # Count audit entries for this resource
        result = await db_session.execute(
            text("SELECT count(*) FROM audit_log WHERE resource_id = CAST(:rid AS uuid)"),
            {"rid": new_id},
        )
        count_before = result.scalar_one()

        # Deactivate
        await client.delete(f"/v1/constructoras/{new_id}", headers=admin_headers)

        # Audit entry count must have grown (deactivation = update), never shrunk
        result2 = await db_session.execute(
            text("SELECT count(*) FROM audit_log WHERE resource_id = CAST(:rid AS uuid)"),
            {"rid": new_id},
        )
        count_after = result2.scalar_one()
        assert count_after >= count_before
