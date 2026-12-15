"""Audit log service — append-only entries.

Provides a single function: append_audit_entry.  No update or delete paths
exist in this service, enforcing the append-only guarantee at the application
layer (supplemented by PostgreSQL RLS in migration 0002).

Requirements: 6.4
Property 19: Audit Log Immutability
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


async def append_audit_entry(
    session: AsyncSession,
    *,
    actor_id: UUID,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: UUID | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> AuditLog:
    """Insert a new audit log entry.

    Args:
        session: Active database session (must be flushed/committed by caller).
        actor_id: UUID of the user performing the action.
        actor_role: Role of the actor at the time of the action.
        action: Short action name, e.g. ``"constructora.create"``.
        resource_type: Type of the affected resource, e.g. ``"constructora"``.
        resource_id: UUID of the affected resource instance (optional).
        before: Snapshot of the resource state before the action (optional).
        after: Snapshot of the resource state after the action (optional).

    Returns:
        The newly created :class:`AuditLog` instance (not yet committed).
    """
    entry = AuditLog(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        before_state=before,
        after_state=after,
    )
    session.add(entry)
    await session.flush()
    return entry
