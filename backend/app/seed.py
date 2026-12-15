"""
Seed script — Crédito Hipotecario Dashboard
============================================
Crea un entorno de prueba reproducible con:
  - 2 usuarios (1 admin + 1 user)
  - 8 constructoras (6 activas, 2 inactivas)
  - ~120 respuestas de crédito distribuidas entre constructoras y estados
  - Entradas en audit_log para las operaciones del seed

Uso:
    cd backend
    python -m app.seed                  # carga datos (idempotente)
    python -m app.seed --reset          # elimina todos los datos antes de sembrar
    python -m app.seed --reset --quiet  # sin output de progreso

Requisitos:
    - DATABASE_URL y PII_ENCRYPTION_KEY deben estar en el entorno (o en .env en la raíz del repo).
    - La base de datos debe tener las migraciones aplicadas (alembic upgrade head).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

# ── Load .env from repo root if present ─────────────────────────────────────
_repo_root = Path(__file__).resolve().parents[2]
_env_file = _repo_root / ".env"
if _env_file.exists():
    for line in _env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

# ── Imports that need env vars ───────────────────────────────────────────────
from passlib.context import CryptContext
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.audit_log import AuditLog
from app.models.constructora import Constructora
from app.models.credit_answer import CreditAnswer
from app.models.refresh_token import RefreshToken  # noqa: F401
from app.models.user import User
from app.utils.crypto import encrypt_pii

# ── Password hashing ─────────────────────────────────────────────────────────
_pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Seed data ────────────────────────────────────────────────────────────────

USERS = [
    {
        "email": "admin@creditohipotecario.cl",
        "password": "Admin1234!",
        "role": "admin",
    },
    {
        "email": "analista@creditohipotecario.cl",
        "password": "Analista1234!",
        "role": "user",
    },
]

CONSTRUCTORAS = [
    {"name": "Constructora Las Condes S.A.",        "rut": "76.123.456-7", "status": "active"},
    {"name": "Inmobiliaria Arauco Ltda.",            "rut": "77.234.567-8", "status": "active"},
    {"name": "Edificaciones Pacífico S.p.A.",        "rut": "78.345.678-9", "status": "active"},
    {"name": "Grupo Constructor Andino S.A.",        "rut": "79.456.789-0", "status": "active"},
    {"name": "Viviendas del Sur Ltda.",              "rut": "80.567.890-1", "status": "active"},
    {"name": "Proyectos Costanera S.A.",             "rut": "81.678.901-2", "status": "active"},
    {"name": "Constructora Norte Grande (inactiva)", "rut": "82.789.012-3", "status": "inactive"},
    {"name": "Inmobiliaria Central (inactiva)",      "rut": "83.890.123-4", "status": "inactive"},
]

# Realistic Chilean first + last names
_FIRST_NAMES = [
    "Alejandro", "Valentina", "Sebastián", "Camila", "Matías",
    "Javiera", "Nicolás", "Francisca", "Felipe", "Daniela",
    "Tomás", "Isidora", "Ignacio", "Catalina", "Rodrigo",
    "Fernanda", "Diego", "Sofía", "Andrés", "Constanza",
    "Martín", "Antonia", "Cristóbal", "Carla", "Vicente",
]
_LAST_NAMES = [
    "González", "Muñoz", "Rojas", "Díaz", "Pérez",
    "Soto", "Contreras", "Silva", "Martínez", "Sepúlveda",
    "Morales", "Torres", "Flores", "Miranda", "Espinoza",
    "Castillo", "Fuentes", "Gutiérrez", "Ramírez", "Fernández",
]

# Weights: active constructoras get more records; inactive get fewer
_CONSTRUCTORA_WEIGHT = {
    0: 20, 1: 18, 2: 16, 3: 15, 4: 14, 5: 12, 6: 5, 7: 5,
}

# Status distribution per constructora (index) — creates intentional anomalies
_STATUS_WEIGHTS: dict[int, dict[str, int]] = {
    0: {"approved": 70, "rejected": 10, "pending": 15, "conditional": 5},   # high approval (anomaly)
    1: {"approved": 45, "rejected": 25, "pending": 20, "conditional": 10},
    2: {"approved": 40, "rejected": 30, "pending": 20, "conditional": 10},
    3: {"approved": 35, "rejected": 35, "pending": 20, "conditional": 10},
    4: {"approved": 50, "rejected": 15, "pending": 25, "conditional": 10},
    5: {"approved": 5,  "rejected": 70, "pending": 20, "conditional": 5},   # high rejection (anomaly)
    6: {"approved": 40, "rejected": 30, "pending": 20, "conditional": 10},
    7: {"approved": 35, "rejected": 35, "pending": 20, "conditional": 10},
}


def _random_rut() -> str:
    """Generate a plausible (not necessarily valid checksum) RUT string."""
    n = random.randint(5_000_000, 25_000_000)
    return f"{n:,}".replace(",", ".") + f"-{random.choice('0123456789K')}"


def _random_amount() -> Decimal:
    base = random.choice([1_500, 2_000, 2_500, 3_000, 3_500, 4_000, 5_000, 6_000, 8_000, 10_000])
    return Decimal(base * 1000)


def _random_date(days_back: int = 365) -> datetime:
    offset = random.randint(0, days_back)
    return datetime.now(timezone.utc) - timedelta(days=offset)


def _pick_status(constructora_index: int) -> str:
    w = _STATUS_WEIGHTS[constructora_index]
    statuses = list(w.keys())
    weights = list(w.values())
    return random.choices(statuses, weights=weights, k=1)[0]


# ── Core seed logic ──────────────────────────────────────────────────────────

async def _reset(session: AsyncSession, quiet: bool) -> None:
    if not quiet:
        print("⚠️  Eliminando datos existentes...")
    for table in ("audit_log", "credit_answer", "constructora", '"user"', "refresh_token"):
        await session.execute(text(f"DELETE FROM {table}"))
    await session.commit()
    if not quiet:
        print("   ✓ Tablas vaciadas")


async def _seed_users(session: AsyncSession, quiet: bool) -> dict[str, User]:
    created: dict[str, User] = {}
    for u in USERS:
        result = await session.execute(
            text('SELECT id FROM "user" WHERE email = :email'), {"email": u["email"]}
        )
        row = result.fetchone()
        if row:
            if not quiet:
                print(f"   → Usuario ya existe: {u['email']}")
            user_obj = await session.get(User, row[0])
            created[u["role"]] = user_obj
            continue
        user_obj = User(
            id=uuid.uuid4(),
            email=u["email"],
            password_hash=_pwd_ctx.hash(u["password"]).encode(),
            role=u["role"],
        )
        session.add(user_obj)
        created[u["role"]] = user_obj
        if not quiet:
            print(f"   ✓ Usuario creado: {u['email']}  ({u['role']})  pwd: {u['password']}")
    await session.flush()
    return created


async def _seed_constructoras(
    session: AsyncSession, admin_id: uuid.UUID, quiet: bool
) -> list[Constructora]:
    constructora_objs: list[Constructora] = []
    for c in CONSTRUCTORAS:
        result = await session.execute(
            text("SELECT id FROM constructora WHERE rut = :rut"), {"rut": c["rut"]}
        )
        row = result.fetchone()
        if row:
            if not quiet:
                print(f"   → Constructora ya existe: {c['name']}")
            obj = await session.get(Constructora, row[0])
            constructora_objs.append(obj)
            continue
        now = datetime.now(timezone.utc)
        obj = Constructora(
            id=uuid.uuid4(),
            name=c["name"],
            rut=c["rut"],
            status=c["status"],
            last_activity_at=now - timedelta(days=random.randint(0, 90)),
            created_at=now - timedelta(days=random.randint(90, 365)),
            updated_at=now,
        )
        session.add(obj)
        # Audit log entry for creation
        session.add(AuditLog(
            id=uuid.uuid4(),
            actor_id=admin_id,
            actor_role="admin",
            action="create",
            resource_type="constructora",
            resource_id=obj.id,
            before_state=None,
            after_state={"name": obj.name, "rut": obj.rut, "status": obj.status},
            created_at=obj.created_at,
        ))
        constructora_objs.append(obj)
        if not quiet:
            status_icon = "✓" if c["status"] == "active" else "○"
            print(f"   {status_icon} Constructora: {c['name']}  [{c['status']}]")
    await session.flush()
    return constructora_objs


async def _seed_credit_answers(
    session: AsyncSession,
    constructoras: list[Constructora],
    admin_id: uuid.UUID,
    quiet: bool,
) -> int:
    total = 0
    for idx, constructora in enumerate(constructoras):
        count = _CONSTRUCTORA_WEIGHT.get(idx, 10)
        for i in range(count):
            first = random.choice(_FIRST_NAMES)
            last = random.choice(_LAST_NAMES)
            full_name = f"{first} {last}"
            rut = _random_rut()
            status = _pick_status(idx)
            created_at = _random_date(365)

            ca = CreditAnswer(
                id=uuid.uuid4(),
                constructora_id=constructora.id,
                application_id=f"SOL-{random.randint(10000, 99999)}",
                applicant_name_enc=encrypt_pii(full_name),
                applicant_rut_enc=encrypt_pii(rut),
                requested_amount=_random_amount(),
                status=status,
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(ca)
            total += 1

        if not quiet:
            print(f"   ✓ {count:3d} respuestas → {constructora.name[:45]}")

    await session.flush()
    return total


async def run_seed(reset: bool = False, quiet: bool = False) -> None:
    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url:
        print("ERROR: DATABASE_URL no está configurada.", file=sys.stderr)
        sys.exit(1)

    # Normalise scheme for async psycopg3
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif db_url.startswith("postgresql://") and "+psycopg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)

    # For seed we want synchronous-style host (localhost, not Docker alias)
    # Allow override via SEED_DATABASE_URL
    seed_url = os.environ.get("SEED_DATABASE_URL", db_url)

    engine = create_async_engine(seed_url, pool_pre_ping=True)
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    if not quiet:
        print("\n🌱  Crédito Hipotecario Dashboard — Seed")
        print("=" * 50)

    async with SessionLocal() as session:
        async with session.begin():
            if reset:
                await _reset(session, quiet)

            if not quiet:
                print("\n👤  Usuarios:")
            users = await _seed_users(session, quiet)

            admin = users.get("admin")
            if not admin:
                print("ERROR: no se pudo obtener el usuario admin.", file=sys.stderr)
                sys.exit(1)

            if not quiet:
                print("\n🏗️   Constructoras:")
            constructoras = await _seed_constructoras(session, admin.id, quiet)

            if not quiet:
                print("\n📋  Respuestas de crédito:")
            total_ca = await _seed_credit_answers(session, constructoras, admin.id, quiet)

    await engine.dispose()

    if not quiet:
        print("\n" + "=" * 50)
        print(f"✅  Seed completado")
        print(f"   Usuarios:              {len(USERS)}")
        print(f"   Constructoras:         {len(CONSTRUCTORAS)} ({sum(1 for c in CONSTRUCTORAS if c['status']=='active')} activas)")
        print(f"   Respuestas de crédito: {total_ca}")
        print()
        print("🔑  Credenciales de acceso:")
        for u in USERS:
            print(f"   {u['role']:6s}  {u['email']}  /  {u['password']}")
        print()
        print("⚠️   Constructoras con anomalías intencionadas:")
        print("   • Constructora Las Condes S.A.  → tasa de aprobación ~70% (alta)")
        print("   • Proyectos Costanera S.A.      → tasa de rechazo ~70%  (alta)")
        print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed script — Crédito Hipotecario Dashboard")
    parser.add_argument(
        "--reset", action="store_true",
        help="Elimina todos los datos existentes antes de sembrar"
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="Suprime el output de progreso"
    )
    args = parser.parse_args()
    asyncio.run(run_seed(reset=args.reset, quiet=args.quiet))
