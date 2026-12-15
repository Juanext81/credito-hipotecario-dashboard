"""Failed-login counter and account lockout logic.

Business rules (Requirement 1.3, Property 2: Lockout on Third Consecutive Failure):
  - Increment failed_login_count on every failed login attempt.
  - On the third consecutive failure, set locked_until = now() + 30 minutes.
  - Reset failed_login_count to 0 on a successful login.
  - If locked_until is in the future, reject login immediately without
    incrementing the counter.

This module contains pure service functions that operate on a SQLAlchemy
AsyncSession.  They do NOT hash or verify passwords — that responsibility
belongs to the caller.

Requirements: 1.3
Property 2: Lockout on Third Consecutive Failure
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_FAILED_ATTEMPTS = 3
LOCKOUT_DURATION_MINUTES = 30


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def is_locked(session: AsyncSession, user_id: UUID) -> bool:
    """Return True if the account is currently locked.

    Args:
        session: Active database session.
        user_id: UUID of the user to check.

    Returns:
        True when ``locked_until`` is set and in the future.
    """
    result = await session.execute(
        select(User.locked_until).where(User.id == user_id)
    )
    locked_until: datetime | None = result.scalar_one_or_none()
    if locked_until is None:
        return False
    return locked_until > datetime.now(tz=timezone.utc)


async def record_failed_login(session: AsyncSession, user_id: UUID) -> int:
    """Increment the failed-login counter; lock the account on the third failure.

    If the counter reaches MAX_FAILED_ATTEMPTS (3), ``locked_until`` is set
    to now + 30 minutes.

    Args:
        session: Active database session.
        user_id: UUID of the user who failed to authenticate.

    Returns:
        The new value of ``failed_login_count`` after incrementing.
    """
    # Fetch current counter inside the same transaction.
    result = await session.execute(
        select(User.failed_login_count).where(User.id == user_id)
    )
    current_count: int = result.scalar_one_or_none() or 0
    new_count = current_count + 1

    now = datetime.now(tz=timezone.utc)
    locked_until: datetime | None = None
    if new_count >= MAX_FAILED_ATTEMPTS:
        locked_until = now + timedelta(minutes=LOCKOUT_DURATION_MINUTES)

    await session.execute(
        update(User)
        .where(User.id == user_id)
        .values(
            failed_login_count=new_count,
            locked_until=locked_until,
            updated_at=now,
        )
    )
    await session.flush()
    return new_count


async def reset_failed_login(session: AsyncSession, user_id: UUID) -> None:
    """Reset the failed-login counter and clear any active lockout.

    Call this after a *successful* authentication to restore normal access.

    Args:
        session: Active database session.
        user_id: UUID of the user who successfully authenticated.
    """
    await session.execute(
        update(User)
        .where(User.id == user_id)
        .values(
            failed_login_count=0,
            locked_until=None,
            updated_at=datetime.now(tz=timezone.utc),
        )
    )
    await session.flush()


__all__ = [
    "MAX_FAILED_ATTEMPTS",
    "LOCKOUT_DURATION_MINUTES",
    "is_locked",
    "record_failed_login",
    "reset_failed_login",
]
