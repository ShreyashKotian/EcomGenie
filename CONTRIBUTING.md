# Contributing to EcomSite Starter Kit

Thank you for contributing to the **EcomSite AI-Ready E-commerce Starter Kit**.

## Core Contribution Principles

1. **Preserve Working Invariants:**
   - **PostgreSQL Only:** Do not add SQLite fallbacks; atomic checkout relies on PostgreSQL `select_for_update(of=('self',))` row-level locks and partial `UniqueConstraint` rules.
   - **Financial Precision:** Use `DecimalField(max_digits=10, decimal_places=2)` for catalog/order totals and `BigIntegerField` minor units (`Payment.amount_minor`)—never floating-point arithmetic.
   - **Security First:** Keep access JWTs (`10m`) strictly in JS memory, `HttpOnly; SameSite=Lax` rotating refresh cookies guarded by `csrf_protect` + exact `Origin` verification, TOTP 2FA on Django Admin (`EnforceOTPAdminSite`), raw-body HMAC webhook verification, and DOMPurify / `https:` URL validation on the frontend.
   - **Honest AI Documentation:** Update [`docs/ai/COMPATIBILITY_MATRIX.md`](docs/ai/COMPATIBILITY_MATRIX.md) and [`CONTRACTS.md`](CONTRACTS.md) whenever adding new integrations or endpoints. Never advertise unimplemented adapters as production-ready.

## Local Development Workflow

1. Fork and clone the repository.
2. Run the non-destructive bootstrap script:
   - **macOS / Linux:** `bash scripts/setup.sh`
   - **Windows PowerShell:** `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1`
3. Configure a dedicated PostgreSQL `dev` database in `backend/.env`, then run migrations:
   - `python backend/manage.py migrate`
4. Create a feature branch (`git checkout -b feat/your-feature`).

## Required Pre-PR Quality Gates

Every pull request must pass all backend, frontend, and supply-chain checks (matching [`.github/workflows/ci.yml`](.github/workflows/ci.yml)):

```bash
# Backend checks (on Windows, use .\.venv\Scripts\python.exe)
python backend/manage.py check
python backend/manage.py makemigrations --check --dry-run
DEBUG=False python backend/manage.py check --deploy --fail-level WARNING
cd backend && python -m pytest
python -m pip_audit

# Frontend checks
cd frontend
npm run typecheck
npm test
npm run build
npm audit --audit-level=high --omit=dev
```

## Commit Style
Use Conventional Commits (`feat(orders): ...`, `fix(security): ...`, `docs(admin): ...`) and ensure zero `.env` files, real API credentials, or personal customer PII are included in code or screenshots.
