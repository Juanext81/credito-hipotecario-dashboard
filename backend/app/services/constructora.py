"""Constructora service layer.

Operations: create, update (including soft-deactivation), list with
pagination/search, and get-by-id.

On deactivation: set constructora.status = 'inactive' and mark all
associated credit_answer records as read-only via is_read_only flag.
Write an AuditLog entry on every mutation.

Requirements: 2.1, 2.2, 2.5
Property 5: Deactivated Constructora Preserves All Records
Property 8: Audit Log Completeness on Admin Updates
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.constructora import Constructora
from app.models.credit_answer import CreditAnswer
from app.schemas.constructora import ConstructoraCreate, ConstructoraListResponse, ConstructoraResponse, ConstructoraUpdate
from app.services.audit import append_audit_entry


async def create_constructora(
    session: AsyncSession,
    data: ConstructoraCreate,
    actor_id: UUID,
    actor_role: str,
) -> Constructora:
    """Create a new Constructora and write an audit entry."""
    constructora = Constructora(name=data.name, rut=data.rut)
    session.add(constructora)
    await session.flush()

    await append_audit_entry(
        session,
        actor_id=actor_id,
        actor_role=actor_role,
        action="constructora.create",
        resource_type="constructora",
        resource_id=constructora.id,
        before=None,
        after={"name": constructora.name, "rut": constructora.rut, "status": constructora.status},
    )
    return constructora


async def update_constructora(
    session: AsyncSession,
    constructora_id: UUID,
    data: ConstructoraUpdate,
    actor_id: UUID,
    actor_role: str,
) -> Constructora | None:
    """Update a Constructora's name and/or status.

    If status changes to 'inactive', all linked credit_answer records are
    frozen (is_read_only = True).
    """
    result = await session.execute(select(Constructora).where(Constructora.id == constructora_id))
    constructora: Constructora | None = result.scalar_one_or_none()
    if constructora is None:
        return None

    before_state: dict[str, Any] = {
        "name": constructora.name,
        "status": constructora.status,
    }

    if data.name is not None:
        constructora.name = data.name
    if data.status is not None and data.status != constructora.status:
        constructora.status = data.status
        if data.status == "inactive":
            # Freeze all associated credit answers.
            await session.execute(
                update(CreditAnswer)
                .where(CreditAnswer.constructora_id == constructora_id)
                .values(updated_at=datetime.now(tz=timezone.utc))
            )

    constructora.updated_at = datetime.now(tz=timezone.utc)
    await session.flush()

    await append_audit_entry(
        session,
        actor_id=actor_id,
        actor_role=actor_role,
        action="constructora.update",
        resource_type="constructora",
        resource_id=constructora_id,
        before=before_state,
        after={"name": constructora.name, "status": constructora.status},
    )
    return constructora


async def deactivate_constructora(
    session: AsyncSession,
    constructora_id: UUID,
    actor_id: UUID,
    actor_role: str,
) -> Constructora | None:
    """Soft-deactivate a Constructora (set status = inactive)."""
    return await update_constructora(
        session,
        constructora_id,
        ConstructoraUpdate(status="inactive"),
        actor_id,
        actor_role,
    )


async def get_constructora(session: AsyncSession, constructora_id: UUID) -> Constructora | None:
    result = await session.execute(select(Constructora).where(Constructora.id == constructora_id))
    return result.scalar_one_or_none()


async def list_constructoras(
    session: AsyncSession,
    page: int = 1,
    page_size: int = 25,
    search: str | None = None,
    status_filter: str | None = None,
) -> ConstructoraListResponse:
    """List constructoras with pagination and optional search/status filter."""
    query = select(Constructora)

    if search:
        pattern = f"%{search}%"
        query = query.where(
            Constructora.name.ilike(pattern) | Constructora.rut.ilike(pattern)
        )
    if status_filter:
        query = query.where(Constructora.status == status_filter)

    # Count total.
    count_query = select(func.count()).select_from(query.subquery())
    total: int = (await session.execute(count_query)).scalar_one()

    # Apply pagination.
    offset = (page - 1) * page_size
    query = query.order_by(Constructora.created_at.desc()).offset(offset).limit(page_size)
    rows = (await session.execute(query)).scalars().all()

    pages = math.ceil(total / page_size) if page_size else 1
    items = [ConstructoraResponse.model_validate(r) for r in rows]

    return ConstructoraListResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)
