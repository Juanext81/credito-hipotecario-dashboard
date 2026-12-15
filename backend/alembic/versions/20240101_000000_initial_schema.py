"""Initial schema: enable pgcrypto extension and create all core tables.

Creates the following tables with all columns and constraints from the ER
diagram:
  - user
  - constructora  (UNIQUE on rut)
  - credit_answer (applicant_name_enc / applicant_rut_enc stored as BYTEA)
  - audit_log
  - refresh_token

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000 UTC

Requirements: 2.4, 6.2
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# ---------------------------------------------------------------------------
# Revision identifiers
# ---------------------------------------------------------------------------
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    # ── pgcrypto extension ─────────────────────────────────────────────────
    # Required for gen_random_uuid() (UUID primary keys) and pgp_sym_encrypt /
    # pgp_sym_decrypt (AES-256 column-level encryption for PII fields).
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    # ── user ───────────────────────────────────────────────────────────────
    # Stores banking-staff accounts.  password_hash is stored as bytea so
    # the application can use any hashing scheme (bcrypt output is bytes).
    # role is constrained to 'user' | 'admin' at the application layer; a
    # check constraint is added for defence-in-depth.
    op.create_table(
        "user",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("email", sa.VARCHAR(length=255), nullable=False),
        sa.Column("password_hash", sa.LargeBinary(), nullable=False),
        sa.Column(
            "role",
            sa.VARCHAR(length=10),
            nullable=False,
            server_default="user",
            comment="user | admin",
        ),
        sa.Column(
            "failed_login_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column("locked_until", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("email", name="uq_user_email"),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_user_role"),
    )

    # ── constructora ───────────────────────────────────────────────────────
    # Represents a real estate developer / construction company.
    # rut (Chilean tax ID) must be unique across all records (Requirement 2.4,
    # Property 7: Duplicate RUT Rejection).
    op.create_table(
        "constructora",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.VARCHAR(length=255), nullable=False),
        sa.Column("rut", sa.VARCHAR(length=20), nullable=False),
        sa.Column(
            "status",
            sa.VARCHAR(length=10),
            nullable=False,
            server_default="active",
            comment="active | inactive",
        ),
        sa.Column("last_activity_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("rut", name="uq_constructora_rut"),
        sa.CheckConstraint("status IN ('active', 'inactive')", name="ck_constructora_status"),
    )

    # ── credit_answer ──────────────────────────────────────────────────────
    # Stores individual mortgage credit responses linked to a constructora.
    #
    # PII columns (Requirement 6.2, AES-256 at rest):
    #   applicant_name_enc — BYTEA, encrypted via pgp_sym_encrypt by the app
    #   applicant_rut_enc  — BYTEA, encrypted via pgp_sym_encrypt by the app
    #
    # The raw plaintext values are NEVER stored; the application layer
    # encrypts before INSERT and decrypts after SELECT, then masks before
    # display (Requirement 6.3, Property 11).
    op.create_table(
        "credit_answer",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("constructora_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.VARCHAR(length=100), nullable=False),
        sa.Column(
            "applicant_name_enc",
            sa.LargeBinary(),
            nullable=False,
            comment="AES-256 encrypted applicant full name (pgp_sym_encrypt)",
        ),
        sa.Column(
            "applicant_rut_enc",
            sa.LargeBinary(),
            nullable=False,
            comment="AES-256 encrypted applicant RUT/national ID (pgp_sym_encrypt)",
        ),
        sa.Column(
            "requested_amount",
            sa.Numeric(precision=18, scale=2),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.VARCHAR(length=15),
            nullable=False,
            server_default="pending",
            comment="approved | rejected | pending | conditional",
        ),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["constructora_id"],
            ["constructora.id"],
            name="fk_credit_answer_constructora",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "status IN ('approved', 'rejected', 'pending', 'conditional')",
            name="ck_credit_answer_status",
        ),
    )

    # ── audit_log ──────────────────────────────────────────────────────────
    # Immutable event journal.  No UPDATE or DELETE grants are issued to any
    # application role (enforced by Task 2.2 migration via GRANT/RLS).
    # before_state and after_state use JSONB for flexible change tracking.
    op.create_table(
        "audit_log",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("actor_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_role", sa.VARCHAR(length=10), nullable=False),
        sa.Column("action", sa.VARCHAR(length=100), nullable=False),
        sa.Column("resource_type", sa.VARCHAR(length=100), nullable=False),
        sa.Column("resource_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("before_state", sa.JSON().with_variant(sa.dialects.postgresql.JSONB(), "postgresql"), nullable=True),
        sa.Column("after_state", sa.JSON().with_variant(sa.dialects.postgresql.JSONB(), "postgresql"), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        # actor_id is a soft FK — we do NOT use a hard FK here so that audit
        # records are preserved even if a user account is later deleted.
    )

    # ── refresh_token ──────────────────────────────────────────────────────
    # Server-side refresh token store.  token_hash stores a hashed form of
    # the opaque refresh token; the plaintext is never persisted.
    op.create_table(
        "refresh_token",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.VARCHAR(length=255), nullable=False),
        sa.Column(
            "expires_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "revoked",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name="fk_refresh_token_user",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("token_hash", name="uq_refresh_token_hash"),
    )

    # ── Indexes ────────────────────────────────────────────────────────────
    # Covering indexes for the most common query patterns.

    # Look up a user by email (login flow).
    op.create_index("ix_user_email", "user", ["email"])

    # Filter credit answers by constructora + status (most common list query).
    op.create_index(
        "ix_credit_answer_constructora_status",
        "credit_answer",
        ["constructora_id", "status"],
    )

    # Date-range filtering on credit answers.
    op.create_index(
        "ix_credit_answer_created_at",
        "credit_answer",
        ["created_at"],
    )

    # Audit log queries by actor.
    op.create_index("ix_audit_log_actor_id", "audit_log", ["actor_id"])

    # Audit log queries by resource.
    op.create_index(
        "ix_audit_log_resource",
        "audit_log",
        ["resource_type", "resource_id"],
    )

    # Refresh token lookup by token_hash (login / refresh flow).
    op.create_index(
        "ix_refresh_token_token_hash",
        "refresh_token",
        ["token_hash"],
    )

    # Refresh token lookup by user (revoke-all-sessions flow).
    op.create_index(
        "ix_refresh_token_user_id",
        "refresh_token",
        ["user_id"],
    )


# ---------------------------------------------------------------------------
# downgrade
# ---------------------------------------------------------------------------

def downgrade() -> None:
    # Drop indexes first (most are dropped implicitly with their table, but
    # multi-column indexes and those on tables dropped early need explicit
    # removal to avoid errors in partial rollback scenarios).
    op.drop_index("ix_refresh_token_user_id", table_name="refresh_token")
    op.drop_index("ix_refresh_token_token_hash", table_name="refresh_token")
    op.drop_index("ix_audit_log_resource", table_name="audit_log")
    op.drop_index("ix_audit_log_actor_id", table_name="audit_log")
    op.drop_index("ix_credit_answer_created_at", table_name="credit_answer")
    op.drop_index("ix_credit_answer_constructora_status", table_name="credit_answer")
    op.drop_index("ix_user_email", table_name="user")

    # Drop tables in reverse dependency order.
    op.drop_table("refresh_token")
    op.drop_table("audit_log")
    op.drop_table("credit_answer")
    op.drop_table("constructora")
    op.drop_table("user")

    # Remove the pgcrypto extension last.
    # NOTE: Only drop if no other schema object depends on it.
    op.execute("DROP EXTENSION IF EXISTS pgcrypto")
