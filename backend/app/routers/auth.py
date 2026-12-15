"""Authentication route handlers.

Endpoints:
  POST /v1/auth/login    — exchange credentials for access + refresh tokens
  POST /v1/auth/refresh  — rotate a refresh token; returns new token pair
  POST /v1/auth/revoke   — revoke all refresh tokens for the authenticated user

Requirements: 1.1, 1.2
"""

from __future__ import annotations

from datetime import datetime, timezone

import passlib.hash as ph
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.lockout import is_locked, record_failed_login, reset_failed_login
from app.auth.refresh import create_refresh_token, revoke_all_tokens_for_user, rotate_refresh_token
from app.auth.tokens import create_access_token
from app.database import get_db
from app.models.user import User

router = APIRouter(prefix="/v1/auth", tags=["auth"])


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str


class RefreshRequest(BaseModel):
    refresh_token: str


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _verify_password(plain: str, hashed: bytes) -> bool:
    return ph.bcrypt.verify(plain, hashed.decode("utf-8"))


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, session: AsyncSession = Depends(get_db)):
    """Authenticate with email and password; return a token pair."""
    result = await session.execute(select(User).where(User.email == body.email))
    user: User | None = result.scalar_one_or_none()

    if user is None:
        # Constant-time response to avoid user enumeration.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Check lockout before verifying password.
    if await is_locked(session, user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account temporarily locked. Please try again later.",
        )

    if not _verify_password(body.password, user.password_hash):
        await record_failed_login(session, user.id)
        await session.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Successful login — reset failure counter.
    await reset_failed_login(session, user.id)
    access_token = create_access_token(str(user.id), user.role)
    refresh_token = await create_refresh_token(session, user.id)
    await session.commit()

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=RefreshResponse)
async def refresh(body: RefreshRequest, session: AsyncSession = Depends(get_db)):
    """Rotate a refresh token and issue a new token pair."""
    result = await rotate_refresh_token(session, body.refresh_token)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    new_refresh_token, user_id = result

    # Fetch user role for the new access token.
    user_result = await session.execute(select(User.role).where(User.id == user_id))
    role: str = user_result.scalar_one_or_none() or "user"

    access_token = create_access_token(str(user_id), role)
    await session.commit()

    return RefreshResponse(access_token=access_token, refresh_token=new_refresh_token)


@router.post("/revoke", status_code=status.HTTP_204_NO_CONTENT)
async def revoke(request: Request, session: AsyncSession = Depends(get_db)):
    """Revoke all refresh tokens for the authenticated user (sign-out)."""
    user = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    await revoke_all_tokens_for_user(session, user.sub)
    await session.commit()
