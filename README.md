# Credito Hipotecario Dashboard

Full-stack mortgage credit management system for Chilean banking operations. Manages credit answers across multiple *constructoras* with an embedded AI agent.

**Stack:** Next.js 14 Â· FastAPI Â· PostgreSQL 16 Â· Redis Â· Celery Â· LangChain

---

## Features

- Dashboard: summary panel with status breakdowns and 7-day sparklines
- Constructora management: CRUD with audit trail, deactivation, RUT deduplication
- Credit Answer management: filtering, masked PII display, role-scoped status changes, CSV export
- AI Agent: natural-language queries, top-5 rankings, anomaly detection (2?)
- Security: JWT RS256, RBAC, AES-256 PII encryption, append-only audit log, 15-min idle timeout
- API: RESTful /v1/ endpoints, OpenAPI 3.0 docs, rate limiting, batch import

---

## Project Structure

```
.
â”Œâ”€ frontend/                   Next.js 14 -- TypeScript, Tailwind CSS
â”‚   â”Œâ”€ src/app/                App Router pages
â”‚   â”Œâ”€ src/components/ui/      Button, Badge, Card, Input, Modal, Table, Spinner, Toast
â”‚   â”Œâ’€ src/components/layout/  Sidebar, Header, PageWrapper
â”‚   â””"”€ src/providers/          AuthProvider (JWT in-memory + HttpOnly refresh cookie)
â”œâ”€ backend/                    FastAPI -- Python 3.12
   â”Œâ’€ app/routers/            auth, constructoras, credit_answers, ai, batch_import, health
   â”Œâ’€ app/models/             SQLAlchemy ORM
   iapp/services/          Business logic
   iapp/agent/             LangChain tools + LangGraph agent
   iapp/worker/            Celery tasks
   iapp/utils/             AES-256 crypto, PII masking
   iapp/seed.py            Reproducible test data
   ialembic/               Migrations
â”œâ”€ scripts/
   â””"”€ provision_aws_demo.py   Create RDS on AWS + migrate + seed
```

---

## Quick Start -- Local (no Docker)

```bash
brew install postgresql@16 redis
brew services start postgresql@16
brew services start redis
export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"
createdb credito_hipotecario
```

```bash
# Backend
cd backend && source .venv/bin/activate
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend && npm install && npm run dev
```

---

## Demo on AWS RDS

Provision a db.t3.micro PostgreSQL 16 instance, run migrations, and seed data:

```bash
pip install boto3 && aws configure
python scripts/provision_aws_demo.py --region us-east-1
python scripts/provision_aws_demo.py --seed-only --reset
python scripts/provision_aws_demo.py --destroy
```

The script auto-detects your public IP and updates .env with the new DATABASE_URL.

---

## Test Data

`python -m app.seed` (add `--reset` to wipe first)

| Resource       | Count | Notes                     |
|----------------|-------|----------------------------|
| Users          | 2     | admin + analyst           |
| Constructoras  | 8     | 6 active, 2 inactive      |
| Credit answers | ~120  | distributed across status|es |

Login credentials: admin@creditohipotecario.cl / Admin1234!

---

## Environment Variables

| Variable           | Purpose                                   |
|--------------------|-------------------------------------------|
| DATABASE_URL       | PostgreSQL connection string (psycopg3)   |
| REDIS_URL          | Redis connection string                   |
| JWT_PRIVATE_KEY    | RS256 private key for token signing       |
| JWT_PUBLIC_KEY     | RS256 public key for token verification   |
| PII_ENCRYPTION_KEY | 32-byte hex key for AES-256 PII encryption|
| LLM_API_KEY        | API tey for OpenAI / Azure OpenAI         |
| LLM_PROVIDER       | openai or azure_openai                    |
| SENTRY_DSN         | Error tracking (optional)                 |

---

## Design System -- Color Palette

| Token             | Hex       | Usage                            |
|-------------------|-----------|----------------------------------|
| brand-primary     | #F0A500   | CTAs, active nav, approved status |
| brand-danger      | #DC2626   | Errors, rejected status          |
| brand-accent      | #0EA5E9   | AI agent, conditional, info      |
| brand-bg-base     | #0F172A   | Page background (slate-900)      |
| brand-bg-raised   | #1E293B   | Sidebar, header (slate-800)      |
| brand-bg-card     | #334155   | Cards, panels (slate-700)        |
| brand-text-base   | #F1F5F9   | Primary text (slate-100)         |
| brand-text-muted  | #94A3B8   | Secondary text (slate-400)       |

---

## API Overview

| Router        | Base path           | Description                          |
|---------------|---------------------|-------------------------------------|
| Auth          | /v1/auth            | Login, refresh, revoke              |
| Constructoras | /v1/constructoras   | CRUD + deactivation                 |
| Credit Answers| /v1/credit-answers  | List, filter, status update, CSV   |
| AI Agent      | /v1/ai              | Natural-language query, SSE progress|
| Batch Import  | /v1/import          | Bulk upload with per-record validation|
| Health        | /health             | DB, Redis, Celery health check      |

Full OpenAPI 3.0 spec at /docs (requires authentication).

---

## License

MIT
