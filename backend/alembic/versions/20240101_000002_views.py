"""Anonymized views for AI role access.

Creates two views that expose aggregate and anonymized data only — no raw PII
columns are included:

  v_constructora_stats     — aggregate stats per constructora (counts by status,
                             approval rate, last activity date)
  v_credit_answers_anon    — credit_answer rows with PII columns excluded; only
                             non-identifying fields are present

Grants SELECT on both views to the app_ai role only.

Revision ID: 0003
Revises: 0002
Create Date: 2024-01-01 00:00:02.000000 UTC

Requirements: 4.7, 6.7
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

# ---------------------------------------------------------------------------
# Revision identifiers
# ---------------------------------------------------------------------------
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    # ── v_constructora_stats ───────────────────────────────────────────────
    # Per-constructora aggregation with no PII from credit_answer.
    # Columns: constructora_id, name, rut, status (constructora),
    #          total_answers, approved, rejected, pending, conditional,
    #          approval_rate, last_activity_at.
    op.execute(
        """
        CREATE OR REPLACE VIEW v_constructora_stats AS
        SELECT
            c.id                                                    AS constructora_id,
            c.name,
            c.rut,
            c.status,
            COUNT(ca.id)                                            AS total_answers,
            COUNT(ca.id) FILTER (WHERE ca.status = 'approved')     AS approved,
            COUNT(ca.id) FILTER (WHERE ca.status = 'rejected')     AS rejected,
            COUNT(ca.id) FILTER (WHERE ca.status = 'pending')      AS pending,
            COUNT(ca.id) FILTER (WHERE ca.status = 'conditional')  AS conditional,
            CASE
                WHEN COUNT(ca.id) = 0 THEN 0.0
                ELSE ROUND(
                    COUNT(ca.id) FILTER (WHERE ca.status = 'approved')::numeric
                    / COUNT(ca.id)::numeric * 100,
                    2
                )
            END                                                     AS approval_rate,
            c.last_activity_at,
            c.created_at
        FROM constructora c
        LEFT JOIN credit_answer ca ON ca.constructora_id = c.id
        GROUP BY
            c.id, c.name, c.rut, c.status, c.last_activity_at, c.created_at
        """
    )

    # ── v_credit_answers_anon ──────────────────────────────────────────────
    # Credit answer rows with PII columns (applicant_name_enc,
    # applicant_rut_enc) excluded.  The AI agent can see aggregate amounts,
    # statuses, and constructora linkage without ever touching raw PII.
    op.execute(
        """
        CREATE OR REPLACE VIEW v_credit_answers_anon AS
        SELECT
            ca.id,
            ca.constructora_id,
            ca.application_id,
            ca.requested_amount,
            ca.status,
            ca.created_at,
            ca.updated_at,
            c.name  AS constructora_name,
            c.rut   AS constructora_rut
        FROM credit_answer ca
        JOIN constructora c ON c.id = ca.constructora_id
        """
    )

    # ── Grant SELECT to app_ai only ────────────────────────────────────────
    # app_ai must NOT have access to any base table (enforced by the absence
    # of grants in migration 0002).  It can only query these two views.
    op.execute("GRANT SELECT ON v_constructora_stats TO app_ai")
    op.execute("GRANT SELECT ON v_credit_answers_anon TO app_ai")


# ---------------------------------------------------------------------------
# downgrade
# ---------------------------------------------------------------------------

def downgrade() -> None:
    op.execute("REVOKE SELECT ON v_credit_answers_anon FROM app_ai")
    op.execute("REVOKE SELECT ON v_constructora_stats FROM app_ai")
    op.execute("DROP VIEW IF EXISTS v_credit_answers_anon")
    op.execute("DROP VIEW IF EXISTS v_constructora_stats")
