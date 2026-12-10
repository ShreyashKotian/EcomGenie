# System Architecture (`docs/ARCHITECTURE.md`)

## 1. High-Level Topology

EcomSite separates the customer-facing **React 19 + TypeScript + Vite 6 SPA** (`frontend/`) from the **Django 5.2 LTS + Django REST Framework + `django-unfold` 2FA Operations Backend** (`backend/`), backed by **PostgreSQL** (`Neon` pooled runtime + direct unpooled DDL connections), **Razorpay** payment processing, and optional **Cloudinary** media storage.

![System Architecture](images/architecture.svg)

---

## 2. Monorepo Module Map

```text
EcomSite/
├── AGENTS.md / CLAUDE.md          # AI coding agent instructions (Codex, Antigravity, Claude Code)
├── CONTRACTS.md                   # Canonical API endpoints, DTOs, error envelope & DB constraints
├── render.yaml                    # Render IaC (Django API web service + 5-min TTL reaper cron)
├── scripts/
│   ├── setup.ps1                  # Non-destructive Windows PowerShell setup & verification
│   └── setup.sh                   # Non-destructive macOS/Linux Bash setup & verification
├── backend/
│   ├── config/
│   │   ├── settings.py            # Strict env validation, PostgreSQL-only DB, SimpleJWT, Axes, UNFOLD
│   │   ├── admin.py               # EnforceOTPAdminSite(AdminSiteOTPRequired, UnfoldAdminSite) + KPI callbacks
│   │   ├── apps.py                # CustomAdminConfig re-binding OTP-enforced Unfold site
│   │   └── urls.py                # two_factor URLs, secret /<ADMIN_URL>/, and /api/* routers
│   ├── templates/
│   │   ├── admin/index.html       # Unfold KPI cards + Recent Orders & Low-Stock Alerts tables
│   │   └── two_factor/            # Self-hosted Unfold-styled TOTP 2FA login & enrollment templates
│   └── apps/
│       ├── core/                  # StoreSettings singleton, ContactInquiry, bounded CSP report view, throttling
│       ├── accounts/              # UUID User (email login), hybrid JWT + HttpOnly cookie auth views
│       ├── catalog/               # Category, Product, ProductVariant, filters, 5-stage Cloudinary validator
│       ├── orders/                # Cart, CartItem, Coupon, Order, OrderItem, 3-phase checkout, TTL reaper
│       └── payments/              # Payment, WebhookEvent, PaymentProvider interface & RazorpayProvider
└── frontend/
    ├── vercel.json                # SPA rewrite + enforced CSP, Trusted Types, HSTS, COOP headers
    ├── public/                    # SK favicons + 134 MIT-licensed .webp multi-angle product photos
    └── src/
        ├── lib/                   # Axios single-flight refresh mutex, DOMPurify/URL sanitizers, Trusted Types Razorpay loader
        ├── stores/                # Memory-only authStore, persisted guestCartStore, uiStore
        ├── hooks/                 # TanStack Query hooks (catalog, cart, checkout, orders, site-config)
        ├── components/            # Layout (dynamic header/footer), SkBrandLogo, ProductCard, ResponsiveImage
        └── pages/                 # Home, Catalog, PDP, Cart, Checkout (lazy), Orders, OrderDetail, Auth, About, Contact, Policy
```

---

## 3. Critical Engineering Mechanisms

### 3.1 Hybrid JWT + Rotating `HttpOnly` Refresh Cookie
- **XSS Resilience:** Access tokens (`10m` lifetime) reside only in Zustand memory (`useAuthStore`). No token is ever written to `localStorage`.
- **Single-Flight Silent Refresh:** Concurrent `401` responses share one in-flight `refreshAccessToken()` promise (`frontend/src/lib/api.ts`) so token rotation never races itself.
- **CSRF + Origin Pinning:** `/api/auth/token/refresh/` and `/api/auth/logout/` validate `X-CSRFToken` via Django `csrf_protect` and enforce `request.headers.get("Origin") == settings.FRONTEND_ORIGIN`.

### 3.2 Three-Phase Lock-Isolated Atomic Checkout (`backend/apps/orders/services.py`)
1. **Phase A — Short Atomic Reservation (`transaction.atomic()`):**
   - Locks the user's `Cart`, locks `ProductVariant` rows in deterministic ascending UUID order via `select_for_update(of=('self',))` (preventing deadlocks), locks and validates any `Coupon` (including `CouponRedemption` partial unique constraint for single-use coupons), decrements stock, computes server-side `Decimal` totals, and creates `Order(status=PENDING, expires_at=now+15m)` (or `PAID` immediately when a 100% coupon yields `0.00`).
2. **Phase B — External Payment Session Creation (Strictly Outside DB Locks):**
   - Invokes `RazorpayProvider.create_order()` over HTTPS without holding PostgreSQL row locks or connections.
3. **Phase C — Persist Payment or Compensating Rollback:**
   - On success, saves `Payment(status=CREATED, provider_order_id=...)` and clears the cart.
   - On gateway failure, re-acquires variant/coupon locks in ascending UUID order inside a compensating transaction, restores stock and coupon usage if the order is still `PENDING`, marks the order `FAILED`, and returns `502 bad_gateway`.

### 3.3 Idempotent Raw-Body Webhooks & 15-Minute TTL Reaper
- Webhooks (`/api/payments/webhook/razorpay/`) verify HMAC-SHA256 signatures against raw `request.body`, confirm minor-unit amount and currency parity, and insert `WebhookEvent(provider, event_id)` inside the settlement transaction so duplicate deliveries become safe `200` no-ops.
- `python backend/manage.py expire_stale_pending_orders` runs every 5 minutes (via Render Cron or system cron), cancelling expired `PENDING` orders and restoring reserved stock/coupons. If a late payment settles after expiration, the webhook handler triggers an automatic gateway refund and marks the order `REFUNDED`.

### 3.4 Centralized Business Configuration (`StoreSettings`)
- `StoreSettings.get_solo()` (`apps.core.models.StoreSettings`) serves public store identity, colors, hero copy, About Us, Contact Us, social links, footer preferences, and policy drafts at `GET /api/site-config/`, editable live by 2FA-verified staff in `django-unfold` Admin (`Store Settings`).
