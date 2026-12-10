# CLAUDE.md — Claude Code Instructions for EcomSite AI-Ready Starter Kit

This repository is a production-hardened, customizable **Django 5.2 + React 19 + PostgreSQL + `django-unfold` (2FA Admin)** e-commerce starter kit designed for AI-assisted business customization.

---

## Mandatory First Action for Store Setup or Customization

If the user wants to use this repository to build, rebrand, configure, or deploy an e-commerce store:

1. **Do NOT install dependencies or modify source code yet.**
2. Read [`docs/ai/ONBOARDING.md`](docs/ai/ONBOARDING.md) and offer the three onboarding modes (**Quick Start**, **Guided Customization**, **Advanced Customization**).
3. Conduct the interactive business & technical interview in [`docs/ai/QUESTIONNAIRE.md`](docs/ai/QUESTIONNAIRE.md) in small groups (`4–7` questions per turn)—covering Business Info, Branding, About Us, Contact Us, Social/Footer links, Database, Exact Hosting Plan & Budget, Payments, Features, and Admin Panel needs.
4. Validate compatibility honestly via [`docs/ai/COMPATIBILITY_MATRIX.md`](docs/ai/COMPATIBILITY_MATRIX.md), present a customized implementation plan ([`docs/ai/EXECUTION_WORKFLOW.md`](docs/ai/EXECUTION_WORKFLOW.md)), and **obtain explicit user approval** before modifying code or running migrations.
5. Apply business branding, About Us, Contact Us, social URLs, and policies through the centralized `StoreSettings` singleton (`python backend/manage.py apply_store_settings --file ...` and `frontend/src/lib/defaultSiteConfig.ts`) per [`docs/ai/CUSTOMIZATION_RULES.md`](docs/ai/CUSTOMIZATION_RULES.md). Never invent business history, founder details, metrics, or social handles.

---

## Architecture & Key Paths

- `CONTRACTS.md` — Canonical REST API routes (`/api/auth/*`, `/api/products/*`, `/api/cart/*`, `/api/coupons/validate/`, `/api/checkout/`, `/api/orders/*`, `/api/payments/webhook/*`, `/api/site-config/`, `/api/contact/`, `/api/csp-reports/`), DTOs, and DB constraints.
- `backend/` — Django 5.2 LTS (`config/` + `apps/{core,accounts,catalog,orders,payments}/`):
  - `apps/core/models.py` — `StoreSettings` singleton (`get_solo()`) & `ContactInquiry`.
  - `apps/orders/services.py` — 3-phase atomic checkout (`select_for_update(of=('self',))` inside Phase A; Razorpay HTTP call outside DB locks in Phase B; compensating rollback on gateway failure).
  - `config/admin.py` — `EnforceOTPAdminSite(AdminSiteOTPRequired, UnfoldAdminSite)` mounted at secret `os.environ["ADMIN_URL"]`.
- `frontend/` — React 19 + TypeScript + Vite 6 (`src/{components,pages,hooks,stores,lib,types,styles}/`):
  - `src/lib/api.ts` — Axios client + single-flight `refreshAccessToken()` promise mutex (`HttpOnly` cookie + `X-CSRFToken`).
  - `src/hooks/useSiteConfig.ts` & `src/lib/defaultSiteConfig.ts` — Centralized business settings hook & fallback.
  - `src/pages/{HomePage,CatalogPage,ProductDetailPage,CartPage,CheckoutPage,OrdersPage,OrderDetailPage,AuthPage,AboutPage,ContactPage,PolicyPage}.tsx`.

---

## Development, Build & Verification Commands

- **Automated Bootstrap (Non-Destructive):**
  - macOS / Linux: `bash scripts/setup.sh`
  - Windows PowerShell: `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1`
- **Backend Commands** *(On Windows with Smart App Control, always invoke via `.\.venv\Scripts\python.exe -m ...` rather than `.exe` shims)*:
  - Check & Migrate (PostgreSQL required): `python backend/manage.py check && python backend/manage.py migrate`
  - Seed Demo Catalog (38 products, 94 variants): `python backend/manage.py seed_catalog`
  - Export / Apply Business Settings JSON: `python backend/manage.py apply_store_settings --file store_settings.json`
  - Run Backend Tests: `cd backend && python -m pytest`
  - Run Production Security Audit: `DEBUG=False python backend/manage.py check --deploy --fail-level WARNING && python -m pip_audit`
- **Frontend Commands** (inside `frontend/`):
  - Typecheck: `npm run typecheck`
  - Unit/Integration Tests: `npm test`
  - Production Bundle: `npm run build`

---

## Non-Negotiable Guardrails

- **PostgreSQL Only:** Never re-enable SQLite; checkout concurrency relies on PostgreSQL row-level locks and conditional constraints.
- **Zero Secrets in Chat or Git:** Never ask users to paste secret keys in chat; keep secrets strictly in gitignored `backend/.env`. Never expose secrets in `VITE_*` variables.
- **Security Invariants:** Preserve 10m in-memory access JWTs (never `localStorage`), `csrf_protect` + exact `Origin` check on cookie endpoints, `EnforceOTPAdminSite` TOTP 2FA on Admin, raw-body webhook HMAC verification, and DOMPurify / strict URL scheme validation (`https:` only for external links).
- **Explicit Approval Required:** Ask user approval before schema changes, license changes, destructive DB operations, GitHub pushes, or production deployments.
