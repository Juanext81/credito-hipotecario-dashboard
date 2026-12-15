"""Integration tests: Credit Answer endpoints.

Covers:
  - List: pagination, filter by status, filter by constructora, date range
  - Pagination completeness: all 30 seeded records found across pages
  - PII masking: raw name/RUT never appear in response
  - Get by ID: existing, not found
  - Status update: success, audit log written, invalid status → 422
  - CSV export: returns CSV, correct columns, respects filters
  - Batch import: mixed valid/invalid records, correct accepted/rejected split
"""

import csv
import io
import uuid

import pytest
from httpx import AsyncClient

from tests.integration.conftest import CONSTRUCTORA_IDS


@pytest.mark.asyncio
class TestCreditAnswerList:
    async def test_list_returns_seeded_data(self, client: AsyncClient, admin_headers):
        resp = await client.get("/v1/credit-answers", headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] >= 30
        assert "items" in body

    async def test_pii_fields_are_masked(self, client: AsyncClient, admin_headers):
        """Raw applicant name and RUT must never appear in list response."""
        resp = await client.get("/v1/credit-answers?page_size=30", headers=admin_headers)
        assert resp.status_code == 200
        for item in resp.json()["items"]:
            # Masked name ends with a capital letter + dot
            assert item["applicant_name_masked"].endswith(".")
            # Masked RUT starts with ****
            assert item["applicant_rut_masked"].startswith("****")
            # Raw PII keys must not exist
            assert "applicant_name" not in item
            assert "applicant_rut" not in item

    async def test_filter_by_status_approved(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/credit-answers?status=approved&page_size=50", headers=admin_headers
        )
        assert resp.status_code == 200
        for item in resp.json()["items"]:
            assert item["status"] == "approved"

    async def test_filter_by_status_rejected(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/credit-answers?status=rejected&page_size=50", headers=admin_headers
        )
        assert resp.status_code == 200
        for item in resp.json()["items"]:
            assert item["status"] == "rejected"

    async def test_filter_by_constructora(self, client: AsyncClient, admin_headers):
        cid = str(CONSTRUCTORA_IDS[0])
        resp = await client.get(
            f"/v1/credit-answers?constructora_id={cid}&page_size=50",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        for item in resp.json()["items"]:
            assert item["constructora_id"] == cid

    async def test_pagination_covers_all_records(self, client: AsyncClient, admin_headers):
        """Property 13: paginating through all records yields exactly the total count."""
        all_ids: set[str] = set()
        page = 1
        page_size = 10
        total = None

        while True:
            resp = await client.get(
                f"/v1/credit-answers?page={page}&page_size={page_size}",
                headers=admin_headers,
            )
            assert resp.status_code == 200
            body = resp.json()
            if total is None:
                total = body["total"]
            for item in body["items"]:
                all_ids.add(item["id"])
            if page >= body["pages"]:
                break
            page += 1

        assert len(all_ids) == total, (
            f"Pagination returned {len(all_ids)} unique records but total is {total}"
        )

    async def test_invalid_status_filter_returns_422(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/credit-answers?status=invalid", headers=admin_headers
        )
        assert resp.status_code == 422


@pytest.mark.asyncio
class TestCreditAnswerGetById:
    async def test_get_existing_credit_answer(self, client: AsyncClient, admin_headers):
        # First grab an ID from list
        list_resp = await client.get(
            "/v1/credit-answers?page_size=1", headers=admin_headers
        )
        item_id = list_resp.json()["items"][0]["id"]

        resp = await client.get(f"/v1/credit-answers/{item_id}", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == item_id

    async def test_get_nonexistent_returns_404(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            f"/v1/credit-answers/{uuid.uuid4()}", headers=admin_headers
        )
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestCreditAnswerStatusUpdate:
    async def test_update_status_to_approved(self, client: AsyncClient, admin_headers):
        # Get a pending record
        list_resp = await client.get(
            "/v1/credit-answers?status=pending&page_size=1", headers=admin_headers
        )
        items = list_resp.json()["items"]
        if not items:
            pytest.skip("No pending credit answers in test data")

        item_id = items[0]["id"]
        resp = await client.patch(
            f"/v1/credit-answers/{item_id}/status",
            json={"status": "approved"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "approved"

    async def test_status_change_writes_audit_log(
        self, client: AsyncClient, admin_headers, db_session
    ):
        from sqlalchemy import text

        list_resp = await client.get(
            "/v1/credit-answers?status=pending&page_size=1", headers=admin_headers
        )
        items = list_resp.json()["items"]
        if not items:
            pytest.skip("No pending credit answers in test data")

        item_id = items[0]["id"]
        await client.patch(
            f"/v1/credit-answers/{item_id}/status",
            json={"status": "rejected"},
            headers=admin_headers,
        )

        result = await db_session.execute(
            text("""
                SELECT action, before_state, after_state
                FROM audit_log
                WHERE action = 'credit_answer.status_update'
                  AND resource_id = CAST(:rid AS uuid)
                LIMIT 1
            """),
            {"rid": item_id},
        )
        row = result.fetchone()
        assert row is not None, "Expected audit log entry for status update"
        assert row.after_state["status"] == "rejected"
        assert row.before_state["status"] == "pending"

    async def test_invalid_status_returns_422(self, client: AsyncClient, admin_headers):
        list_resp = await client.get(
            "/v1/credit-answers?page_size=1", headers=admin_headers
        )
        item_id = list_resp.json()["items"][0]["id"]
        resp = await client.patch(
            f"/v1/credit-answers/{item_id}/status",
            json={"status": "banana"},
            headers=admin_headers,
        )
        assert resp.status_code == 422

    async def test_update_nonexistent_returns_404(self, client: AsyncClient, admin_headers):
        resp = await client.patch(
            f"/v1/credit-answers/{uuid.uuid4()}/status",
            json={"status": "approved"},
            headers=admin_headers,
        )
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestCreditAnswerExport:
    async def test_export_returns_csv(self, client: AsyncClient, admin_headers):
        resp = await client.get("/v1/credit-answers/export", headers=admin_headers)
        assert resp.status_code == 200
        assert "text/csv" in resp.headers["content-type"]
        assert "credit_answers" in resp.headers.get("content-disposition", "")

    async def test_export_csv_has_correct_columns(self, client: AsyncClient, admin_headers):
        resp = await client.get("/v1/credit-answers/export", headers=admin_headers)
        reader = csv.DictReader(io.StringIO(resp.text))
        expected_columns = {
            "id", "constructora_id", "application_id",
            "applicant_name_masked", "applicant_rut_masked",
            "requested_amount", "status", "created_at", "updated_at",
        }
        assert set(reader.fieldnames or []) == expected_columns

    async def test_export_no_raw_pii_in_csv(self, client: AsyncClient, admin_headers):
        """CSV must never contain raw applicant names or RUTs."""
        resp = await client.get("/v1/credit-answers/export", headers=admin_headers)
        reader = csv.DictReader(io.StringIO(resp.text))
        for row in reader:
            # Masked name: should end with "."
            assert row["applicant_name_masked"].endswith("."), (
                f"Name not masked: {row['applicant_name_masked']}"
            )
            # Masked RUT: should start with "****"
            assert row["applicant_rut_masked"].startswith("****"), (
                f"RUT not masked: {row['applicant_rut_masked']}"
            )

    async def test_export_respects_status_filter(self, client: AsyncClient, admin_headers):
        resp = await client.get(
            "/v1/credit-answers/export?status=approved", headers=admin_headers
        )
        reader = csv.DictReader(io.StringIO(resp.text))
        rows = list(reader)
        assert len(rows) > 0
        assert all(r["status"] == "approved" for r in rows)

    async def test_export_respects_constructora_filter(
        self, client: AsyncClient, admin_headers
    ):
        cid = str(CONSTRUCTORA_IDS[2])
        resp = await client.get(
            f"/v1/credit-answers/export?constructora_id={cid}", headers=admin_headers
        )
        reader = csv.DictReader(io.StringIO(resp.text))
        rows = list(reader)
        assert all(r["constructora_id"] == cid for r in rows)


@pytest.mark.asyncio
class TestBatchImport:
    async def test_all_valid_records_accepted(self, client: AsyncClient, admin_headers):
        cid = str(CONSTRUCTORA_IDS[4])
        records = [
            {
                "constructora_id": cid,
                "application_id": f"BATCH-{i:04d}",
                "applicant_name": f"Importado Apellido {i}",
                "applicant_rut": f"2{i:07d}-{i%10}",
                "requested_amount": "80000000.00",
                "status": "pending",
            }
            for i in range(5)
        ]
        resp = await client.post(
            "/v1/import/credit-answers",
            json=records,
            headers=admin_headers,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["accepted"]) == 5
        assert len(body["rejected"]) == 0

    async def test_invalid_records_go_to_rejected(self, client: AsyncClient, admin_headers):
        cid = str(CONSTRUCTORA_IDS[4])
        records = [
            # Valid
            {
                "constructora_id": cid,
                "application_id": "VALID-001",
                "applicant_name": "Valido Nombre",
                "applicant_rut": "30000001-1",
                "requested_amount": "60000000.00",
                "status": "pending",
            },
            # Invalid: missing applicant_name
            {
                "constructora_id": cid,
                "application_id": "BAD-001",
                "applicant_rut": "30000002-2",
                "requested_amount": "60000000.00",
            },
            # Invalid: negative amount
            {
                "constructora_id": cid,
                "application_id": "BAD-002",
                "applicant_name": "Otro Nombre",
                "applicant_rut": "30000003-3",
                "requested_amount": "-1.00",
                "status": "pending",
            },
        ]
        resp = await client.post(
            "/v1/import/credit-answers",
            json=records,
            headers=admin_headers,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["accepted"]) == 1
        assert len(body["rejected"]) == 2

    async def test_empty_batch_returns_empty_accepted(
        self, client: AsyncClient, admin_headers
    ):
        resp = await client.post(
            "/v1/import/credit-answers", json=[], headers=admin_headers
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["accepted"] == []
        assert body["rejected"] == []

    async def test_regular_user_cannot_import(self, client: AsyncClient, user_headers):
        resp = await client.post(
            "/v1/import/credit-answers", json=[], headers=user_headers
        )
        assert resp.status_code == 403
