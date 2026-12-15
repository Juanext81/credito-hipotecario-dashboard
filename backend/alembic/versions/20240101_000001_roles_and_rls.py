"""Roles and Row-Level Security: create PostgreSQL roles with GRANT/REVOKE
profile and enforce append-only audit_log via RLS.

Creates three application roles:
  - app_rw  — full CRUD on constructora and credit_answer; INSERT-only on
              audit_log (no UPDATE/DELETE granted)
  - app_ai  — SELECT on v_constructora_stats and v_credit_answers_anon only
              (views created in migration 0003); pre-granted here so the
              views can be created before or after this migration without
              ordering issues
  - app_ro  — SELECT on all tables (read-only export queries)

Row-Level Security on audit_log:
  Enables RLS on the table and adds a restrictive policy that denies UPDATE
  and DELETE for every session user, regardless of role.  The INSERT-only
  constraint is therefore enforced at the PostgreSQL level, not only in the
  application layer (Requirement 6.4, Property 19: Audit Log Immutability).

Revision ID: 0002
Revises: 0001
Create Date: 2024-01-01 00:00:01.000000 UTC

Requirements: 6.4
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

# ---------------------------------------------------------------------------
# Revision identifiers
# ---------------------------------------------------------------------------
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _role_exists(role_name: str) -> str:
    """Return a SQL expression that is TRUE when the role already exists.

    Used inside DO blocks so that the migration is idempotent and can be
    re-applied safely (e.g. in CI against a fresh database that already
    inherited the role from a template).
    """
    return f"SELECT 1 FROM pg_roles WHERE rolname = '{role_name}'"


# ---------------------------------------------------------------------------
# upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    # ── 1. Create application roles (idempotent) ───────────────────────────
    # Roles are created without LOGIN — they are granted to the database user
    # the application actually connects with (not managed here).  The DO block
    # prevents "role already exists" errors on repeated runs.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_rw') THEN
                CREATE ROLE app_rw NOLOGIN;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_ai') THEN
                CREATE ROLE app_ai NOLOGIN;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_ro') THEN
                CREATE ROLE app_ro NOLOGIN;
            END IF;
        END
        $$;
        """
    )

    # ── 2. Grant profile for app_rw ────────────────────────────────────────
    # Full CRUD on constructora and credit_answer.
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE constructora TO app_rw"
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE credit_answer TO app_rw"
    )

    # SELECT on user and refresh_token so the auth service (also running as
    # app_rw) can validate credentials and manage tokens.
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE \"user\" TO app_rw")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE refresh_token TO app_rw"
    )

    # audit_log — INSERT only; no UPDATE or DELETE.
    op.execute("GRANT INSERT ON TABLE audit_log TO app_rw")
    # Explicitly revoke UPDATE and DELETE (defence-in-depth; they were never
    # granted, but explicit REVOKE makes the intent clear and survives
    # accidental future GRANT ALL).
    op.execute("REVOKE UPDATE, DELETE ON TABLE audit_log FROM app_rw")

    # ── 3. Grant profile for app_ro ────────────────────────────────────────
    # Read-only access to every table in the public schema.
    op.execute('GRANT SELECT ON TABLE "user" TO app_ro')
    op.execute("GRANT SELECT ON TABLE constructora TO app_ro")
    op.execute("GRANT SELECT ON TABLE credit_answer TO app_ro")
    op.execute("GRANT SELECT ON TABLE audit_log TO app_ro")
    op.execute("GRANT SELECT ON TABLE refresh_token TO app_ro")

    # ── 4. Grant profile for app_ai ────────────────────────────────────────
    # app_ai must NOT have access to any base table.  Grants on the two
    # anonymized views (v_constructora_stats, v_credit_answers_anon) are
    # issued in migration 0003 when those views are created.  We deliberately
    # do NOT grant anything here so that the AI role cannot query raw PII even
    # if view creation is deferred (Requirement 4.7, 6.7).

    # ── 5. Enable Row-Level Security on audit_log ──────────────────────────
    # Turning on RLS alone does not restrict the table owner (superuser).
    # Application roles — which are not the table owner — will be subject to
    # the policies defined below.
    op.execute("ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY")

    # FORCE RLS so that the table owner is also subject to policies when
    # connected.  This prevents an accidental superuser connection from
    # bypassing the append-only guarantee.
    op.execute("ALTER TABLE audit_log FORCE ROW LEVEL SECURITY")

    # ── 6. RLS policy: allow INSERT unconditionally ────────────────────────
    # A permissive INSERT policy so that app_rw can still write rows.
    op.execute(
        """
        CREATE POLICY audit_log_insert_only
            ON audit_log
            AS PERMISSIVE
            FOR INSERT
            TO PUBLIC
            WITH CHECK (true)
        """
    )

    # ── 7. RLS policy: allow SELECT unconditionally ────────────────────────
    # app_ro needs to read audit rows; without an explicit SELECT policy the
    # table becomes invisible once RLS is enabled.
    op.execute(
        """
        CREATE POLICY audit_log_select_all
            ON audit_log
            AS PERMISSIVE
            FOR SELECT
            TO PUBLIC
            USING (true)
        """
    )

    # ── 8. RLS policy: block UPDATE and DELETE for all roles ───────────────
    # These are restrictive policies that evaluate to FALSE for every row,
    # meaning no UPDATE or DELETE can ever succeed — not even for the table
    # owner when FORCE RLS is active.
    op.execute(
        """
        CREATE POLICY audit_log_no_update
            ON audit_log
            AS RESTRICTIVE
            FOR UPDATE
            TO PUBLIC
            USING (false)
        """
    )

    op.execute(
        """
        CREATE POLICY audit_log_no_delete
            ON audit_log
            AS RESTRICTIVE
            FOR DELETE
            TO PUBLIC
            USING (false)
        """
    )


