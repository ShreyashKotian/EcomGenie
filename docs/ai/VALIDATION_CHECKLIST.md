# Testing, Security & Delivery Validation Checklist (`docs/ai/VALIDATION_CHECKLIST.md`)

Before marking any customization or deployment preparation complete, run every applicable check below and report each item honestly as **PASS**, **FAIL**, or **UNTESTED (with reason)**. **Never report an unexecuted check as passed.**

---

## 1. Automated Backend & Security Gates

Run from the repository root (use `.\.venv\Scripts\python.exe` on Windows or `./.venv/bin/python` on macOS/Linux):

- [ ] **Django System Check:** `python backend/manage.py check` exits `0` with `0` issues.
- [ ] **Migration Consistency:** `python backend/manage.py makemigrations --check --dry-run` reports `No changes detected`.
- [ ] **Production Security Check:** With `DEBUG=False` and a 64-character random `SECRET_KEY`, `python backend/manage.py check --deploy --fail-level WARNING` exits `0` (`0` warnings).
- [ ] **Backend Test Suite (`pytest`):** `cd backend && python -m pytest` passes all suites:
  - Auth, hybrid JWT rotation/blacklisting, CSRF + `Origin` enforcement, `django-axes` 5-attempt lockout.
  - Spoof-resistant `EdgeScopedRateThrottle` and `<= 16 KB` `POST /api/csp-reports/` cap.
  - Secret `ADMIN_URL` (`/admin/` -> `404`) and `EnforceOTPAdminSite` TOTP 2FA enforcement.
  - Catalog filtering, 5-stage image upload validator, and `IsOwner` cart/merge isolation.
  - Multi-threaded PostgreSQL checkout stock race & single-use coupon race tests.
  - Raw-body Razorpay HMAC webhook signature verification, deduplication, and late-payment refund trigger.
  - `GET /api/site-config/` & `POST /api/contact/` (honeypot + `5/min` throttle + admin views).
- [ ] **Python Dependency Vulnerability Audit:** `python -m pip_audit` reports `0` known vulnerabilities.

---

## 2. Automated Frontend & Build Gates

Run inside `frontend/`:

- [ ] **TypeScript Strict Check:** `npm run typecheck` (`tsc --noEmit`) exits `0`.
- [ ] **Frontend Unit & Integration Suite (`Vitest`):** `npm test` (`vitest run`) passes all test files:
  - Single-flight `refreshAccessToken()` mutex under concurrent `401` responses.
  - LCP `<picture>` attributes (`fetchpriority="high"`, no `loading="lazy"`, explicit `width`/`height`).
  - IME-safe Enter search guard (`< 50ms` `compositionend` window & `keyCode !== 229`).
  - DOMPurify description/policy plain-text sanitization (strips `<script>` / XSS payloads).
  - Guest cart persistence & automatic `POST /api/cart/merge/` on login.
  - Multi-image PDP gallery & variant photo switching.
  - Dynamic `SiteConfig` rendering on `/about`, `/contact`, `/policies/privacy`, and conditional social/address visibility.
- [ ] **Production Bundle Build:** `npm run build` (`tsc -b && vite build`) succeeds with code-split `CheckoutPage` chunk and zero errors.
- [ ] **Node Dependency Audit:** `npm audit --audit-level=high --omit=dev` exits `0`.

---

## 3. Business Customization & Content Integrity Checks

- [ ] **Single-Source Sync:** Updating `StoreSettings` (e.g., `support_email`, `brand_name`, `primary_color`, `accent_color`) updates the Navbar, Homepage Hero, `/about`, `/contact`, `/policies/*`, Footer, and `document.title` without broken fallbacks.
- [ ] **About Us Honesty:** Zero fabricated founding dates, founder names, customer counts, certifications, or milestones appear on `/about`; unprovided optional sections are omitted cleanly.
- [ ] **Contact Us Functionality:**
  - Click-to-email (`mailto:`), click-to-call (`tel:`), and WhatsApp (`https://wa.me/...`) links match user-provided values.
  - If `is_online_only` is `true`, no physical store address or Google Maps link is shown.
  - Submitting `/contact` persists a `ContactInquiry` record visible in Unfold Admin (`Customer Inquiries`).
- [ ] **Footer & Social Links Hygiene:**
  - Only social platforms with user-provided `https://` URLs appear in the footer (zero `#` or placeholder handles).
  - All external links include `target="_blank" rel="noopener noreferrer"`.
  - Copyright year renders dynamically.
  - Policy pages display the starter-template review notice.

---

## 4. Admin Panel (`django-unfold` + 2FA) Verification Checks

- [ ] `/admin/` and `/admin/login/` return `404 Not Found`.
- [ ] Anonymous users and non-staff customers cannot access `/{ADMIN_URL}`.
- [ ] Unenrolled staff users are redirected to `/account/two_factor/setup/`; enrolled but unverified staff are redirected to `/account/login/`.
- [ ] OTP-verified staff can load:
  - Main KPI Dashboard (`Paid Revenue`, `Orders`, `Active Products`, `Low Stock`, `Recent Orders`, `Low-Stock Alerts`).
  - `Store Settings` (redirects cleanly to the 6-tab singleton editor and validates hex colors & `https://` URLs on save).
  - `Customer Inquiries` (displays submitted `/contact` inquiries with `NEW` / `IN_PROGRESS` / `RESOLVED` badges).
  - `Products` (thumbnails, filters, `Product variants` tab), `Categories`, `Orders` (`Order items` tab), `Coupons`, `Payments`, `Webhook Events`, and `Users`.

---

## 5. Open-Source & Secret Hygiene Gate

- [ ] `git status -sb` confirms `.env`, `.env.local`, `backend/.env`, and `frontend/.env` are untracked and ignored by `.gitignore`.
- [ ] Zero real API keys, database passwords, session cookies, or personal customer emails exist in tracked files or screenshots.
