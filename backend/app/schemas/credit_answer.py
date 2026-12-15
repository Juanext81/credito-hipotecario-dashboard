"""Pydantic v2 request/response models for Credit Answer.

The masked-output schema applies mask_applicant_name and mask_rut before
serialization so raw PII never leaves the backend.

Requirements: 3.3
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, Field

CreditAnswerStatus = Literal["approved", "rejected", "pending", "conditional"]


class CreditAnswerCreate(BaseModel):
    constructora_id: uuid.UUID
    application_id: str = Field(..., min_length=1, max_length=100)
    applicant_name: str = Field(..., min_length=1, max_length=255)
    applicant_rut: str = Field(..., min_length=3, max_length=20)
    requested_amount: Decimal = Field(..., gt=0, decimal_places=2)
    status: CreditAnswerStatus = "pending"


class CreditAnswerStatusUpdate(BaseModel):
    status: CreditAnswerStatus


class CreditAnswerResponse(BaseModel):
    """Full response — PII is masked before serialization."""

    id: uuid.UUID
    constructora_id: uuid.UUID
    application_id: str
    applicant_name_masked: str    # e.g. "María J."
    applicant_rut_masked: str     # e.g. "****5678"
    requested_amount: Decimal
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": False}


class CreditAnswerListResponse(BaseModel):
    items: list[CreditAnswerResponse]
    total: int
    page: int
    page_size: int
    pages: int


class CreditAnswerExportRow(BaseModel):
    """Flat row for CSV export — no PII."""

    id: str
    constructora_id: str
    application_id: str
    applicant_name_masked: str
    applicant_rut_masked: str
    requested_amount: str
    status: str
    created_at: str
    updated_at: str
