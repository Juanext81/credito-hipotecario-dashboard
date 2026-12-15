#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Run the full integration test suite against a local test database.
# Never touches your production data.
#
# Usage:
#   cd /Users/camilorojas/DAS/backend
#   ./run_integration_tests.sh
#
# Optionally override defaults:
#   PG_HOST=localhost PG_PORT=5432 ./run_integration_tests.sh
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

PG_HOST="${PG_HOST:-localhost}"
PG_PORT="${PG_PORT:-5432}"
PG_USER="${PG_USER:-postgres}"
PG_PASS="${PG_PASS:-postgres}"
REDIS_HOST="${REDIS_HOST:-localhost}"
REDIS_PORT="${REDIS_PORT:-6379}"

# Use DB index 1 for tests (keeps test data separate from app data at index 0)
export TEST_DATABASE_URL="postgresql+psycopg://${PG_USER}:${PG_PASS}@${PG_HOST}:${PG_PORT}/credito_test"
export DATABASE_URL="$TEST_DATABASE_URL"
export REDIS_URL="redis://${REDIS_HOST}:${REDIS_PORT}/1"

# JWT keys — reuse generated keys if they exist, otherwise generate new ones
if [ ! -f /tmp/jwt_private.pem ]; then
  echo "🔑 Generating JWT RSA key pair..."
  openssl genrsa -out /tmp/jwt_private.pem 2048 2>/dev/null
  openssl rsa -in /tmp/jwt_private.pem -pubout -out /tmp/jwt_public.pem 2>/dev/null
  echo "   Keys saved to /tmp/jwt_private.pem and /tmp/jwt_public.pem"
fi

export JWT_PRIVATE_KEY="$(cat /tmp/jwt_private.pem)"
export JWT_PUBLIC_KEY="$(cat /tmp/jwt_public.pem)"
export PII_ENCRYPTION_KEY="${PII_ENCRYPTION_KEY:-5decb96b6d3f3c74f355d108ae0adaa8}"
export ENVIRONMENT=test

# Activate venv if not already active
if [ -z "${VIRTUAL_ENV:-}" ] && [ -f .venv/bin/activate ]; then
  source .venv/bin/activate
fi

# Check dependencies are installed
if ! python3 -c "import fastapi" 2>/dev/null; then
  echo "📦 Installing backend dependencies..."
  pip install -q -e ".[dev]"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "  Crédito Hipotecario — Integration Tests"
echo "════════════════════════════════════════════════════════════"
echo "  DB:    $TEST_DATABASE_URL"
echo "  Redis: $REDIS_URL"
echo ""

# Run unit tests first (fast, no DB needed)
echo "▶ Unit tests..."
python3 -m pytest tests/test_masking.py tests/test_crypto.py tests/test_tokens.py tests/test_anomaly_detection.py -v --tb=short -q

echo ""
echo "▶ Integration tests (requires Postgres + Redis)..."
python3 -m pytest tests/integration/ -v --tb=short "$@"

echo ""
echo "✅ All tests complete."
