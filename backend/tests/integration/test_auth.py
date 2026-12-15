"""Integration tests: Authentication endpoints.

Covers:
  - Login with valid credentials → token pair
  - Login with wrong password → 401
  - Login with unknown email → 401
  - Lockout after 3 consecutive failures → 403
  - Refresh token rotation → new token pair, old token invalidated
  - Revoke all tokens → subsequent refresh fails
  - Unauthenticated request to protected route → 401
  - Docs endpoint requires authentication → 401 without token
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestLogin:
    async def test_valid_admin_login_returns_tokens(self, client: AsyncClient):
        resp = await client.post(
            "/v1/auth/login",
            json={"email": "admin@example.com", "password": "Test1234!"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "access_token" in body
        assert "refresh_token" in body
        assert body["token_type"] == "bearer"

    async def test_valid_user_login_returns_tokens(self, client: AsyncClient):
        resp = await client.post(
            "/v1/auth/login",
            json={"email": "user@example.com", "password": "Test1234!"},
        )
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_wrong_password_returns_401(self, client: AsyncClient):
        resp = await client.post(
            "/v1/auth/login",
            json={"email": "admin@example.com", "password": "wrongpassword"},
        )
        assert resp.status_code == 401
        assert resp.json()["detail"] == "Invalid credentials"

    async def test_unknown_email_returns_401(self, client: AsyncClient):
        resp = await client.post(
            "/v1/auth/login",
            json={"email": "nobody@example.com", "password": "Test1234!"},
        )
        assert resp.status_code == 401

    async def test_missing_fields_returns_422(self, client: AsyncClient):
        resp = await client.post("/v1/auth/login", json={"email": "admin@example.com"})
        assert resp.status_code == 422

    async def test_lockout_after_three_failures(self, client: AsyncClient):
        """Three consecutive wrong passwords → account locked → 403."""
        for _ in range(3):
            await client.post(
                "/v1/auth/login",
                json={"email": "user@example.com", "password": "WRONG"},
            )
        # 4th attempt — now locked
        resp = await client.post(
            "/v1/auth/login",
            json={"email": "user@example.com", "password": "Test1234!"},
        )
        assert resp.status_code == 403
        assert "locked" in resp.json()["detail"].lower()


@pytest.mark.asyncio
class TestTokenRefresh:
    async def test_valid_refresh_returns_new_tokens(self, client: AsyncClient):
        login = await client.post(
            "/v1/auth/login",
            json={"email": "admin@example.com", "password": "Test1234!"},
        )
        old_refresh = login.json()["refresh_token"]

        resp = await client.post(
            "/v1/auth/refresh",
            json={"refresh_token": old_refresh},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "access_token" in body
        assert "refresh_token" in body
        # New refresh token must be different (rotation)
        assert body["refresh_token"] != old_refresh

    async def test_used_refresh_token_is_invalidated(self, client: AsyncClient):
        """Old refresh token cannot be used after rotation."""
        login = await client.post(
            "/v1/auth/login",
            json={"email": "admin@example.com", "password": "Test1234!"},
        )
        old_refresh = login.json()["refresh_token"]

        # Rotate once
        await client.post("/v1/auth/refresh", json={"refresh_token": old_refresh})

        # Try to use the old token again
        resp = await client.post("/v1/auth/refresh", json={"refresh_token": old_refresh})
        assert resp.status_code == 401

    async def test_invalid_refresh_token_returns_401(self, client: AsyncClient):
        resp = await client.post(
            "/v1/auth/refresh",
            json={"refresh_token": "not-a-real-token"},
        )
        assert resp.status_code == 401


@pytest.mark.asyncio
class TestRevoke:
    async def test_revoke_invalidates_refresh_tokens(self, client: AsyncClient):
        login = await client.post(
            "/v1/auth/login",
            json={"email": "admin@example.com", "password": "Test1234!"},
        )
        access = login.json()["access_token"]
        refresh = login.json()["refresh_token"]

        # Revoke
        revoke_resp = await client.post(
            "/v1/auth/revoke",
            headers={"Authorization": f"Bearer {access}"},
        )
        assert revoke_resp.status_code == 204

        # Refresh should now fail
        resp = await client.post("/v1/auth/refresh", json={"refresh_token": refresh})
        assert resp.status_code == 401


@pytest.mark.asyncio
class TestProtectedRoutes:
    async def test_no_token_returns_401(self, client: AsyncClient):
        resp = await client.get("/v1/constructoras")
        assert resp.status_code == 401
        assert resp.json()["error"] == "AUTH_TOKEN_MISSING"

    async def test_invalid_token_returns_401(self, client: AsyncClient):
        resp = await client.get(
            "/v1/constructoras",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 401
        assert resp.json()["error"] == "AUTH_TOKEN_INVALID"

    async def test_docs_requires_auth(self, client: AsyncClient):
        resp = await client.get("/docs")
        assert resp.status_code == 401

    async def test_openapi_json_requires_auth(self, client: AsyncClient):
        resp = await client.get("/openapi.json")
        assert resp.status_code == 401
