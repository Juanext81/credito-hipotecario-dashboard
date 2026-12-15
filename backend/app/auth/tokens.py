"""RS256 JWT issuance and verification.

Provides two public functions:

  create_access_token(user_id, role) -> str
      Signs a JWT with the RS256 private key.  Expiry is 8 hours from now.

  decode_access_token(token) -> TokenPayload
      Verifies the JWT signature using the RS256 public key and returns the
      decoded payload as a typed dataclass.

Both keys are loaded from environment variables at module import time:
  JWT_PRIVATE_KEY  — PEM-encoded RSA private key (for signing)
  JWT_PUBLIC_KEY   — PEM-encoded RSA public key  (for verification)

Requirements: 1.1
Property 1: Token Lifetime Bound
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import ExpiredSignatureError, JWTError, jwt

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ALGORITHM = "RS256"
ACCESS_TOKEN_EXPIRE_HOURS = 8
_ISSUER = "credito-hipotecario-api"


# ---------------------------------------------------------------------------
# Key loading
# ---------------------------------------------------------------------------

def _load_key(env_var: str) -> str:
    value = os.environ.get(env_var, "")
    if not value:
        raise RuntimeError(
            f"{env_var} environment variable is not set. "
            "JWT operations are unavailable."
        )
    return value


# ---------------------------------------------------------------------------
# Payload schema
# ---------------------------------------------------------------------------

@dataclass
class TokenPayload:
    sub: str           # user UUID
    role: str          # "user" | "admin"
    exp: datetime
    iat: datetime
    iss: str


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_access_token(user_id: str, role: str) -> str:
    """Issue a signed RS256 JWT for *user_id* with the given *role*.

    The token expires exactly 8 hours after issuance (Requirement 1.1,
    Property 1: Token Lifetime Bound).

    Args:
        user_id: UUID string identifying the authenticated user.
        role: One of ``"user"`` or ``"admin"``.

    Returns:
        Encoded JWT string.

    Raises:
        RuntimeError: when JWT_PRIVATE_KEY is not set.
    """
    private_key = _load_key("JWT_PRIVATE_KEY")
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)

    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": expire,
        "iss": _ISSUER,
    }

    return jwt.encode(payload, private_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> TokenPayload:
    """Verify *token* and return its decoded payload.

    Args:
        token: Encoded JWT string from an Authorization header.

    Returns:
        :class:`TokenPayload` with sub, role, exp, iat, iss.

    Raises:
        jose.ExpiredSignatureError: when the token has expired.
        jose.JWTError: on any other verification failure (bad signature,
            malformed token, wrong algorithm, wrong issuer).
        RuntimeError: when JWT_PUBLIC_KEY is not set.
    """
    public_key = _load_key("JWT_PUBLIC_KEY")

    claims = jwt.decode(
        token,
        public_key,
        algorithms=[ALGORITHM],
        issuer=_ISSUER,
        options={"verify_exp": True},
    )

    return TokenPayload(
        sub=claims["sub"],
        role=claims.get("role", "user"),
        exp=datetime.fromtimestamp(claims["exp"], tz=timezone.utc),
        iat=datetime.fromtimestamp(claims["iat"], tz=timezone.utc),
        iss=claims["iss"],
    )


__all__ = [
    "ALGORITHM",
    "ACCESS_TOKEN_EXPIRE_HOURS",
    "TokenPayload",
    "create_access_token",
    "decode_access_token",
]
