"""LangChain tools for the AI analysis agent.

Each tool queries ONLY the anonymized views (v_constructora_stats,
v_credit_answers_anon) via the app_ai database role.  Raw PII columns are
never accessible to this layer.

Tools:
  get_constructora_stats     — full stats for all constructoras
  get_top_constructoras      — top N by approval rate
  detect_anomalies_tool      — flag statistically anomalous approval rates
  search_credit_answers      — search credit answers by status / constructora

Requirements: 4.1, 4.3, 4.4, 4.7
"""

from __future__ import annotations

import os
from typing import Any

from langchain_core.tools import tool
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.agent.stats import ConstructoraStats, detect_anomalies

# ---------------------------------------------------------------------------
# DB session using the app_ai role
# ---------------------------------------------------------------------------

def _ai_session_factory() -> async_sessionmaker[AsyncSession]:
    # Connect as app_ai (read-only, views-only role).
    db_url = os.environ.get("DATABASE_URL", "postgresql+psycopg://localhost/credito")
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif db_url.startswith("postgresql://") and "+psycopg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_async_engine(db_url, pool_pre_ping=True)
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_ai_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = _ai_session_factory()
    return _session_factory


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
async def get_constructora_stats() -> list[dict[str, Any]]:
    """Return aggregate statistics for all constructoras.

    Queries v_constructora_stats only — no raw PII.
    """
    factory = get_ai_session_factory()
    async with factory() as session:
        result = await session.execute(
            text(
                "SELECT constructora_id::text, name, rut, status, "
                "total_answers, approved, rejected, pending, conditional, "
                "approval_rate, last_activity_at "
                "FROM v_constructora_stats "
                "ORDER BY approval_rate DESC"
            )
        )
        rows = result.mappings().all()
        return [dict(row) for row in rows]


@tool
async def get_top_constructoras(n: int = 5) -> list[dict[str, Any]]:
    """Return the top N constructoras by approval rate.

    Args:
        n: Number of top constructoras to return (default 5).

    Queries v_constructora_stats only — no raw PII.
    """
    factory = get_ai_session_factory()
    async with factory() as session:
        result = await session.execute(
            text(
                "SELECT constructora_id::text, name, rut, total_answers, "
                "approved, rejected, pending, conditional, approval_rate "
                "FROM v_constructora_stats "
                "ORDER BY approval_rate DESC "
                "LIMIT :n"
            ),
            {"n": max(1, int(n))},
        )
        rows = result.mappings().all()
        return [dict(row) for row in rows]


@tool
async def detect_anomalies_tool(threshold: float = 2.0) -> list[dict[str, Any]]:
    """Detect constructoras with anomalous approval rates (|z-score| > threshold).

    Args:
        threshold: Standard-deviation threshold for anomaly detection (default 2.0).

    Queries v_constructora_stats only — no raw PII.
    """
    factory = get_ai_session_factory()
    async with factory() as session:
        result = await session.execute(
            text(
                "SELECT constructora_id::text AS constructora_id, name, "
                "approval_rate::float "
                "FROM v_constructora_stats"
            )
        )
        rows = result.mappings().all()

    stats = [
        ConstructoraStats(
            constructora_id=row["constructora_id"],
            name=row["name"],
            approval_rate=float(row["approval_rate"]),
        )
        for row in rows
    ]
    anomalies = detect_anomalies(stats, threshold=threshold)
    return [
        {
            "constructora_id": a.constructora_id,
            "name": a.name,
            "approval_rate": a.approval_rate,
            "z_score": a.z_score,
            "is_anomalous": a.is_anomalous,
            "mean": a.mean,
            "std_dev": a.std_dev,
        }
        for a in anomalies
    ]


@tool
async def search_credit_answers(
    constructora_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Search credit answers by constructora or status.

    Args:
        constructora_id: Optional UUID string to filter by constructora.
        status: Optional status filter ('approved'|'rejected'|'pending'|'conditional').
        limit: Maximum number of results (default 50, max 200).

    Queries v_credit_answers_anon only — no raw PII columns.
    """
    conditions = []
    params: dict[str, Any] = {"limit": min(int(limit), 200)}

    if constructora_id:
        conditions.append("constructora_id = :constructora_id::uuid")
        params["constructora_id"] = constructora_id
    if status:
        conditions.append("status = :status")
        params["status"] = status

    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
    query = (
        f"SELECT id::text, constructora_id::text, application_id, "
        f"requested_amount, status, created_at, constructora_name, constructora_rut "
        f"FROM v_credit_answers_anon {where_clause} "
        f"ORDER BY created_at DESC LIMIT :limit"
    )

    factory = get_ai_session_factory()
    async with factory() as session:
        result = await session.execute(text(query), params)
        rows = result.mappings().all()
        return [dict(row) for row in rows]
