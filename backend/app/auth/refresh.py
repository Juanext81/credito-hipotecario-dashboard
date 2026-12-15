"""Refresh token storage and rotation.

Design (Requirements 1.1, 1.2):
  - The opaque refresh token is a cryptographically random string.
  - Only the SHA-256 hash of the token is stored server-side in the
    ``refresh_token`` table.
  - On rotation: the old token is revoked, a new token is issued and stored.
  - On revoke: all tokens for a user can be invalidated (e.g. on sign-out).

Requirements: 1.1, 1.2
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REFRESH_TOKEN_BYTES = 64          # 512 bits of entropy
REFRESH_TOKEN_EXPIRE_DAYS = 30


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _hash_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of *raw_token*."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _generate_raw_token() -> str:
    """Return a cryptographically random URL-safe token string."""
    return secrets.token_urlsafe(REFRESH_TOKEN_BYTES)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def create_refresh_token(
    session: AsyncSession,
    user_id: UUID,
) -> str:
    """Create and persist a new refresh token for *user_id*.

    Args:
        session: Active database session.
        user_id: UUID of the authenticated user.

    Returns:
        The raw (unhashed) refresh token string to send to the client.
    """
    raw_token = _generate_raw_token()
    token_hash = _hash_token(raw_token)
    expires_at = datetime.now(tz=timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    db_token = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        revoked=False,
    )
    session.add(db_token)
    await session.flush()
    return raw_token


async def rotate_refresh_token(
    session: AsyncSession,
    raw_token: str,
) -> tuple[str, UUID] | None:
    """Validate *raw_token*, revoke it, and issue a new one.

    Args:
        session: Active database session.
        raw_token: The raw refresh token received from the client.

    Returns:
        A ``(new_raw_token, user_id)`` tuple on success, or ``None`` if the
        token is invalid, expired, or already revoked.
    """
    token_hash = _hash_token(raw_token)
    result = await session.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    db_token: RefreshToken | None = result.scalar_one_or_none()

    if db_token is None:
        return None
    if db_token.revoked:
        return None
    if db_token.expires_at < datetime.now(tz=timezone.utc):
        return None

    # Revoke the old token.
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.id == db_token.id)
        .values(revoked=True)
    )

    # Issue a fresh token.
    new_raw = await create_refresh_token(session, db_token.user_id)
    await session.flush()
    return new_raw, db_token.user_id


async def revoke_all_tokens_for_user(
    session: AsyncSession,
    user_id: UUID,
) -> int:
    """Revoke all active refresh tokens for *user_id*.

    Used during sign-out or forced session termination.

    Args:
        session: Active database session.
        user_id: UUID of the user whose tokens should be invalidated.

    Returns:
        The number of tokens revoked.
    """
    result = await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False))
        .values(revoked=True)
        .returning(RefreshToken.id)
    )
    await session.flush()
    return len(result.fetchall())


__all__ = [
    "REFRESH_TOKEN_BYTES",
    "REFRESH_TOKEN_EXPIRE_DAYS",
    "create_refresh_token",
    "rotate_refresh_token",
    "revoke_all_tokens_for_user",
]
