# Crédito Hipotecario Dashboard

Full-stack mortgage credit management system.

## Monorepo Structure

```
.
├── frontend/          # Next.js 14 (TypeScript, Tailwind CSS)
├── backend/           # FastAPI (Python 3.12)
├── docker-compose.yml # All services: postgres, redis, celery-worker, api, frontend
├── .env.example       # Required environment variables — copy to .env and fill in
└── README.md
```

## Quick Start

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env — fill in JWT keys, PII encryption key, LLM API key, Sentry DSN
```

### 2. Start all services

```bash
docker compose up --build
```

| Service        | URL                     |
|----------------|-------------------------|
| Frontend       | http://localhost:3000   |
| API            | http://localhost:8000   |
| API docs       | http://localhost:8000/docs (authenticated) |
| PostgreSQL     | localhost:5432          |
| Redis          | localhost:6379          |

### 3. Run database migrations

```bash
docker compose exec api alembic upgrade head
```

## Development

### Backend (Python 3.12)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

### Frontend (Node.js ≥ 20)

```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

See [`.env.example`](.env.example) for the full list of required variables with descriptions.

| Variable           | Purpose                                          |
|--------------------|--------------------------------------------------|
| `DATABASE_URL`     | PostgreSQL connection string                     |
| `REDIS_URL`        | Redis connection string                          |
| `JWT_PRIVATE_KEY`  | RS256 private key for token signing              |
| `JWT_PUBLIC_KEY`   | RS256 public key for token verification          |
| `PII_ENCRYPTION_KEY` | AES-256 key for encrypting applicant PII       |
| `LLM_API_KEY`      | API key for the LLM provider (OpenAI, etc.)      |
| `LLM_PROVIDER`     | LLM provider identifier (`openai`, `azure_openai`) |
| `SENTRY_DSN`       | Sentry project DSN for error tracking            |
