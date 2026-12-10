# Technology, Hosting & Feature Compatibility Matrix (`docs/ai/COMPATIBILITY_MATRIX.md`)

Use this verified compatibility reference when evaluating user requirements during [`QUESTIONNAIRE.md`](QUESTIONNAIRE.md). **Never advertise unimplemented integrations as ready-to-use features.**

### Classification Legend
- **Native Support** — Implemented and verified in the codebase with automated tests.
- **Requires Configuration** — Supported by the architecture once environment variables, DNS, or external service accounts are configured.
- **Requires Development** — Compatible with the Django + React architecture, but requires writing new adapter/model/UI code.
- **Unsupported** — Incompatible with core project invariants or hosting runtime requirements.

---

## 1. Databases

| Database / Provider | Classification | Technical Reality & Guidance |
|---|---|---|
| **Neon Serverless PostgreSQL** | **Native Support** | Primary tested target (`DATABASE_URL` pooled + `DIRECT_DATABASE_URL` unpooled for DDL/migrations, `sslmode=require`, `DISABLE_SERVER_SIDE_CURSORS=True`). |
| **PostgreSQL 15+ (Local, Render, Railway, RDS, Cloud SQL, VPS)** | **Native Support** | Works natively via `DATABASE_URL` (`psycopg2-binary` on Windows, `psycopg[binary]` v3 on Linux/macOS). Set `DB_SSL_REQUIRE=False` only for local `localhost` Postgres without TLS. |
| **Supabase (PostgreSQL Connection String)** | **Requires Configuration** | Works via Supabase's standard PostgreSQL Transaction Pooler (`DATABASE_URL`) + Session/Direct URL (`DIRECT_DATABASE_URL`). Supabase Auth/RLS SDKs are not used (Django ORM manages schema & auth). |
| **SQLite** | **Unsupported** | Explicitly blocked in `backend/config/settings.py` because SQLite lacks PostgreSQL `select_for_update(of=('self',))` row-level locking required by the zero-oversell atomic checkout engine. |
| **MySQL / MariaDB** | **Unsupported** | Incompatible with PostgreSQL conditional partial `UniqueConstraint` semantics and `select_for_update(of=...)` behavior used across `orders` and `payments`. |
| **MongoDB / NoSQL** | **Unsupported** | Incompatible with Django relational ORM transactions, foreign keys, and ACID stock locking. |

---

## 2. Hosting Providers & Specific Plans

| Provider & Plan Type | Classification | What Runs Where & Critical Plan Limits |
|---|---|---|
| **Vercel (Frontend SPA) + Render (Django API + Cron)** | **Native Support** | IaC included out of the box: [`frontend/vercel.json`](../../frontend/vercel.json) (SPA rewrites + enforced CSP/Trusted Types) and [`render.yaml`](../../render.yaml) (Gunicorn/Uvicorn web service + pre-deploy `migrate` + 5-min `expire_stale_pending_orders` cron). *Note: Render Free web services spin down on inactivity; Render Starter ($7/mo) + Cron ($1/mo) recommended for zero cold starts.* |
| **Vercel / Netlify / Cloudflare Pages (Frontend Only)** | **Requires Configuration** | Hosts the Vite React static bundle (`frontend/dist`). Must be paired with a Python WSGI/ASGI backend host (Render, Railway, Fly.io, Cloud Run, or VPS). |
| **Railway / Fly.io / DigitalOcean App Platform** | **Requires Configuration** | Supports Django Gunicorn/Uvicorn + PostgreSQL + scheduled cron reaper (`python backend/manage.py expire_stale_pending_orders` every 5 minutes). |
| **Hostinger KVM VPS / DigitalOcean Droplet / AWS EC2 / Hetzner VPS / Docker** | **Requires Configuration** | Full SSH + Linux root access supports Python 3.12, Gunicorn/Uvicorn, Nginx/Caddy reverse proxy, systemd timer/cron for `expire_stale_pending_orders`, and local or managed PostgreSQL. |
| **Hostinger Shared / Premium / Business Web Hosting (PHP/hPanel)** | **Unsupported (for Django Backend)** | Shared PHP/cPanel/hPanel plans **cannot** run persistent Django 5.2 ASGI/WSGI servers, custom Python C-extensions (`libmagic`/`Pillow`), or 5-minute Django management crons reliably. *(Can host static `frontend/dist` only, or upgrade to **Hostinger KVM VPS** / pair with **Render**.)* |
| **AWS (ECS/App Runner + CloudFront + RDS) / Google Cloud (Cloud Run + Cloud SQL)** | **Requires Configuration** | Production-compatible via containerization; configure `NUM_PROXIES` & `AXES_IPWARE_PROXY_COUNT` accurately per reverse-proxy hop count. |

---

## 3. Payment Gateways

