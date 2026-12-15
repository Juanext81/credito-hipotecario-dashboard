# Integration Tests

Full integration test suite with seeded test data. Runs against a **separate**
`credito_test` database — your production data is never touched.

## Prerequisites

- PostgreSQL running on `localhost:5432`
- Redis running on `localhost:6379`
- Python venv activated: `source .venv/bin/activate`

## Quick start

```bash
cd /Users/camilorojas/DAS/backend

# One-liner: set env vars and run all integration tests
./run_integration_tests.sh
```

## Manual run

```bash
export TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/credito_test
export DATABASE_URL=$TEST_DATABASE_URL
export JWT_PRIVATE_KEY="$(cat /tmp/jwt_private.pem)"
export JWT_PUBLIC_KEY="$(cat /tmp/jwt_public.pem)"
export PII_ENCRYPTION_KEY=5decb96b6d3f3c74f355d108ae0adaa8
export REDIS_URL=redis://localhost:6379/1

python3 -m pytest tests/integration/ -v --tb=short
```

## What it tests

| File | Coverage |
|---|---|
| `test_auth.py` | Login, lockout, token refresh, revoke, auth protection |
| `test_constructoras.py` | List/search/filter, CRUD, RBAC, duplicate RUT, audit log |
| `test_credit_answers.py` | List/filter, PII masking, pagination completeness, status update, CSV export, batch import |
| `test_audit_log.py` | Audit entries written on mutations, immutability (no delete/update endpoints) |
| `test_health_and_security.py` | Health check shape, deprecation headers, RBAC matrix, XSS sanitization |
| `test_pii.py` | PII encrypted in DB, never raw in API responses or CSV |

## Seed data

The fixtures create:
- 2 users: `admin@example.com` / `Test1234!` (admin), `user@example.com` / `Test1234!` (user)
- 5 constructoras (4 active, 1 inactive)
- 30 credit answers spread across all statuses

All data is wiped at the end of the test session.
