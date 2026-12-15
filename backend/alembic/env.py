"""Alembic environment configuration for Crédito Hipotecario Dashboard.

Reads DATABASE_URL from the environment (or falls back to alembic.ini) so that
the same migration scripts work in every deployment environment without
hard-coded credentials.
"""

from __future__ import annotations

import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# ---------------------------------------------------------------------------
# Alembic Config object — gives access to alembic.ini values
# ---------------------------------------------------------------------------
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ---------------------------------------------------------------------------
# Override sqlalchemy.url with the DATABASE_URL environment variable when
# available.  This keeps credentials out of alembic.ini in production.
# ---------------------------------------------------------------------------
database_url = os.environ.get("DATABASE_URL")
if database_url:
    # SQLAlchemy 2 / psycopg3 driver requires the +psycopg dialect token.
    # Normalise legacy postgres:// URLs produced by some hosting providers.
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    config.set_main_option("sqlalchemy.url", database_url)

# ---------------------------------------------------------------------------
# MetaData for 'autogenerate' support.
# Importing app.models registers every ORM model against Base.metadata so
# Alembic autogenerate can diff the full schema (including refresh_token).
# ---------------------------------------------------------------------------
import app.models  # noqa: F401 — registers all models as a side-effect
from app.models.base import Base

target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Helper: include every schema object (tables, indexes, sequences …)
# ---------------------------------------------------------------------------

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    In offline mode Alembic does not need a live database connection: it
    configures the context with just a URL and emits SQL to stdout (or a
    file) so migrations can be reviewed before being applied.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # Keep transactions explicit so each migration runs in its own block.
        transaction_per_migration=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode with a live database connection."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        # NullPool is recommended for Alembic to avoid holding connections.
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # Keep transactions explicit.
            transaction_per_migration=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
