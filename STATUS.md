# EcomSite Project Execution Status (`STATUS.md`)

> **Owner:** Senior Fullstack Manager ONLY (`team-*` subagents have read-only access).  
> **Session Recovery Rule:** On any session resume, inspect `git status`, `STATUS.md`, and `CONTRACTS.md` first, then continue from `Last Verified Git Checkpoint` without repeating completed work.

---

## Current Session State
- **Current Phase:** Open-Source AI-Ready Starter Kit Complete (Milestones 1–5 + Starter Kit Milestones S1–S5 Verified on `main` — Ready for GitHub Publishing / Template Promotion Upon Explicit Approval)
- **Last Verified Git Checkpoint:** `a6fedd6` (+ `README.md`: Centralized `StoreSettings` + `ContactInquiry` + `/about`/`/contact`/`/policies`, `AGENTS.md`/`CLAUDE.md`/`docs/ai/*`, `scripts/setup.{ps1,sh}`, full `docs/*` + `docs/admin/*`, `37` sanitized live screenshots + SVG/PNG diagrams, inline-image `README.md`, isolated `Verdant Roast` dry-run, `138/138` backend `pytest`, `21/21` Vitest, `tsc --noEmit`, `vite build`, `check --deploy`, `pip-audit`, and `npm audit`)
- **Active Worktrees:** None
- **Retry Counter:** `0 / 3`
- **Active Blockers:** None

---

## Kickoff Decisions (Approved)
1. **Local & Test Database Target:** PostgreSQL-only (Neon dev branch or local PostgreSQL; zero SQLite fallback so `select_for_update(of=('self',))` and conditional Postgres constraints run natively).
2. **Primary Payment Provider & Store Currency:** `PaymentProvider` adapter interface with **Razorpay (`INR`)** connected as primary MVP (`PAYMENT_PROVIDER=RAZORPAY`, `STORE_CURRENCY=INR`); Stripe adapter slot preserved for future plug-in.
3. **Password Reset Scope:** Deferred until post-Milestone 3 (staff password resets remain available via 2FA-protected Admin).

---

## Milestone Roadmap & Measurable Acceptance Criteria

### Milestone 1 — Foundation, User Schema, Hybrid JWT Auth, 2FA Admin & Security Core
- **Dependencies:** User `"Go"` on kickoff plan + clean baseline Git commit.
- **Execution Order:**
  1. **Manager:** Scaffold `backend/` (`Django 5.2`, `requirements.txt`, `config/settings.py`, `backend/.env.example`) and `frontend/` (`package.json`, `vite.config.ts`, `tsconfig.json`, `frontend/vercel.json`, `frontend/.env.example`).
  2. **`team-db`** (Worktree 1): Implement custom `accounts.User` (`UUIDField` PK, `USERNAME_FIELD = "email"`), generate & apply initial migrations (`accounts`, `token_blacklist`, `axes`, `otp_totp`, `otp_static`, `two_factor`), and write `test_models.py`.
  3. **`team-backend`** (Worktree 2, after `team-db` merge): Implement standard error handler, `EdgeScopedRateThrottle`, `/api/auth/{csrf,register,login,token/refresh,logout,me}/` (`HttpOnly` refresh cookie + rotation/blacklist + `csrf_protect` + `Origin` pin + `Clear-Site-Data`), `/api/csp-reports/` (`<=16KB` raw body cap + custom report parsers), secret `ADMIN_URL` + `EnforceOTPAdminSite` (`CustomAdminConfig`), and auth/lockout/throttle regression tests.
  4. **`team-security`:** Read-only audit of M1 auth, cookie, CSRF, `django-axes`, throttle, and settings diff.
