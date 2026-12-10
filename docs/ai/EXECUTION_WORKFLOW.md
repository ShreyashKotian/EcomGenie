# 15-Phase AI Execution Workflow (`docs/ai/EXECUTION_WORKFLOW.md`)

Execute these 15 phases sequentially when transforming this starter kit for a user's business. Do not skip the approval gate in Phase 5.

---

### Phase 1 — Understand the Repository
- Read `README.md`, `AGENTS.md` (or `CLAUDE.md`), `CONTRACTS.md`, and [`ONBOARDING.md`](ONBOARDING.md).
- Inspect `git status -sb` to ensure you never overwrite uncommitted user work.
- Do **not** scan every file in `backend/` and `frontend/`—rely on `CONTRACTS.md` and `docs/ARCHITECTURE.md`.

### Phase 2 — Conduct the Onboarding Interview
- Ask the user to choose **Quick Start**, **Guided Customization**, or **Advanced Customization**.
- For Guided/Advanced modes, run the grouped interview in [`QUESTIONNAIRE.md`](QUESTIONNAIRE.md) (`4–7` questions per message).

### Phase 3 — Validate Technology & Hosting Compatibility
- Cross-check the user's requested database, hosting provider + exact plan, budget, payment gateway, and feature list against [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).
- Flag any incompatible choices immediately (e.g., SQLite/MySQL request, PHP-only shared hosting plan, or unimplemented features) and propose concrete, budget-appropriate alternatives.

### Phase 4 — Generate a Customized Implementation Plan
Present a structured summary covering:
1. **Confirmed Business & Brand Profile** (including drafted About Us / Policy summaries for review).
2. **Files & Settings to Customize** (`StoreSettings` JSON, `DEFAULT_SITE_CONFIG`, `index.html`, favicons, catalog seed, `UNFOLD` admin header, currency if changed).
3. **New Feature Development (if any)** and exact scope boundaries.
4. **Infrastructure & Cost Breakdown** (e.g., Neon Free/Launch + Vercel Hobby/Pro + Render Starter/VPS).
5. **Security & Testing Plan**.

### Phase 5 — Obtain Explicit User Approval
- Wait for the user's explicit `"Approve"` / `"Go"` on both the technical plan and any drafted business copy before editing code or running database migrations.

### Phase 6 — Configure Local Development Environment
- Copy `backend/.env.example` -> `backend/.env` and `frontend/.env.example` -> `frontend/.env` **only if they do not already exist**.
- Generate a fresh 64-character cryptographic `SECRET_KEY` and unique non-default `ADMIN_URL` slug in `backend/.env`.
- Prompt the user to populate their `DATABASE_URL` (and optional sandbox `RAZORPAY_*` / `CLOUDINARY_*` keys) in `backend/.env` without pasting secrets in chat.

### Phase 7 — Install Approved Dependencies
- Run [`scripts/setup.ps1`](../../scripts/setup.ps1) (Windows) or [`scripts/setup.sh`](../../scripts/setup.sh) (macOS/Linux), or install directly:
  - **Windows (Smart App Control safe):** `.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt`
  - **macOS/Linux:** `./.venv/bin/python -m pip install -r backend/requirements.txt`
  - **Frontend:** `cd frontend && npm ci`
- Do not add unapproved third-party packages.

### Phase 8 — Configure & Migrate PostgreSQL Database
- Verify PostgreSQL connectivity (`manage.py check`).
- Never run destructive resets (`flush`, `reset_db`, dropping tables) on an existing database without explicit user approval and a verified backup.
- Apply migrations: `python backend/manage.py migrate`.

### Phase 9 — Customize Branding, Theme & Catalog
- Apply hex colors, monogram/logo, favicons (`frontend/public/favicon.*`), `DEFAULT_SITE_CONFIG`, `frontend/index.html`, and optional `UNFOLD` admin title per [`CUSTOMIZATION_RULES.md`](CUSTOMIZATION_RULES.md).
- Seed or import the merchant's categories and products (or run `manage.py seed_catalog` if demo catalog was requested).

### Phase 10 — Personalize About Us & Contact Us Pages
- Populate `about_*` and `official_email` / `support_email` / `support_phone` / `whatsapp_number` / `is_online_only` / `physical_address` / `operating_hours` / `google_maps_url` / `enable_contact_form` via `manage.py apply_store_settings --file ...`.
- Verify zero fabricated company facts appear on `/about` and physical address is hidden if `is_online_only` is `true`.

### Phase 11 — Configure Footer, Policies & Official Social Links
- Populate `social_links` (strictly user-provided `https://` URLs), `footer_copyright_name`, `footer_note`, `supported_payment_methods`, `show_author_credit`, and customized policy texts via `apply_store_settings`.

### Phase 12 — Implement Approved Feature Extensions (Advanced Mode Only)
- If custom features were approved in Phase 5, update `CONTRACTS.md` first, implement backend + frontend modules with unit/API tests, and run security checks (`pip-audit`, `npm audit --omit=dev`, `manage.py check --deploy`).

### Phase 13 — Run Functional, Build & Security Validation
- Execute the test suites and every applicable check in [`VALIDATION_CHECKLIST.md`](VALIDATION_CHECKLIST.md):
  - Backend: `pytest` (in `backend/`), `manage.py check --deploy` (with `DEBUG=False`), `pip-audit`.
  - Frontend: `npm run typecheck`, `npm test`, `npm run build`.
- If a check fails, diagnose and fix (stop and consult the user if blocked after 3 consecutive attempts).

### Phase 14 — Prepare Hosting-Specific Deployment Instructions
- Tailor deployment configuration (`render.yaml`, `frontend/vercel.json` CSP domains, Docker/Nginx/systemd guide for VPS, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_ORIGIN`, `DIRECT_DATABASE_URL`, and Razorpay webhook URL) to the user's exact selected hosting plan.
- **Do not deploy to production or push to GitHub without explicit approval.**

### Phase 15 — Deliver the Customized Application
- Provide local URLs (Storefront `http://localhost:5173`, Unfold 2FA Admin `http://localhost:8000/<ADMIN_URL>`), instructions to create their local 2FA superuser (`manage.py createsuperuser`), a clear summary of Passed / Failed / Untested checks, and next steps for going live.
