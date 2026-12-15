"""Credit Answer router.

Endpoints:
  GET    /v1/credit-answers                     — paginated/filtered list
  GET    /v1/credit-answers/export              — CSV download
  GET    /v1/credit-answers/{id}               — get by ID
  PATCH  /v1/credit-answers/{id}/status        — update status

Requirements: 3.1, 3.2, 3.4, 3.5, 3.6
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.credit_answer import (
    CreditAnswerListResponse,
    CreditAnswerResponse,
    CreditAnswerStatusUpdate,
)
from app.services.credit_answer import (
    export_credit_answers_csv,
    get_credit_answer,
    list_credit_answers,
    update_credit_answer_status,
)

router = APIRouter(prefix="/v1/credit-answers", tags=["credit-answers"])


def _actor(request: Request) -> tuple[uuid.UUID, str]:
    user = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return uuid.UUID(user.sub), user.role


@router.get("", response_model=CreditAnswerListResponse)
async def list_all(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    constructora_id: Optional[uuid.UUID] = Query(None),
    status: Optional[str] = Query(None, pattern="^(approved|rejected|pending|conditional)$"),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    return await list_credit_answers(
        session,
        page=page,
        page_size=page_size,
        constructora_id=constructora_id,
        status_filter=status,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/export")
async def export_csv(
    constructora_id: Optional[uuid.UUID] = Query(None),
    status: Optional[str] = Query(None, pattern="^(approved|rejected|pending|conditional)$"),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    csv_data = await export_credit_answers_csv(
        session,
        constructora_id=constructora_id,
        status_filter=status,
        date_from=date_from,
        date_to=date_to,
    )
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=credit_answers.csv"},
    )


@router.get("/{credit_answer_id}", response_model=CreditAnswerResponse)
async def get_one(credit_answer_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    result = await get_credit_answer(session, credit_answer_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Credit answer not found")
    return result


@router.patch("/{credit_answer_id}/status", response_model=CreditAnswerResponse)
async def update_status(
    credit_answer_id: uuid.UUID,
    body: CreditAnswerStatusUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    actor_id, actor_role = _actor(request)
    result = await update_credit_answer_status(
        session, credit_answer_id, body.status, actor_id, actor_role
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Credit answer not found")
    await session.commit()
    return result
