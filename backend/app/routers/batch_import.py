"""Batch import endpoint for credit answers.

POST /v1/import/credit-answers

Validates each record individually with Pydantic v2, encrypts PII for valid
records, and returns:
  {
    "accepted": [<list of created IDs>],
    "rejected": [{"record": {...}, "errors": [...]}]
  }

Requirements: 5.6
Property 18: Batch Import Validation Completeness
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.credit_answer import CreditAnswerCreate
from app.services.credit_answer import create_credit_answer

router = APIRouter(prefix="/v1/import", tags=["import"])


class BatchImportResponse:
    pass


@router.post("/credit-answers")
async def batch_import(
    records: list[dict[str, Any]],
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Import a batch of credit answer records.

    Each record is validated independently; validation failures are collected
    and returned without aborting the entire batch.
    """
    user = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    actor_id = uuid.UUID(user.sub)
    actor_role = user.role

    accepted: list[str] = []
    rejected: list[dict[str, Any]] = []

    for raw_record in records:
        try:
            data = CreditAnswerCreate.model_validate(raw_record)
        except ValidationError as exc:
            rejected.append({"record": raw_record, "errors": exc.errors()})
            continue

        try:
            ca = await create_credit_answer(session, data, actor_id, actor_role)
            accepted.append(str(ca.id))
        except Exception as exc:
            rejected.append({"record": raw_record, "errors": [str(exc)]})

    # Only commit if there were accepted records; rollback on full failure.
    if accepted:
        try:
            await session.commit()
        except Exception as exc:
            await session.rollback()
            raise HTTPException(status_code=500, detail=f"Commit failed: {exc}") from exc
    elif rejected:
        await session.rollback()

    return {"accepted": accepted, "rejected": rejected}
