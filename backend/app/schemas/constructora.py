"""Pydantic v2 request/response models for Constructora.

Requirements: 2.1, 2.3
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ConstructoraCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    rut: str = Field(..., min_length=3, max_length=20)

    @field_validator("rut")
    @classmethod
    def rut_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("rut cannot be blank")
        return v.strip()


class ConstructoraUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    status: Optional[Literal["active", "inactive"]] = None


class ConstructoraResponse(BaseModel):
    id: uuid.UUID
    name: str
    rut: str
    status: str
    last_activity_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConstructoraListResponse(BaseModel):
    items: list[ConstructoraResponse]
    total: int
    page: int
    page_size: int
    pages: int