- **Acceptance Criteria:**
  - [x] `python manage.py migrate` and `python manage.py check` pass with 0 issues.
  - [x] Login sets `HttpOnly; SameSite=Lax` refresh cookie and returns 10-min access JWT; refresh rotates & blacklists prior `jti`; logout emits `Clear-Site-Data`.
  - [x] Refresh & logout reject missing/invalid `X-CSRFToken` (`403`) and mismatched `Origin` (`403`).
  - [x] Regression test passes: 5 failed `/api/auth/login/` attempts lock out the 6th attempt even with the valid password (`AccessAttempt.username == email`).
  - [x] Regression test passes: 35 `/api/csp-reports/` requests with rotating `X-Forwarded-For` yield 30 `204`s and 5 `429`s, and `>16KB` body returns `413`.
  - [x] Secret `ADMIN_URL` enforces `EnforceOTPAdminSite` (`is_verified()`) and redirects unenrolled staff to `two_factor:setup`; `/admin/` returns `404`.
  - [x] `team-security` audit passes with 0 unresolved findings.

### Milestone 2 — Catalog, 5-Stage Cloudinary Media Pipeline & Server Cart
- **Dependencies:** Milestone 1 checkpoint.
- **Teams:** `team-db` (`Category`, `Product`, `ProductVariant`, `Cart`, `CartItem` models/migrations/seeders) -> `team-backend` (catalog endpoints + `ProductFilter`, Admin `ProductVariantInline` + 5-stage `python-magic`/Pillow/Cloudinary upload validator, `/api/cart/*` + `/api/cart/merge/` with `IsOwner`) + `team-frontend` (parallel worktree: `src/lib/api.ts` single-flight `refreshAccessToken()` mutex, Zustand `useAuthStore`/`useGuestCartStore`/`useUiStore`, TanStack Query setup, `/login`, `/register`, `/`, `/shop`, `/product/:slug`, `/cart`) -> `team-security` audit.
- **Acceptance Criteria:**
  - [x] Catalog filtering (`category`, `min_price`, `max_price`, `search`, `ordering`) & pagination (`20/page`) pass API tests.
  - [x] Upload validator rejects `>5MB`, `.svg`/`image/svg+xml`, MIME mismatches, and `>4096x4096` decompression bombs, and re-encodes valid JPEG/PNG/WebP buffers.
  - [x] `Cart` endpoints enforce `IsOwner` (zero cross-user IDOR) and merge guest cart items clamped to available stock.
  - [x] Frontend parallel `401` unit test proves single-flight refresh mutex issues exactly 1 `/api/auth/token/refresh/` request; `tsc --noEmit`, Vitest, and `vite build` pass.
  - [x] `team-security` audit passes.

### Milestone 3 — Coupons, 3-Phase Atomic Checkout, Payment Gateways, Webhooks & TTL Reaper
- **Dependencies:** Milestone 2 checkpoint.
- **Teams:** `team-db` (`Coupon`, `CouponRedemption`, `Order`, `OrderItem`, `Payment`, `WebhookEvent` models/migrations/constraints) -> `team-backend` (`/api/coupons/validate/`, 3-phase lock-isolated `/api/checkout/`, `PaymentProvider` interface + `RazorpayProvider` (`INR`), raw-body webhook `/api/payments/webhook/razorpay/` + `/api/payments/webhook/`, `/api/orders/`, `expire_stale_pending_orders` command + concurrency/webhook tests) -> `team-security` audit.
- **Acceptance Criteria:**
  - [x] Concurrent last-item & single-use coupon tests prove zero overselling and zero double-redemption (`409 Conflict` / `400 Bad Request` on loser).
  - [x] `$0.00` 100%-coupon checkout skips gateway and commits `PAID` directly; failed Phase B gateway call executes deterministic ascending-PK compensating stock & coupon rollback.
  - [x] Webhooks verify raw `request.body` signatures, reject tampered/replayed payloads (`400`), deduplicate repeat deliveries (`200` no-op via `WebhookEvent`), keep retryable failures `PENDING`, and auto-refund late settlements on `CANCELLED` orders.
  - [x] `expire_stale_pending_orders` cancels expired `PENDING` orders outside DB locks and restores stock/coupons idempotently.
  - [x] `team-security` audit passes.

