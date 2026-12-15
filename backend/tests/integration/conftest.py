"""Integration test shared fixtures.

Uses module-scoped async fixtures (compatible with pytest-asyncio >= 0.21
and its per-module event loop).

Provides:
  - Alembic migrations applied once per module
  - Seeded test data once per module: 2 users, 5 constructoras, 30 credit answers
  - FastAPI AsyncClient with DB dependency overridden to credito_test
  - admin_token, user_token, admin_headers, user_headers
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from passlib.hash import bcrypt as bcrypt_hash
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/credito_test",
)

test_engine = create_async_engine(TEST_DB_URL, pool_pre_ping=True, echo=False)
TestSessionLocal = async_sessionmaker(
    test_engine, expire_on_commit=False, class_=AsyncSession
)

# ---------------------------------------------------------------------------
# Seed data constants
# ---------------------------------------------------------------------------
ADMIN_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
USER_ID  = uuid.UUID("00000000-0000-0000-0000-000000000002")
ADMIN_EMAIL   = "admin@example.com"
USER_EMAIL    = "user@example.com"
TEST_PASSWORD = "Test1234!"

CONSTRUCTORA_IDS = [
    uuid.UUID(f"10000000-0000-0000-0000-00000000000{i}") for i in range(1, 6)
]
CONSTRUCTORA_DATA = [
    {"id": CONSTRUCTORA_IDS[0], "name": "Inmobiliaria Sur",    "rut": "11.111.111-1", "status": "active"},
    {"id": CONSTRUCTORA_IDS[1], "name": "Constructora Norte",  "rut": "22.222.222-2", "status": "active"},
    {"id": CONSTRUCTORA_IDS[2], "name": "Edificios del Valle", "rut": "33.333.333-3", "status": "active"},
    {"id": CONSTRUCTORA_IDS[3], "name": "Proyectos Costanera", "rut": "44.444.444-4", "status": "inactive"},
    {"id": CONSTRUCTORA_IDS[4], "name": "Torres del Maipo",    "rut": "55.555.555-5", "status": "active"},
]
CREDIT_ANSWER_STATUSES = ["approved", "rejected", "pending", "conditional"]
CREDIT_ANSWER_IDS = [uuid.uuid4() for _ in range(30)]


# ---------------------------------------------------------------------------
# Sync helper: run alembic (called from sync fixture)
# ---------------------------------------------------------------------------
def _run_migrations():
    env = {**os.environ, "DATABASE_URL": TEST_DB_URL}
    root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    r = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        capture_output=True, text=True, env=env, cwd=root,
    )
    if r.returncode != 0:
        raise RuntimeError(f"Alembic failed:\n{r.stdout}\n{r.stderr}")


# ---------------------------------------------------------------------------
# Sync seed helper (called from async fixture via run_sync)
# ---------------------------------------------------------------------------
async def _seed():
    from app.utils.crypto import encrypt_pii

    pw = bcrypt_hash.hash(TEST_PASSWORD)
    async with test_engine.begin() as conn:
        for tbl in ("audit_log", "refresh_token", "credit_answer",
                    "constructora", '"user"'):
            await conn.execute(text(f"DELETE FROM {tbl}"))

        await conn.execute(text("""
            INSERT INTO "user" (id, email, password_hash, role, failed_login_count)
            VALUES (:id1,:e1,:pw,'admin',0), (:id2,:e2,:pw,'user',0)
        """), {"id1": str(ADMIN_ID), "e1": ADMIN_EMAIL,
               "id2": str(USER_ID),  "e2": USER_EMAIL, "pw": pw})

        for c in CONSTRUCTORA_DATA:
            await conn.execute(text("""
                INSERT INTO constructora (id, name, rut, status)
                VALUES (:id,:name,:rut,:status)
            """), {k: str(v) if isinstance(v, uuid.UUID) else v
                   for k, v in c.items()})

        for i, ca_id in enumerate(CREDIT_ANSWER_IDS):
            status  = CREDIT_ANSWER_STATUSES[i % 4]
            c_id    = CONSTRUCTORA_IDS[i % 5]
            name_enc = encrypt_pii(f"Nombre Apellido {i + 1}")
            rut_enc  = encrypt_pii(f"1{i:07d}-{i % 10}")
            await conn.execute(text("""
                INSERT INTO credit_answer
                  (id, constructora_id, application_id,
                   applicant_name_enc, applicant_rut_enc,
                   requested_amount, status)
                VALUES (:id,:cid,:app_id,:name_enc,:rut_enc,:amount,:status)
            """), {
                "id": str(ca_id), "cid": str(c_id),
                "app_id": f"APP-{i+1:04d}",
                "name_enc": name_enc, "rut_enc": rut_enc,
                "amount": 50_000_000 + i * 5_000_000,
                "status": status,
            })


async def _teardown():
    async with test_engine.begin() as conn:
        for tbl in ("audit_log", "refresh_token", "credit_answer",
                    "constructora", '"user"'):
            await conn.execute(text(f"DELETE FROM {tbl}"))


# ---------------------------------------------------------------------------
# module-scoped async seed fixture
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def seeded_db():
    _run_migrations()
    await _seed()
    yield
    await _teardown()


# ---------------------------------------------------------------------------
# Per-test DB session
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def db_session(seeded_db) -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


# ---------------------------------------------------------------------------
# FastAPI client
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def client(seeded_db) -> AsyncGenerator[AsyncClient, None]:
    from app.main import app
    from app.database import get_db

    async def _test_db():
        async with TestSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = _test_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Auth fixtures
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def admin_token(client) -> str:
    r = await client.post("/v1/auth/login",
                          json={"email": ADMIN_EMAIL, "password": TEST_PASSWORD})
    assert r.status_code == 200, f"Admin login failed: {r.text}"
    return r.json()["access_token"]


@pytest_asyncio.fixture
async def user_token(client) -> str:
    r = await client.post("/v1/auth/login",
                          json={"email": USER_EMAIL, "password": TEST_PASSWORD})
    assert r.status_code == 200, f"User login failed: {r.text}"
    return r.json()["access_token"]


@pytest_asyncio.fixture
async def admin_headers(admin_token) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}


@pytest_asyncio.fixture
async def user_headers(user_token) -> dict:
    return {"Authorization": f"Bearer {user_token}"}
