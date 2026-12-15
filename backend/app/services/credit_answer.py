"""Credit Answer service layer.

Operations:
  - list with filter + pagination (constructora, status, date range)
  - get by ID
  - create (encrypt PII on write)
  - update status (write AuditLog)
  - CSV export

Requirements: 3.1, 3.2, 3.4, 3.6
"""

from __future__ import annotations

import csv
import io
import math
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.credit_answer import CreditAnswer
from app.schemas.credit_answer import (
    CreditAnswerCreate,
    CreditAnswerExportRow,
    CreditAnswerListResponse,
    CreditAnswerResponse,
)
from app.services.audit import append_audit_entry
from app.utils.crypto import decrypt_pii, encrypt_pii
from app.utils.masking import mask_applicant_name, mask_rut


def _to_response(ca: CreditAnswer) -> CreditAnswerResponse:
    name = decrypt_pii(ca.applicant_name_enc)
    rut = decrypt_pii(ca.applicant_rut_enc)
    return CreditAnswerResponse(
        id=ca.id,
        constructora_id=ca.constructora_id,
        application_id=ca.application_id,
        applicant_name_masked=mask_applicant_name(name),
        applicant_rut_masked=mask_rut(rut),
        requested_amount=ca.requested_amount,
        status=ca.status,
        created_at=ca.created_at,
        updated_at=ca.updated_at,
    )


async def create_credit_answer(
    session: AsyncSession,
    data: CreditAnswerCreate,
    actor_id: UUID,
    actor_role: str,
) -> CreditAnswer:
    ca = CreditAnswer(
        constructora_id=data.constructora_id,
        application_id=data.application_id,
        applicant_name_enc=encrypt_pii(data.applicant_name),
        applicant_rut_enc=encrypt_pii(data.applicant_rut),
        requested_amount=data.requested_amount,
        status=data.status,
    )
    session.add(ca)
    await session.flush()

    await append_audit_entry(
        session,
        actor_id=actor_id,
        actor_role=actor_role,
        action="credit_answer.create",
        resource_type="credit_answer",
        resource_id=ca.id,
        after={"status": ca.status, "constructora_id": str(ca.constructora_id)},
    )
    return ca


async def get_credit_answer(
    session: AsyncSession, credit_answer_id: UUID
) -> CreditAnswerResponse | None:
    result = await session.execute(select(CreditAnswer).where(CreditAnswer.id == credit_answer_id))
    ca: CreditAnswer | None = result.scalar_one_or_none()
    return _to_response(ca) if ca else None


async def list_credit_answers(
    session: AsyncSession,
    page: int = 1,
    page_size: int = 25,
    constructora_id: UUID | None = None,
    status_filter: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> CreditAnswerListResponse:
    query = select(CreditAnswer)
    if constructora_id:
        query = query.where(CreditAnswer.constructora_id == constructora_id)
    if status_filter:
        query = query.where(CreditAnswer.status == status_filter)
    if date_from:
        query = query.where(CreditAnswer.created_at >= date_from)
    if date_to:
        query = query.where(CreditAnswer.created_at <= date_to)

    total: int = (await session.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    offset = (page - 1) * page_size
    rows = (await session.execute(query.order_by(CreditAnswer.created_at.desc()).offset(offset).limit(page_size))).scalars().all()

    pages = math.ceil(total / page_size) if page_size else 1
    return CreditAnswerListResponse(
        items=[_to_response(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


async def update_credit_answer_status(
    session: AsyncSession,
    credit_answer_id: UUID,
    new_status: str,
    actor_id: UUID,
    actor_role: str,
) -> CreditAnswerResponse | None:
    result = await session.execute(select(CreditAnswer).where(CreditAnswer.id == credit_answer_id))
    ca: CreditAnswer | None = result.scalar_one_or_none()
    if ca is None:
        return None

    old_status = ca.status
    ca.status = new_status
    ca.updated_at = datetime.now(tz=timezone.utc)
    await session.flush()

    await append_audit_entry(
        session,
        actor_id=actor_id,
        actor_role=actor_role,
        action="credit_answer.status_update",
        resource_type="credit_answer",
        resource_id=credit_answer_id,
        before={"status": old_status},
        after={"status": new_status},
    )
    return _to_response(ca)


async def export_credit_answers_csv(
    session: AsyncSession,
    constructora_id: UUID | None = None,
    status_filter: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> str:
    """Return CSV string of matching credit answers (no raw PII).

    Requirements: 3.4
    """
    query = select(CreditAnswer)
    if constructora_id:
        query = query.where(CreditAnswer.constructora_id == constructora_id)
    if status_filter:
        query = query.where(CreditAnswer.status == status_filter)
    if date_from:
        query = query.where(CreditAnswer.created_at >= date_from)
    if date_to:
        query = query.where(CreditAnswer.created_at <= date_to)

    rows = (await session.execute(query.order_by(CreditAnswer.created_at.desc()))).scalars().all()

    output = io.StringIO()
    # Use field names from model.
    fieldnames = list(CreditAnswerExportRow.model_fields.keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for ca in rows:
        name = decrypt_pii(ca.applicant_name_enc)
        rut = decrypt_pii(ca.applicant_rut_enc)
        writer.writerow(
            CreditAnswerExportRow(
                id=str(ca.id),
                constructora_id=str(ca.constructora_id),
                application_id=ca.application_id,
                applicant_name_masked=mask_applicant_name(name),
                applicant_rut_masked=mask_rut(rut),
                requested_amount=str(ca.requested_amount),
                status=ca.status,
                created_at=ca.created_at.isoformat(),
                updated_at=ca.updated_at.isoformat(),
            ).model_dump()
        )

    return output.getvalue()