### Milestone 4 — Checkout & Orders Storefront UI, Native `<dialog>` & CWV Polish
- **Dependencies:** Milestone 3 checkpoint.
- **Teams:** `team-frontend` (code-split `/checkout` with Stripe `<PaymentElement />` / Razorpay modal, native `<dialog>` & `<dialog popover>` CSS/UX, `/orders` & `/orders/:id` live status polling, LCP `fetchpriority="high"` `<picture>`, `content-visibility: auto`, accessible autofill & IME-safe search) + Built-in `/browser` UI verification -> `team-security` audit.
- **Acceptance Criteria:**
  - [x] Full guest-to-login cart merge -> coupon preview -> `/checkout` -> `/orders/:id` flow verified via Vitest + built-in `browser` subagent.
  - [x] Zero `localStorage` auth tokens, zero unsafe DOM sinks, `dialog::backdrop` scroll containment verified, and all async views show loading/empty/error states.

### Milestone 5 — Production Hardening, Supply-Chain Audits & Release Readiness
- **Dependencies:** Milestone 4 checkpoint.
- **Teams:** Manager (`build.sh`, Render/Vercel deployment configs, promote `vercel.json` CSP header after report verification, run `manage.py check --deploy`, `pip-audit`, `npm audit --audit-level=high --omit=dev`) + `team-backend`/`team-frontend` targeted fixes + `team-security` **Full-Repo Final Audit** + `/browser` final verification.
- **Acceptance Criteria:**
  - [x] `python manage.py check --deploy` (with prod env flags), `pip-audit`, and `npm audit --audit-level=high --omit=dev` all exit `0`.
  - [x] Full backend + frontend test suites and production `vite build` pass.
  - [x] `team-security` full-repo audit reports `PASS — 0 findings`.

### Milestone 6 (Optional / Post-MVP Extension) — ASGI SSE AI Shopping Assistant (`pgvector`)
- **Dependencies:** Milestone 5 release checkpoint + explicit user approval to start Phase 6.
- **Scope:** Neon `pgvector` `ProductEmbedding` + `ChatSession`/`ChatMessage` (`team-db`), ASGI `UvicornWorker` `POST /api/chat/stream/` with Pydantic read/proposal-only tools & PII redaction (`team-backend`), and `<dialog popover>` `fetch` `ReadableStream` drawer with Trusted Types `DOMPurify` + `new URL()` link origin pinning (`team-frontend`) + `team-security` OWASP LLM Top 10 audit.

---

## Starter Kit Transformation Milestones (S1–S5)

- [x] **Milestone S1 (`2f1c831` / `51fcf92`):** Centralized `StoreSettings` singleton (`GET /api/site-config/`), `ContactInquiry` (`POST /api/contact/` + honeypot + `5/min` throttle), 6-tab `StoreSettingsAdmin` & `ContactInquiryAdmin` in Unfold, dynamic `/about`, `/contact`, `/policies/:slug`, CSS theme sync, and conditional social/address rendering.
- [x] **Milestone S2 (`7fdb51a`):** Cross-platform AI Agent instruction system (`AGENTS.md`, `CLAUDE.md`, `.agents/rules/starter_kit_onboarding.md`, `docs/ai/*`), `manage.py apply_store_settings`, and non-destructive `scripts/setup.{ps1,sh}` setup scripts.
- [x] **Milestone S3 (`9cfa315`):** MIT `LICENSE`, `.env.example`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `docs/*.md`, and dedicated `docs/admin/*.md` suite.
- [x] **Milestone S4 (`a6fedd6`):** Sanitized Neon `dev` demo orders/inquiries, `27` live desktop & mobile PNG screenshots (`docs/images/screenshots/*`, `docs/images/admin/screenshots/*`), `project-banner.png`, `admin-overview.png`, `ai-onboarding.png`, and `7` dark-theme SVG workflow/architecture diagrams.
- [x] **Milestone S5:** Visual inline-image `README.md` (`42` verified embedded images across Markdown docs, `134` resolved relative links), isolated `Verdant Roast` onboarding dry-run, `138/138` backend `pytest`, `21/21` Vitest, `tsc --noEmit`, `vite build`, `check --deploy`, `pip-audit`, and `npm audit --omit=dev`.
