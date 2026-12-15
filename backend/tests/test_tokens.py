"""Unit tests for JWT token issuance and verification.

Property 1: Token Lifetime Bound
Requirements: 1.1
"""

import os
from datetime import datetime, timezone

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization


def _generate_rsa_keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return private_pem, public_pem


@pytest.fixture(autouse=True)
def set_jwt_keys():
    priv, pub = _generate_rsa_keypair()
    os.environ["JWT_PRIVATE_KEY"] = priv
    os.environ["JWT_PUBLIC_KEY"] = pub
    yield
    del os.environ["JWT_PRIVATE_KEY"]
    del os.environ["JWT_PUBLIC_KEY"]


def test_token_lifetime_is_8_hours():
    from app.auth.tokens import create_access_token, decode_access_token, ACCESS_TOKEN_EXPIRE_HOURS
    token = create_access_token("user-uuid-123", "user")
    payload = decode_access_token(token)
    duration = payload.exp - payload.iat
    assert abs(duration.total_seconds() - ACCESS_TOKEN_EXPIRE_HOURS * 3600) < 5


def test_token_contains_correct_claims():
    from app.auth.tokens import create_access_token, decode_access_token
    token = create_access_token("user-uuid-456", "admin")
    payload = decode_access_token(token)
    assert payload.sub == "user-uuid-456"
    assert payload.role == "admin"


def test_invalid_token_raises():
    from jose import JWTError
    from app.auth.tokens import decode_access_token
    with pytest.raises(JWTError):
        decode_access_token("not.a.valid.token")