| Payment Method / Gateway | Classification | Technical Details |
|---|---|---|
| **Razorpay (UPI, Credit/Debit Cards, NetBanking, Wallets)** | **Native Support** | `RazorpayProvider` implemented end-to-end (`backend/apps/payments/providers.py`, `frontend/src/lib/razorpay.ts`), raw-body `X-Razorpay-Signature` HMAC-SHA256 webhook verification, idempotent `WebhookEvent` log, and late-payment auto-refund on expired orders. Requires `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, and `VITE_RAZORPAY_KEY_ID`. |
| **100% Coupon / Zero-Total Orders (`0.00`)** | **Native Support** | Atomically settles `Order.Status.PAID` in Phase A without external gateway calls. |
| **Stripe** | **Requires Development** | `PaymentProvider` interface, `STRIPE_*` env vars, Trusted Types script allowlist (`https://js.stripe.com`), and `/api/payments/webhook/stripe/` route are pre-scaffolded, but `StripeProvider` methods currently raise `NotImplementedError` until `stripe` SDK logic and Elements UI are implemented. |
| **Cash on Delivery (COD) / Manual Bank Transfer** | **Requires Development** | Requires adding a `COD` checkout branch (`Order.Status.PENDING_COD` without 15-minute TTL auto-cancellation) and admin cash-collection confirmation action. |
| **PayPal / PhonePe / Cashfree / PayU** | **Requires Development** | Implementable cleanly by adding a new `PaymentProvider` subclass in `backend/apps/payments/providers.py` + webhook signature verifier. |

---

## 4. Media Storage, Auth & Email Services

| Subsystem | Classification | Technical Details |
|---|---|---|
| **Hybrid JWT + `HttpOnly` Rotating Cookie Auth + Argon2 + `django-axes`** | **Native Support** | 10m in-memory access token, 7d `HttpOnly; SameSite=Lax` (`__Host-` under same-origin HTTPS) refresh cookie, `csrf_protect` + `Origin` pin, 5-attempt lockout. |
| **Staff TOTP 2FA (`django-two-factor-auth` + `django-otp`)** | **Native Support** | Enforced on all Admin Panel routes via `EnforceOTPAdminSite` at secret `ADMIN_URL`. |
| **Local Public `.webp` Product Assets (`frontend/public/products/`)** | **Native Support** | 134 MIT-licensed `.webp` multi-angle studio images work offline/locally with zero cloud keys. |
| **Cloudinary Server-Proxied Product Uploads** | **Requires Configuration** | 5-stage validated upload pipeline (`<=5MB`, `python-magic` MIME check, Pillow re-encode -> Cloudinary) works immediately once `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` are set in `backend/.env`. |
| **AWS S3 / Cloudflare R2 Media Uploads** | **Requires Development** | Requires swapping `upload_reencoded_product_image` in `backend/apps/catalog/validators.py` from Cloudinary SDK to `boto3`. |
| **Transactional Email (Order Receipts / Password Reset / Contact Alerts)** | **Requires Development** | Contact inquiries save natively to PostgreSQL (`ContactInquiry`). Automated SMTP/Resend/SendGrid emails and self-service password reset flows require configuring `EMAIL_BACKEND` and adding notification tasks/views. |

---

## 5. Storefront & Admin Feature Matrix

| Feature | Status | Location / Notes |
|---|---|---|
| Customer Registration, Sign In, Sign Out, Silent Refresh | **Native Support** | `/api/auth/*`, `AuthPage.tsx`, single-flight `refreshAccessToken()` mutex |
| Hierarchical Categories, Search, Price Filter, Sorting & Pagination | **Native Support** | `/api/categories/`, `/api/products/`, `CatalogPage.tsx` (`20/page`) |
| Multi-Angle PDP Photo Gallery & Per-Variant Photo Switching | **Native Support** | `Product.gallery_images`, `ProductVariant.image_url`, `ProductDetailPage.tsx` |
| Guest Cart (`localStorage`) + Automatic Login Merge + Server Cart | **Native Support** | `guestCartStore.ts`, `POST /api/cart/merge/`, `IsOwner` RBAC |
| Coupon Codes (`PERCENT`/`FIXED`, Min Order, Max Uses, Single-Use/User) | **Native Support** | `POST /api/coupons/validate/` + atomic checkout locking |
| 3-Phase Atomic Checkout + Idempotency Key + 15-Min TTL Stock Reaper | **Native Support** | `POST /api/checkout/`, `expire_stale_pending_orders` |
| Order History & Live Webhook Settlement Polling | **Native Support** | `/orders`, `/orders/:id` (`OrdersPage.tsx`, `OrderDetailPage.tsx`) |
| Centralized Business Settings (`StoreSettings`), About Us, Contact Us & Policies | **Native Support** | `GET /api/site-config/`, `POST /api/contact/`, `/about`, `/contact`, `/policies/:slug`, Unfold **Store Settings** |
| `django-unfold` 2FA Admin Dashboard (KPIs, Low-Stock Alerts, Tabbed Inlines) | **Native Support** | `/{ADMIN_URL}`, `backend/config/admin.py`, `backend/apps/*/admin.py` |
| Customer Password Reset via Email | **Requires Development** | Staff can reset passwords via 2FA Admin; self-service email flow requires SMTP + reset endpoint |
| Wishlist, Product Reviews/Ratings, Newsletter Subscription | **Requires Development** | Not implemented in starter kit |
| Live Shipping Carrier Rates / Tax Engine / PDF Invoices | **Requires Development** | Starter kit captures full shipping address & displays configurable shipping/policy text |
| Multilingual i18n / Live Multi-Currency FX | **Requires Development** | Single primary store currency & English UI out of the box |
| AI Shopping Assistant / Multi-Vendor Marketplace | **Requires Development** | Single-merchant architecture by default |