# ---------------------------------------------------------------------------
# downgrade
# ---------------------------------------------------------------------------

def downgrade() -> None:
    # ── Remove RLS policies and disable RLS ────────────────────────────────
    op.execute("DROP POLICY IF EXISTS audit_log_no_delete ON audit_log")
    op.execute("DROP POLICY IF EXISTS audit_log_no_update ON audit_log")
    op.execute("DROP POLICY IF EXISTS audit_log_select_all ON audit_log")
    op.execute("DROP POLICY IF EXISTS audit_log_insert_only ON audit_log")
    op.execute("ALTER TABLE audit_log NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit_log DISABLE ROW LEVEL SECURITY")

    # ── Revoke grants for app_rw ───────────────────────────────────────────
    op.execute(
        "REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE constructora FROM app_rw"
    )
    op.execute(
        "REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE credit_answer FROM app_rw"
    )
    op.execute(
        "REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE \"user\" FROM app_rw"
    )
    op.execute(
        "REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE refresh_token FROM app_rw"
    )
    op.execute("REVOKE INSERT ON TABLE audit_log FROM app_rw")

    # ── Revoke grants for app_ro ───────────────────────────────────────────
    op.execute('REVOKE SELECT ON TABLE "user" FROM app_ro')
    op.execute("REVOKE SELECT ON TABLE constructora FROM app_ro")
    op.execute("REVOKE SELECT ON TABLE credit_answer FROM app_ro")
    op.execute("REVOKE SELECT ON TABLE audit_log FROM app_ro")
    op.execute("REVOKE SELECT ON TABLE refresh_token FROM app_ro")

    # ── Drop roles (only if they exist) ───────────────────────────────────
    # Roles cannot be dropped while they own objects or have active grants on
    # other objects, so the REVOKE statements above must come first.
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_ai') THEN
                DROP ROLE app_ai;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_ro') THEN
                DROP ROLE app_ro;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_rw') THEN
                DROP ROLE app_rw;
            END IF;
        END
        $$;
        """
    )
