"""SQLAlchemy model for the `credit_answer` table.

PII columns (applicant_name_enc, applicant_rut_enc) are stored as BYTEA;
the app layer encrypts on write and decrypts on read via
app.utils.crypto.encrypt_pii / decrypt_pii.

Requirements: 6.2
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, LargeBinary, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class CreditAnswer(Base):
    __tablename__ = "credit_answer"
    __table_args__ = (
        CheckConstraint(
            "status IN ('approved', 'rejected', 'pending', 'conditional')",
            name="ck_credit_answer_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    constructora_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("constructora.id", ondelete="RESTRICT"),
        nullable=False,
    )
    application_id: Mapped[str] = mapped_column(String(100), nullable=False)
    # AES-256 encrypted PII (never stored as plaintext).
    applicant_name_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    applicant_rut_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(15), nullable=False, server_default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    constructora: Mapped["Constructora"] = relationship(back_populates="credit_answers")  # noqa: F821
