# EcomGenie — AI-Ready Full-Stack E-commerce Starter Kit

> **Clone. Configure. Customize. Test. Launch.**  
> A production-hardened, open-source **Django 5.2 LTS + React 19 + TypeScript + PostgreSQL + `django-unfold` (TOTP 2FA Admin)** e-commerce starter kit (`EcomGenie`) engineered to be customized end-to-end by **Claude Code**, **Google Antigravity**, **OpenAI Codex**, or manual developers.

![EcomSite AI-Ready E-commerce Starter Kit Banner](docs/images/project-banner.png)

---

## Why This AI-Ready Starter Kit Exists

Building an e-commerce store from a blank prompt often produces fragile prototypes—missing atomic stock locks, safe JWT/cookie boundaries, webhook replay protection, or a usable operations back-office.

**EcomSite flips the workflow:** you start from a **tested, security-audited full-stack foundation** (`138` backend `pytest` tests + `21` frontend `Vitest` tests) paired with a structured **AI Agent Instruction System** ([`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md), and [`docs/ai/`](docs/ai/ONBOARDING.md)). When you hand this repository link to an AI coding agent, it:

1. **Reads the architecture and contracts** without breaking existing checkout or 2FA security invariants.
2. **Interviews you interactively** about your business, products, target customers, brand story, contact channels, official social media profiles, database, exact hosting plan, and monthly budget.
3. **Validates stack and hosting compatibility honestly** (flagging incompatible choices like SQLite or PHP-only shared hosting before writing code).
4. **Personalizes your entire storefront from a single source of truth** (`StoreSettings` singleton + `django-unfold` 6-tab Admin editor)—updating your brand monogram/logo, hex color theme, Homepage hero, **About Us**, **Contact Us** (with database-backed inquiry management), **Policies**, and **Footer**—without inventing fake company history or placeholder social links.

![From GitHub Repository to Your Customized E-commerce Website](docs/images/ai-workflow.svg)

---

## Copy-Ready AI Setup Prompt

Copy and paste the prompt below into **Claude Code**, **Google Antigravity**, or another compatible AI coding agent to customize this starter kit for your business:

> Use this GitHub repository as the foundation for my customized e-commerce website.
>
> Repository: https://github.com/ShreyashKotian/EcomGenie
>
> Clone the repository into an appropriate local workspace and read the README, AGENTS.md, applicable platform-specific instructions, and relevant project documentation.
>
> Before installing dependencies or modifying application code, conduct an interactive interview about my business, products, target customers, database, hosting provider, exact hosting plan, budget, payment methods, branding, and required features.
>
> Ask about my business history, mission, vision, and unique selling points to create a personalized About Us page.
>
> Collect my business contact details, customer support information, operating hours, WhatsApp number, and location where applicable to create a functional Contact Us page.
>
> Request my official social media URLs and footer preferences.
>
> Generate personalized website content using my answers. Do not invent business facts or social media profiles.
>
> Validate technology compatibility, recommend suitable alternatives, and prepare a customized implementation plan.
>
> Obtain my approval before significant modifications.
>
> Reuse the existing application wherever possible rather than rebuilding it.
>
> After approval, customize, configure, install, and test the website locally.
>
> Provide deployment instructions according to my selected hosting provider and plan.
>
> Follow the repository's security, customization, and validation instructions.

---

## AI-Assisted Onboarding & Personalization Workflows

### Three Onboarding Setup Modes

![Three AI Setup Modes — Quick Start, Guided Customization, and Advanced Extension](docs/images/quick-start.svg)

### How the Guided AI Interview Works

![Illustrative AI Onboarding Conversation](docs/images/ai-onboarding.png)

### Single-Source Business Personalization Pipeline

![Single-Source Business Personalization Pipeline](docs/images/business-customization.svg)

---

## Quick Setup with AI Coding Agents

### Using Google Antigravity
1. Open **Google Antigravity** in an empty workspace folder (or clone this repo first and open the folder).
2. Antigravity automatically loads [`AGENTS.md`](AGENTS.md) and [`.agents/rules/`](.agents/rules/starter_kit_onboarding.md) (plus specialized `.agents/agents/{team-db,team-backend,team-frontend,team-security}.md` subagents).
3. Paste the **Copy-Ready AI Setup Prompt** above. Antigravity will offer **Quick Start**, **Guided Customization**, or **Advanced Customization** and interview you in small groups before modifying code.

### Using Claude Code
1. Clone this repository and run `claude` inside the project root:
   ```bash
   git clone https://github.com/ShreyashKotian/EcomGenie my-store
   cd my-store
   claude
   ```
2. Claude Code automatically reads [`CLAUDE.md`](CLAUDE.md) and [`docs/ai/ONBOARDING.md`](docs/ai/ONBOARDING.md).
3. Paste the **Copy-Ready AI Setup Prompt** (or say *"Run Guided Customization from docs/ai/ONBOARDING.md for my brand"*).

---

## Customer Storefront Showcase (Actual Application Screenshots)

### Homepage, Catalog Filtering & Multi-Angle Product Detail Gallery

![Storefront Homepage](docs/images/screenshots/desktop/homepage.png)

| Catalog Filtering & Search (`/shop`) | Multi-Angle PDP & Variant Switcher (`/product/:slug`) |
|---|---|
| ![Product Catalog Listing](docs/images/screenshots/desktop/catalog.png) | ![Product Detail Gallery](docs/images/screenshots/desktop/product-detail.png) |

### Cart, Atomic Checkout, Order History & Customer Authentication

| Shopping Cart & Coupon Preview (`/cart`) | Lock-Isolated Atomic Checkout (`/checkout`) |
|---|---|
| ![Shopping Cart](docs/images/screenshots/desktop/cart.png) | ![Checkout Page](docs/images/screenshots/desktop/checkout.png) |

| Customer Order Tracking (`/orders`) | Customer Sign In & Automatic Cart Merge (`/login`) |
|---|---|
| ![Customer Order History](docs/images/screenshots/desktop/orders.png) | ![Customer Sign In](docs/images/screenshots/desktop/login.png) |

### Personalized About Us, Functional Contact Us & Responsive Footer

| Dynamic About Us (`/about`) | Functional Contact Us & Support Channels (`/contact`) |
|---|---|
| ![About Us Page](docs/images/screenshots/desktop/about-us.png) | ![Contact Us Page](docs/images/screenshots/desktop/contact-us.png) |

![Global Responsive Footer, Policies & Attribution](docs/images/screenshots/desktop/footer.png)

### Mobile-Responsive Storefront Views (`390 × 844`)

| Mobile Homepage | Mobile Product Gallery | Mobile Contact Us |
|---|---|---|
| ![Mobile Homepage](docs/images/screenshots/mobile/homepage.png) | ![Mobile Product Detail](docs/images/screenshots/mobile/product-detail.png) | ![Mobile Contact Us](docs/images/screenshots/mobile/contact-us.png) |

---

## Admin Panel — Complete Store Management

### Admin Panel Overview

EcomSite includes a full operations portal powered by **`django-unfold` (`0.110.1`)** and **`django-two-factor-auth` (`EnforceOTPAdminSite`)**, mounted strictly at a non-default secret `ADMIN_URL` (`/admin/` returns `404`). Business owners and scoped staff can monitor revenue and low-stock alerts, manage products and variant inventory, fulfill orders, triage customer contact inquiries, and update storefront branding, About Us, Contact Us, social links, and policies without touching source code.

![Admin Panel Overview — Manage Your Entire Store](docs/images/admin/admin-overview.png)

### Admin Panel Features

| Module Name | Available Functionality | Implementation Status | Customization Capability | Required Configuration |
|---|---|---|---|---|
| **KPI Dashboard** | Paid revenue total, order status counts, active products/variants count, low-stock (`<= 5`) count, Recent Orders table, Low-Stock Alerts table, `Ctrl+K` search | **Native Support** | Extendable via `dashboard_callback` in `backend/config/admin.py` | None (works out of the box) |
| **Store Settings (6 Tabs)** | Brand name, monogram/logo, `#RRGGBB` theme colors, Homepage hero, About Us, Contact Us, WhatsApp, `is_online_only`, `https://` social links, footer & 4 policies | **Native Support** | Editable live in Admin UI or via `manage.py apply_store_settings` | None |
| **Customer Inquiries** | Stores `/contact` submissions with live `NEW` sidebar badge, status pills (`NEW`, `IN_PROGRESS`, `RESOLVED`), search, and internal `staff_notes` | **Native Support** | Add custom notification hooks in `apps/core/views.py` | Optional SMTP if email alerts desired (requires development) |
| **Product & Variant Management** | `.webp` studio thumbnails, price/date range filters, 5-stage Cloudinary upload field, `gallery_images` JSON validation, tabbed `Product variants` SKU/price/stock editor | **Native Support** | Custom product attributes via Django model/form fields | `CLOUDINARY_*` keys in `backend/.env` for direct file uploads (local `/products/*.webp` works with zero keys) |
| **Category Management** | Create/edit/delete categories, self-referential `parent` subcategories, auto-slug, active toggle | **Native Support** | Unlimited category hierarchy | None |
| **Order & Payment Management** | Live pending-order badge, color-coded status pills, immutable item/address snapshots, `SHIPPED` updates, `Payment` & `WebhookEvent` audit logs | **Native Support** | Custom fulfillment actions on `OrderAdmin` | `RAZORPAY_*` keys for live/test gateway orders (`0.00` 100%-coupon orders work without keys) |
| **Coupons & Redemptions** | `PERCENT` / `FIXED` promo codes, min order, global usage cap, `single_use_per_user`, validity schedule, redemption audit log | **Native Support** | Add custom promo rules in `apps/orders/services.py` | None |
| **Users, RBAC & TOTP 2FA** | Mandatory TOTP 2FA (`EnforceOTPAdminSite`), Unfold `UserAdmin`, `Group` permissions, `TOTPDevice`, `django-axes` `AccessAttempt` lockout monitor | **Native Support** | Create scoped staff roles (`Catalog`, `Fulfillment`, `Support`) | Set unique `ADMIN_URL` in `backend/.env` |
| **Historical Charts / PDF Invoices / Reviews** | Time-series revenue charts, downloadable PDF invoices, product reviews, automated low-stock emails | **Requires Development** | Unfold includes `Chart.js` ready for custom views | Custom development required |

### Admin Dashboard Preview

![Unfold Admin KPI Dashboard](docs/images/admin/screenshots/dashboard.png)

| Self-Hosted TOTP 2FA Login Portal | Mobile-Responsive Admin Dashboard (`390 × 844`) |
|---|---|
| ![Admin Two-Factor Login](docs/images/admin/screenshots/login.png) | ![Mobile Admin Dashboard](docs/images/admin/screenshots/mobile/dashboard.png) |

### Product and Inventory Management

Manage products with instant studio thumbnails, price/date range drawers, 5-stage verified image uploads, hierarchical categories, and tabbed per-variant SKU pricing and inventory counts:

![Admin Product Management](docs/images/admin/screenshots/products.png)

| Tabbed Product Variant & Stock Editor | Add New Product & Verified Image Upload |
|---|---|
| ![Edit Product Variants Tab](docs/images/admin/screenshots/edit-product.png) | ![Add New Product Form](docs/images/admin/screenshots/add-product.png) |

![Admin Category Management](docs/images/admin/screenshots/categories.png)

### Order and Customer Management

Review customer orders with color-coded settlement pills, inspect immutable item and shipping snapshots, manage promotional coupons, triage `/contact` support inquiries, and configure least-privilege staff RBAC groups:

| Order List & Status Pills | Individual Order Detail & Snapshots |
|---|---|
| ![Admin Orders Changelist](docs/images/admin/screenshots/orders.png) | ![Admin Individual Order Detail](docs/images/admin/screenshots/order-details.png) |

| Customer & Staff Accounts (`UserAdmin`) | Customer Contact Inquiries (`NEW` / `IN_PROGRESS`) |
|---|---|
| ![Admin Customer Accounts](docs/images/admin/screenshots/customers.png) | ![Admin Customer Inquiries](docs/images/admin/screenshots/inquiries.png) |

| Promotional Coupons (`PERCENT` / `FIXED`) | Role-Based Access Control (`Groups`) |
|---|---|
| ![Admin Coupon Management](docs/images/admin/screenshots/coupons.png) | ![Admin Roles and Permissions](docs/images/admin/screenshots/roles.png) |

### Business and Website Settings

Update store branding, hex theme colors, homepage hero copy, About Us story/values, Contact Us details, official social URLs, and legal policy templates from a single 6-tab interface:

![Centralized 6-Tab Business and Store Settings](docs/images/admin/screenshots/business-settings.png)

### Admin Management Workflow

![How to Manage Your E-commerce Store Using the Admin Panel](docs/images/admin/admin-workflow.svg)

### Customer and Admin Integration

![Customer Storefront and Admin Panel — How They Work Together](docs/images/admin/customer-admin-workflow.svg)

### Admin Architecture

![Admin Panel Technical Architecture](docs/images/admin/admin-architecture.svg)

### Admin Access and Setup

1. Ensure `ADMIN_URL` in `backend/.env` is set to a secret slug (e.g., `ADMIN_URL=ops-portal-9f4c2a/`; `scripts/setup.{ps1,sh}` generates one automatically).
2. Create your local staff superuser:
   ```bash
   # macOS / Linux
   ./.venv/bin/python backend/manage.py createsuperuser

   # Windows PowerShell
   .\.venv\Scripts\python.exe backend\manage.py createsuperuser
   ```
3. Visit `http://localhost:8000/<ADMIN_URL>`, sign in with your email and password, scan the TOTP QR code using your authenticator app at `/account/two_factor/setup/`, and enter the 6-digit code to unlock the dashboard.
4. Full operator instructions: [`docs/admin/USER_GUIDE.md`](docs/admin/USER_GUIDE.md) and [`docs/admin/ROLES_AND_PERMISSIONS.md`](docs/admin/ROLES_AND_PERMISSIONS.md).

### Admin Customization with AI

Ask **Claude Code** or **Google Antigravity** to customize the admin portal while preserving 2FA invariants (see [`docs/admin/CUSTOMIZATION.md`](docs/admin/CUSTOMIZATION.md)):
- Rebrand `UNFOLD["SITE_TITLE"]`, `SITE_HEADER`, and the OKLCH primary palette in [`backend/config/settings.py`](backend/config/settings.py).
- Add custom KPI cards or `Chart.js` visualizations in `dashboard_callback` ([`backend/config/admin.py`](backend/config/admin.py)).
- Add bulk fulfillment actions (e.g., CSV export or courier webhook triggers) on `OrderAdmin`.

---

## Technology Stack & System Architecture

| Layer | Technology |
|---|---|
| **Frontend** | React `19.0`, TypeScript `5.7`, Vite `6.4`, React Router `7.2`, TanStack Query `5.66`, Zustand `5.0`, Axios `1.8`, DOMPurify `3.2` |
| **Backend** | Python `3.12+`, Django `5.2 LTS`, Django REST Framework `3.15+`, SimpleJWT `5.4+`, `django-filter`, `django-cors-headers`, WhiteNoise `6.8+` |
| **Admin & 2FA** | `django-unfold` `0.110+`, `django-two-factor-auth`, `django-otp`, `django-axes` `7+`, Argon2 password hashing |
| **Database** | PostgreSQL `15+` / **Neon Serverless PostgreSQL** (UUID PKs, `Decimal(10,2)`, `select_for_update(of=('self',))`, partial unique constraints) |
| **Payments & Media** | Razorpay Orders + Raw-Body HMAC-SHA256 Webhooks (`INR` native; Stripe adapter slot reserved), 5-stage `python-magic` + Pillow + Cloudinary upload validator, `134` MIT `.webp` demo product photos |
| **DevOps & Testing** | Vercel (`frontend/vercel.json` enforced CSP + Trusted Types), Render (`render.yaml` web + 5-min TTL reaper cron), GitHub Actions CI, `pytest` (`138` tests), `Vitest` (`21` tests), `pip-audit`, `npm audit` |

![Full-Stack System Architecture](docs/images/architecture.svg)

---

## Business Customization Options

Everything below can be personalized via **AI Guided Onboarding**, the **Unfold Store Settings UI**, or `python backend/manage.py apply_store_settings --file store_settings.json` (see [`docs/BUSINESS_CONFIGURATION.md`](docs/BUSINESS_CONFIGURATION.md)):

- **Identity & Theme:** Brand name, tagline, short description, 1–3 letter vector monogram or custom logo URL, `#RRGGBB` primary & accent colors, favicons, SEO `<title>` & description.
- **Homepage Hero:** Eyebrow badge, hero headline, subcopy, primary & secondary CTA labels.
- **About Us (`/about`):** Headline, intro, origin story, mission, vision, core values, customer promises, and optional founding year / founder note / milestones (automatically hidden when blank).
- **Contact Us (`/contact`):** Official & support emails (`mailto:`), phone (`tel:`), WhatsApp (`https://wa.me/`), `is_online_only` toggle (hides physical address & Maps for online-only stores), operating hours, and database-backed contact inquiry form.
- **Footer, Socials & Policies:** Official `https://` social icons (unprovided platforms hidden), payment method pills, dynamic copyright year, configurable author attribution toggle, and editable Privacy, Terms, Shipping, and Refund policy pages (`/policies/:slug`).

---

## Manual Installation Instructions

See [`docs/INSTALLATION.md`](docs/INSTALLATION.md) for full details.

### 1. Bootstrap Dependencies & `.env` Files (Non-Destructive)

**macOS / Linux:**
```bash
git clone https://github.com/ShreyashKotian/EcomGenie EcomGenie
cd EcomGenie
bash scripts/setup.sh
```

**Windows PowerShell:**
```powershell
git clone https://github.com/ShreyashKotian/EcomGenie EcomGenie
cd EcomGenie
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

### 2. Configure PostgreSQL & Seed Demo Catalog

Set `DATABASE_URL` (and `DIRECT_DATABASE_URL` if using Neon/Supabase pooling) in `backend/.env`, then run:

```bash
# macOS / Linux (on Windows use .\.venv\Scripts\python.exe)
./.venv/bin/python backend/manage.py migrate
./.venv/bin/python backend/manage.py seed_catalog
./.venv/bin/python backend/manage.py createsuperuser
```

### 3. Run Backend & Frontend Locally

```bash
# Terminal 1 — Django API & 2FA Unfold Admin (http://localhost:8000)
./.venv/bin/python backend/manage.py runserver localhost:8000

# Terminal 2 — React 19 Storefront (http://localhost:5173)
cd frontend && npm run dev
```

---

## Database & Hosting Compatibility Matrices

Full technical details live in [`docs/ai/COMPATIBILITY_MATRIX.md`](docs/ai/COMPATIBILITY_MATRIX.md).

### Databases

| Database | Support Tier | Notes |
|---|---|---|
| **Neon Serverless PostgreSQL** | **Native Support** | Dual pooled `DATABASE_URL` + unpooled `DIRECT_DATABASE_URL` built into `settings.py` |
| **PostgreSQL 15+ (Local / Render / Railway / RDS / VPS)** | **Native Support** | Native `select_for_update(of=('self',))` & partial constraints |
| **Supabase PostgreSQL** | **Requires Configuration** | Connect via Supabase Postgres pooler + direct connection strings |
| **SQLite / MySQL / MongoDB** | **Unsupported** | Blocked intentionally—cannot enforce PostgreSQL row-lock & partial-constraint checkout invariants |

### Hosting Providers & Plans

| Hosting Option | Support Tier | Fit & Guidance |
|---|---|---|
| **Vercel (Frontend) + Render (Django API + 5-min Cron)** | **Native Support** | IaC included in [`frontend/vercel.json`](frontend/vercel.json) and [`render.yaml`](render.yaml) |
| **Hostinger KVM VPS / DigitalOcean Droplet / AWS EC2 / Docker** | **Requires Configuration** | Full Linux/SSH support for Gunicorn/Uvicorn + Nginx/Caddy + cron reaper |
| **Railway / Fly.io / Cloud Run** | **Requires Configuration** | Compatible with Django WSGI/ASGI + scheduled cron |
| **Hostinger Shared / Premium Web Hosting (PHP / cPanel)** | **Unsupported (Backend)** | Shared PHP plans cannot run persistent Django 5.2 processes; use Render/Railway or upgrade to KVM VPS |

---

## Environment Variables Summary

Templates are provided in [`.env.example`](.env.example), [`backend/.env.example`](backend/.env.example), and [`frontend/.env.example`](frontend/.env.example).

| Variable | Location | Required | Purpose |
|---|---|---|---|
| `SECRET_KEY` | `backend/.env` | Yes | `>= 50` random characters in production (`DEBUG=False`) |
| `DEBUG` | `backend/.env` | Yes | `True` in local dev; `False` in staging/production |
| `ADMIN_URL` | `backend/.env` | Yes | Secret non-default admin path (e.g., `ops-portal-9f4c2a/`; never `admin/`) |
| `DATABASE_URL` | `backend/.env` | Yes | PostgreSQL runtime connection string (`?sslmode=require` on cloud) |
| `DIRECT_DATABASE_URL` | `backend/.env` | Recommended | Unpooled PostgreSQL URL used automatically for `migrate` and `pytest` |
| `ALLOWED_HOSTS` / `FRONTEND_ORIGIN` / `CORS_ALLOWED_ORIGINS` | `backend/.env` | Yes | Exact hostnames and frontend origin for CORS + CSRF + `Origin` pinning |
| `STORE_CURRENCY` / `PAYMENT_PROVIDER` | `backend/.env` | Yes | Defaults to `INR` and `RAZORPAY` |
| `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` / `RAZORPAY_WEBHOOK_SECRET` | `backend/.env` | For Gateway Checkout | Razorpay credentials (`0.00` 100%-coupon orders work without keys) |
| `CLOUDINARY_CLOUD_NAME` / `CLOUDINARY_API_KEY` / `CLOUDINARY_API_SECRET` | `backend/.env` | For File Uploads | Enables 5-stage verified Admin image uploads |
| `VITE_API_URL` / `VITE_RAZORPAY_KEY_ID` | `frontend/.env` | Yes (Public Only) | Backend origin without `/api` suffix + public Razorpay key ID (**never** secrets) |

---

## Testing, Security & Build Verification

```bash
# 1. Backend tests & security checks (138 tests — on Windows use .\.venv\Scripts\python.exe)
python backend/manage.py check
python backend/manage.py makemigrations --check --dry-run
DEBUG=False python backend/manage.py check --deploy --fail-level WARNING
cd backend && python -m pytest
python -m pip_audit

# 2. Frontend typecheck, unit/integration tests (21 tests) & production bundle
cd frontend
npm run typecheck
npm test
npm run build
npm audit --audit-level=high --omit=dev
```

---

## Deployment & Complete Documentation Index

- **AI Onboarding Suite:** [`docs/ai/ONBOARDING.md`](docs/ai/ONBOARDING.md) • [`QUESTIONNAIRE.md`](docs/ai/QUESTIONNAIRE.md) • [`COMPATIBILITY_MATRIX.md`](docs/ai/COMPATIBILITY_MATRIX.md) • [`CUSTOMIZATION_RULES.md`](docs/ai/CUSTOMIZATION_RULES.md) • [`EXECUTION_WORKFLOW.md`](docs/ai/EXECUTION_WORKFLOW.md) • [`VALIDATION_CHECKLIST.md`](docs/ai/VALIDATION_CHECKLIST.md)
- **System & Developer Docs:** [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) • [`INSTALLATION.md`](docs/INSTALLATION.md) • [`CUSTOMIZATION.md`](docs/CUSTOMIZATION.md) • [`BUSINESS_CONFIGURATION.md`](docs/BUSINESS_CONFIGURATION.md) • [`DATABASE.md`](docs/DATABASE.md) • [`DEPLOYMENT.md`](docs/DEPLOYMENT.md) • [`API.md`](docs/API.md) • [`FEATURES.md`](docs/FEATURES.md) • [`TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)
- **Admin Panel Docs:** [`docs/admin/OVERVIEW.md`](docs/admin/OVERVIEW.md) • [`FEATURES.md`](docs/admin/FEATURES.md) • [`USER_GUIDE.md`](docs/admin/USER_GUIDE.md) • [`WORKFLOW.md`](docs/admin/WORKFLOW.md) • [`ROLES_AND_PERMISSIONS.md`](docs/admin/ROLES_AND_PERMISSIONS.md) • [`CUSTOMIZATION.md`](docs/admin/CUSTOMIZATION.md) • [`TROUBLESHOOTING.md`](docs/admin/TROUBLESHOOTING.md)
- **Governance:** [`CONTRACTS.md`](CONTRACTS.md) • [`CONTRIBUTING.md`](CONTRIBUTING.md) • [`SECURITY.md`](SECURITY.md) • [`CHANGELOG.md`](CHANGELOG.md) • [`LICENSE`](LICENSE)

---

## Contributing & License

- Contributions are welcome! Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md) before submitting pull requests.
- Released under the **[MIT License](LICENSE)** (`Copyright (c) 2026 Shreyash Kotian`). Product demo images in `frontend/public/products/` are redistributed under the MIT License ([`LICENSE-MIT.txt`](frontend/public/products/LICENSE-MIT.txt)).

---

## Original Author Credits

Architected and engineered by **Shreyash Kotian (`ShreyashK`)**:
- **Portfolio:** https://shreyashkotian.vercel.app
- **LinkedIn:** https://www.linkedin.com/in/shreyashkotian
- **Code360:** https://www.naukri.com/code360/profile/9a5d3fa0-9066-49ff-bafb-f97b25cacc33
