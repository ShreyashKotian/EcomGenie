#!/usr/bin/env bash
# Non-destructive local setup and verification helper for EcomSite (macOS / Linux).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

DO_MIGRATE=0
DO_SEED_DEMO=0
DO_VERIFY_BUILD=0
STORE_SETTINGS_FILE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --migrate) DO_MIGRATE=1; shift ;;
    --seed-demo) DO_SEED_DEMO=1; shift ;;
    --verify-build) DO_VERIFY_BUILD=1; shift ;;
    --store-settings) STORE_SETTINGS_FILE="${2:-}"; shift 2 ;;
    *)
      echo "Unknown option: $1" >&2
      echo "Usage: bash scripts/setup.sh [--migrate] [--seed-demo] [--verify-build] [--store-settings path.json]" >&2
      exit 1
      ;;
  esac
done

echo "==> EcomSite Starter Kit Setup (macOS / Linux)"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "Error: python3 (3.12+) is required on PATH." >&2
  exit 1
fi
if ! command -v node >/dev/null 2>&1; then
  echo "Error: Node.js (20+) is required on PATH." >&2
  exit 1
fi

echo "    Detected $($PYTHON_BIN --version) and Node $(node -v)"

if [[ ! -x ".venv/bin/python" ]]; then
  echo "==> Creating Python virtual environment (.venv)..."
  "$PYTHON_BIN" -m venv .venv
fi
VENV_PY="$REPO_ROOT/.venv/bin/python"

if [[ ! -f "backend/.env" ]]; then
  cp backend/.env.example backend/.env
  GEN_SECRET="$("$VENV_PY" -c 'import secrets; print(secrets.token_urlsafe(50))')"
  GEN_ADMIN="ops-portal-$("$VENV_PY" -c 'import secrets; print(secrets.token_hex(4))')/"
  "$VENV_PY" - "$GEN_SECRET" "$GEN_ADMIN" <<'PY'
import pathlib, re, sys
p = pathlib.Path("backend/.env")
text = p.read_text(encoding="utf-8")
text = re.sub(r"^DEBUG=.*$", "DEBUG=True", text, flags=re.M)
text = re.sub(r"^SECRET_KEY=.*$", f"SECRET_KEY={sys.argv[1]}", text, flags=re.M)
text = re.sub(r"^ADMIN_URL=.*$", f"ADMIN_URL={sys.argv[2]}", text, flags=re.M)
p.write_text(text, encoding="utf-8")
PY
  echo "==> Created backend/.env with fresh local SECRET_KEY and ADMIN_URL ($GEN_ADMIN)."
  echo "    ACTION NEEDED: Set your PostgreSQL DATABASE_URL in backend/.env before running --migrate."
else
  echo "    Preserved existing backend/.env (not overwritten)."
fi

if [[ ! -f "frontend/.env" ]]; then
  cp frontend/.env.example frontend/.env
  echo "==> Created frontend/.env from frontend/.env.example."
else
  echo "    Preserved existing frontend/.env (not overwritten)."
fi

echo "==> Installing Python dependencies..."
"$VENV_PY" -m pip install --upgrade pip
"$VENV_PY" -m pip install -r backend/requirements.txt

echo "==> Installing Frontend dependencies..."
(
  cd frontend
  if [[ -f "package-lock.json" ]]; then
    npm ci
  else
    npm install
  fi
)

if [[ "$DO_MIGRATE" -eq 1 ]]; then
  echo "==> Running Django system check and PostgreSQL migrations..."
  "$VENV_PY" backend/manage.py check
  "$VENV_PY" backend/manage.py migrate
fi

if [[ -n "$STORE_SETTINGS_FILE" ]]; then
  echo "==> Applying StoreSettings JSON ($STORE_SETTINGS_FILE)..."
  "$VENV_PY" backend/manage.py apply_store_settings --file "$STORE_SETTINGS_FILE"
fi

if [[ "$DO_SEED_DEMO" -eq 1 ]]; then
  echo "==> Seeding demo catalog..."
  "$VENV_PY" backend/manage.py seed_catalog
fi

if [[ "$DO_VERIFY_BUILD" -eq 1 ]]; then
  echo "==> Verifying Frontend TypeScript, Vitest, and production build..."
  (
    cd frontend
    npm run typecheck
    npm test
    npm run build
  )
fi

echo "==> Setup complete!"
echo "    Start Backend : ./.venv/bin/python backend/manage.py runserver localhost:8000"
echo "    Start Frontend: cd frontend && npm run dev"
