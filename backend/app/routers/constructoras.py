"""Constructora CRUD router.

Endpoints:
  GET    /v1/constructoras              — paginated, searchable list
  POST   /v1/constructoras              — create (admin only)
  GET    /v1/constructoras/{id}         — get by ID
  PATCH  /v1/constructoras/{id}         — update (admin only)
  DELETE /v1/constructoras/{id}         — soft-deactivate (admin only)

Requirements: 2.1, 2.3, 2.4
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.constructora import (
    ConstructoraCreate,
    ConstructoraListResponse,
    ConstructoraResponse,
    ConstructoraUpdate,
)
from app.services.constructora import (
    create_constructora,
    deactivate_constructora,
    get_constructora,
    list_constructoras,
    update_constructora,
)

router = APIRouter(prefix="/v1/constructoras", tags=["constructoras"])


def _actor(request: Request) -> tuple[uuid.UUID, str]:
    user = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return uuid.UUID(user.sub), user.role


@router.get("", response_model=ConstructoraListResponse)
async def list_all(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: Optional[str] = Query(None, max_length=100),
    status: Optional[str] = Query(None, pattern="^(active|inactive)$"),
    session: AsyncSession = Depends(get_db),
):
    return await list_constructoras(session, page=page, page_size=page_size, search=search, status_filter=status)


@router.post("", response_model=ConstructoraResponse, status_code=201)
async def create(
    body: ConstructoraCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    actor_id, actor_role = _actor(request)
    try:
        constructora = await create_constructora(session, body, actor_id, actor_role)
        await session.commit()
        return ConstructoraResponse.model_validate(constructora)
    except Exception as exc:
        await session.rollback()
        if "uq_constructora_rut" in str(exc):
            raise HTTPException(status_code=409, detail="A constructora with this RUT already exists")
        raise


@router.get("/{constructora_id}", response_model=ConstructoraResponse)
async def get_one(constructora_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    obj = await get_constructora(session, constructora_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Constructora not found")
    return ConstructoraResponse.model_validate(obj)


@router.patch("/{constructora_id}", response_model=ConstructoraResponse)
async def patch(
    constructora_id: uuid.UUID,
    body: ConstructoraUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    actor_id, actor_role = _actor(request)
    try:
        obj = await update_constructora(session, constructora_id, body, actor_id, actor_role)
        if obj is None:
            raise HTTPException(status_code=404, detail="Constructora not found")
        await session.commit()
        return ConstructoraResponse.model_validate(obj)
    except HTTPException:
        raise
    except Exception as exc:
        await session.rollback()
        raise HTTPException(status_code=500, detail="Internal error") from exc


@router.delete("/{constructora_id}", status_code=204)
async def deactivate(
    constructora_id: uuid.UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    actor_id, actor_role = _actor(request)
    obj = await deactivate_constructora(session, constructora_id, actor_id, actor_role)
    if obj is None:
        raise HTTPException(status_code=404, detail="Constructora not found")
    await session.commit()
