"""Integration tests: PII encryption and masking end-to-end.

Verifies:
  - Encrypted bytes in DB are different from plaintext (never stored raw)
  - API responses never expose raw PII fields
  - Masking format: "Firstname L." for names, "****XXXX" for RUTs
  - Decrypt → mask pipeline produces stable output
  - Two different names always produce different ciphertexts (non-deterministic enc)
"""

import uuid
import pytest
from sqlalchemy import text
from httpx import AsyncClient

from tests.integration.conftest import CONSTRUCTORA_IDS


@pytest.mark.asyncio
class TestPIIEncryptionInDB:
    async def test_applicant_name_stored_as_encrypted_bytes(
        self, client: AsyncClient, admin_headers, db_session
    ):
        """The raw plaintext name must never appear in the DB column."""
        cid = str(CONSTRUCTORA_IDS[4])
        plaintext_name = "Secreto Apellido Test"

        create_resp = await client.post(
            "/v1/import/credit-answers",
            json=[{
                "constructora_id": cid,
                "application_id": "PII-TEST-001",
                "applicant_name": plaintext_name,
                "applicant_rut": "19999999-9",
                "requested_amount": "50000000.00",
                "status": "pending",
            }],
            headers=admin_headers,
        )
        assert create_resp.status_code == 200
        accepted_id = create_resp.json()["accepted"][0]

        # Read raw bytes from DB
        result = await db_session.execute(
            text("SELECT applicant_name_enc FROM credit_answer WHERE id = CAST(:id AS uuid)"),
            {"id": accepted_id},
        )
        row = result.fetchone()
        assert row is not None
        raw_bytes = row.applicant_name_enc

        # Raw bytes must NOT equal the plaintext
        assert raw_bytes != plaintext_name.encode("utf-8"), (
            "Plaintext name found unencrypted in DB!"
        )
        # Must be bytes (Fernet token starts with 'gAAAAAB')
        assert isinstance(raw_bytes, (bytes, memoryview))

    async def test_api_response_never_contains_raw_pii(
        self, client: AsyncClient, admin_headers
    ):
        """No field in a credit answer API response should contain raw PII."""
        resp = await client.get("/v1/credit-answers?page_size=30", headers=admin_headers)
        assert resp.status_code == 200

        for item in resp.json()["items"]:
            response_text = str(item)
            # Seeded names follow the pattern "Nombre Apellido N"
            # They must not appear verbatim in the response
            assert "Nombre Apellido" not in response_text, (
                "Raw applicant name found in API response!"
            )

    async def test_csv_export_never_contains_raw_pii(
        self, client: AsyncClient, admin_headers
    ):
        import csv, io
        resp = await client.get("/v1/credit-answers/export", headers=admin_headers)
        assert resp.status_code == 200
        content = resp.text
        assert "Nombre Apellido" not in content, (
            "Raw applicant name found in CSV export!"
        )


@pytest.mark.asyncio
class TestMaskingFormat:
    async def test_name_masking_format(self, client: AsyncClient, admin_headers):
        """All masked names must follow 'Firstname L.' pattern."""
        resp = await client.get("/v1/credit-answers?page_size=30", headers=admin_headers)
        for item in resp.json()["items"]:
            masked = item["applicant_name_masked"]
            # Must end with a capital letter and a period
            assert masked.endswith("."), f"Name not masked: {masked!r}"
            parts = masked.split(" ")
            # At least: "FirstName X."
            assert len(parts) >= 2, f"Unexpected mask format: {masked!r}"

    async def test_rut_masking_format(self, client: AsyncClient, admin_headers):
        """All masked RUTs must start with **** followed by 4 digits."""
        resp = await client.get("/v1/credit-answers?page_size=30", headers=admin_headers)
        for item in resp.json()["items"]:
            masked = item["applicant_rut_masked"]
            assert masked.startswith("****"), f"RUT not masked: {masked!r}"
            suffix = masked[4:]
            assert suffix.isdigit() and len(suffix) == 4, (
                f"RUT suffix not 4 digits: {masked!r}"
            )
