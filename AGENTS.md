# EcomSite AI-Ready E-commerce Starter Kit — Agent Instructions (`AGENTS.md`)

## 0. AI Starter Kit Onboarding Trigger (Read First!)
If a user has cloned or shared this repository to **set up, customize, rebrand, or deploy an e-commerce store for their business**:
1. **STOP before installing packages or editing application code.**
2. Read [`docs/ai/ONBOARDING.md`](docs/ai/ONBOARDING.md) and offer **Quick Start**, **Guided Customization**, or **Advanced Customization**.
3. For Guided or Advanced customization, conduct the grouped interactive interview in [`docs/ai/QUESTIONNAIRE.md`](docs/ai/QUESTIONNAIRE.md), validate stack/hosting fit against [`docs/ai/COMPATIBILITY_MATRIX.md`](docs/ai/COMPATIBILITY_MATRIX.md), present an implementation plan, and **obtain explicit user approval** before modifying code ([`docs/ai/EXECUTION_WORKFLOW.md`](docs/ai/EXECUTION_WORKFLOW.md)).
4. Centralize business branding, About Us, Contact Us, social links, and policies in `StoreSettings` (`python backend/manage.py apply_store_settings --file ...` + `frontend/src/lib/defaultSiteConfig.ts`) per [`docs/ai/CUSTOMIZATION_RULES.md`](docs/ai/CUSTOMIZATION_RULES.md), then verify via [`docs/ai/VALIDATION_CHECKLIST.md`](docs/ai/VALIDATION_CHECKLIST.md).

---

## 1. Source of Truth
- **Architecture & Scope:** `./ECOMMERCE_ENGINEERING_BLUEPRINT.md` and `./docs/ARCHITECTURE.md` are authoritative. Ask user approval before any major architectural deviation.
- **Shared Contracts:** `./CONTRACTS.md` defines API routes, payloads, error envelopes, DB conventions, `SiteConfigDTO`, auth/RBAC, and `.env.example` keys.
- **Execution State:** `./STATUS.md` tracks milestone acceptance criteria, dependencies, blockers, and the last verified Git commit hash.
- **Stack & Onboarding Rules:** Auto-loaded via `.agents/rules/{django_backend,react_frontend,security_audit,starter_kit_onboarding}.md`.

## 2. Single-Owner Write Boundaries (Multi-Agent Development)
Every writable path has exactly **one** owner per milestone:
- **Senior Fullstack Manager (Primary Session Only):** Owns `CONTRACTS.md`, `STATUS.md`, `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/**`, `scripts/**`, `.agents/**`, `package.json`, lockfiles, `requirements*.txt`, `.env.example`, `backend/config/settings.py`, `backend/templates/**`, `frontend/index.html`, `frontend/public/**`, `frontend/vite.config.ts`, `frontend/vercel.json`, CI/DevOps configs, Git worktrees/merges, and direct 1–2 file glue fixes.
- **`team-db`:** `backend/apps/*/models.py`, `migrations/*.py`, `selectors.py`, `seed_*.py`, `test_models.py`.
- **`team-backend`:** `backend/apps/*/{urls,views,serializers,filters,services,providers,validators,permissions,throttling,authentication,admin,forms}.py`, `backend/config/{urls,admin,apps}.py`, non-seed management commands, API/unit tests.
- **`team-frontend`:** `frontend/src/**/*.{ts,tsx,css}` (pages, components, Zustand stores, TanStack Query hooks, `lib/*.ts`, Vitest tests).
- **`team-security`:** **Strictly read-only** (`read_file` only). Outputs solely `file:line — severity — exact fix` (or `PASS`).

## 3. Core Project Invariants & Anti-Stubbing
- **Zero Fake Implementations or Invented Facts:** Never ship placeholder logic, non-functional forms, dummy auth bypasses, or fabricated business history, customer numbers, social handles, or screenshots.
- **Honest Verification:** Never disable tests, weaken assertions, suppress compiler/lint errors, or report unexecuted checks as passed.
- **Database, Financial & Stock Integrity:** PostgreSQL-only (no SQLite fallback). Money uses `DecimalField(max_digits=10, decimal_places=2)` and `BigIntegerField` minor units (`Payment.amount_minor`); never `FloatField`. Server calculates all totals from DB `ProductVariant.price` inside `transaction.atomic()` + sorted `select_for_update(of=('self',))`; external payment HTTP calls run strictly outside DB row locks.
- **Auth, 2FA Admin & Secrets:** Access JWTs (10m) live strictly in JS memory; refresh tokens (7d) use rotating blacklisted `HttpOnly; SameSite=Lax` cookies with `csrf_protect` + exact `Origin` check. Django Admin runs on `django-unfold` + `EnforceOTPAdminSite` (mandatory TOTP 2FA) at secret `ADMIN_URL`. Never ask for secrets in chat, expose secrets in `VITE_*`, or commit `.env`.

## 4. Token Discipline, Concurrency & Recovery Guardrails
- **No Subagent Nesting:** Subagents (`team-*`) must never invoke child agents or workflows.
- **Contract-First & Worktree Concurrency (Max 2):** Update `CONTRACTS.md` *before* spawning builders; run `team-db` first when dependent, then at most **2** non-overlapping builders concurrently in `.worktrees/<milestone>-<team>`.
- **Scoped Handoffs (< 15 Lines) & 3-Attempt Retry Cap:** Keep handoffs and subagent reports under 15 lines (`Changed`, `Contracts`, `Checks`, `Blockers`). Stop after 3 consecutive failures, log in `STATUS.md`, and consult the user.
