# EcomSite Shared System Contracts (`CONTRACTS.md`)

> **Owner:** Senior Fullstack Manager ONLY (`team-*` subagents have read-only access).  
> **Rule:** Any schema, payload, status-code, cookie, or env-key change MUST be updated here *before* spawning builders, and dependent teams must be notified immediately.

---

## 1. Repository Layout & Naming Conventions

- **Monorepo Layout:**
  - `backend/` — Django 5.2 LTS project (`config/` + `apps/{core,accounts,catalog,orders,payments,assistant}/`)
  - `frontend/` — React + TypeScript + Vite SPA (`src/{components,pages,stores,hooks,lib,types,styles}/` + `vercel.json`)
- **JSON & Code Casing:**
  - **REST API JSON Payloads & Query Params:** `snake_case` (matching DRF serializers & `django-filter` query params).
  - **Python / Django ORM:** `snake_case` fields/functions, `PascalCase` classes, `UPPER_SNAKE_CASE` TextChoices values (`PENDING`, `PAID`, `STRIPE`, `RAZORPAY`).
  - **TypeScript / React:** `PascalCase` components/types, `camelCase` local variables/store actions, exact `snake_case` interface fields at the wire boundary (`src/types/api.ts`).
- **URL Convention (`VITE_API_URL`):**
  - `VITE_API_URL` is strictly the **origin without trailing slash or `/api` suffix** (e.g., `http://localhost:8000` in local dev, `https://api.yourdomain.com` in Option A prod, or `""` in Option B Vercel same-origin proxy).
  - Every API request path in `frontend/src/**` starts with `/api/...` (with trailing slash matching Django `APPEND_SLASH`).

---

## 2. Database Types & Constraint Invariants

| Domain Rule | Type / Constraint Specification |
|---|---|
| **Primary Keys** | `UUIDField(primary_key=True, default=uuid.uuid4, editable=False)` on all domain entities (`User`, `SavedAddress`, `Category`, `Product`, `ProductVariant`, `Cart`, `CartItem`, `Coupon`, `CouponRedemption`, `Order`, `OrderItem`, `Payment`, `WebhookEvent`, `StoreSettings`, `ContactInquiry`, `ChatSession`, `ChatMessage`). |
| **Saved Default Address** | `SavedAddress` (`accounts.SavedAddress`): `UniqueConstraint(fields=["user"], condition=Q(is_default=True), name="uniq_default_saved_address_per_user")`; max `20` saved addresses per user enforced at API layer. |
| **Store Settings Singleton** | `StoreSettings.singleton_key = CharField(max_length=16, unique=True, default="default", editable=False)`; accessed via `StoreSettings.get_solo()`. Hex colors (`primary_color`, `accent_color`) must match `^#[0-9a-fA-F]{6}$`; external URLs in `social_links`, `google_maps_url`, and `author_*_url` must be `https://...` (or blank). |
| **Catalog & Order Money** | `DecimalField(max_digits=10, decimal_places=2)` serialized as fixed 2-decimal string `"49.99"` in JSON (`COERCE_DECIMAL_TO_STRING = True`). **Never** `FloatField`. |
| **Gateway Minor Units** | `Payment.amount_minor = BigIntegerField()` (integer cents for USD or paise for INR). |
| **Timestamps** | Timezone-aware UTC (`USE_TZ = True`), ISO-8601 strings in JSON (`"2026-12-10T00:00:00Z"`). |
| **Variant Uniqueness** | `UniqueConstraint(fields=["product", "size", "color"], name="uniq_variant_product_size_color")` + `sku` (`unique=True`). |
| **Cart Constraints** | `UniqueConstraint(fields=["cart", "variant"], name="uniq_cart_variant")` + `CheckConstraint(condition=Q(quantity__gte=1), name="chk_cart_qty_gte_1")`. |
| **Order Idempotency** | `UniqueConstraint(fields=["user", "idempotency_key"], condition=Q(idempotency_key__isnull=False) & ~Q(idempotency_key=""), name="uniq_order_user_idempotency_key")`. Normalize blank/missing header to `None`. |
| **Single-Use Coupon** | `UniqueConstraint(fields=["coupon", "user"], condition=Q(is_single_use_coupon=True), name="uniq_single_use_coupon_user")`. |
| **Webhook Dedup** | `UniqueConstraint(fields=["provider", "event_id"], name="uniq_webhook_provider_event")`. |

---

## 3. Standard Error & Pagination Envelopes

### 3.1 Standard Error Envelope (Custom DRF `exception_handler`)
All `4xx`/`5xx` API responses return a normalized JSON object:
```json
{
  "error": {
    "code": "validation_error | authentication_failed | permission_denied | not_found | conflict | throttled | bad_gateway",
    "message": "Human-readable summary safe for UI display.",
    "fields": {
      "email": ["User with this email already exists."]
    }
  }
}
```
*(When non-field errors occur, `"fields"` defaults to `{}`.)*

### 3.2 Standard Paginated List Envelope (`PAGE_SIZE = 20`)
```json
{
  "count": 42,
  "next": "https://api.yourdomain.com/api/products/?page=2",
  "previous": null,
  "results": []
}
```

---

## 4. Auth, Session, CSRF & RBAC Flow

1. **Roles & Permissions:**
   - **Anonymous (`AllowAny`):** Browse categories/products, manage local Zustand guest cart (`ecom_guest_cart`), bootstrap CSRF, register/login, submit CSP reports, payment webhooks (signature-authenticated).
   - **Customer (`IsAuthenticated` + `IsOwner`):** Server-persisted `Cart`, guest cart merge, coupon preview, atomic checkout, own `Order` list/detail (`Order.objects.filter(user=request.user)`).
   - **Staff / Superuser (`is_staff=True` + TOTP 2FA `is_verified()`):** Secret Django Admin (`/<ADMIN_URL>/`) via `EnforceOTPAdminSite` + 5-stage verified Cloudinary product image upload.
2. **Token & Cookie Contract:**
   - **Access JWT (`10 min`):** Returned in JSON `{ "access": "<jwt>", ... }`. Stored strictly in non-persisted Zustand memory (`useAuthStore`). Sent as `Authorization: Bearer <jwt>`.
   - **Refresh JWT (`7 days`, single-use rotated + blacklisted):** Set ONLY via cookie:
     - **Option A (Custom subdomains / local dev `localhost`):** Cookie name `refresh_token`, `HttpOnly; SameSite=Lax; Path=/api/auth/` (`Secure=True` when `not DEBUG`, `Domain` from `SESSION_COOKIE_DOMAIN` / `CSRF_COOKIE_DOMAIN` if configured).
     - **Option B (Vercel same-origin rewrite, `CSRF_COOKIE_DOMAIN=None` in prod):** Cookie name `__Host-refresh_token` (`HttpOnly; Secure; SameSite=Lax; Path=/`).
   - **CSRF + Origin Pinning:** `GET /api/auth/csrf/` sets `csrftoken` and returns `{ "csrf_token": "<token>" }`. `POST /api/auth/token/refresh/` and `POST /api/auth/logout/` require valid `X-CSRFToken` (`@method_decorator(csrf_protect, name="dispatch")`) AND exact `request.headers.get("Origin") == settings.FRONTEND_ORIGIN`.
   - **`AUTH_BYPASS_PATHS` (Frontend 401 Interceptor Skip List):** `["/api/auth/token/refresh/", "/api/auth/login/", "/api/auth/register/", "/api/auth/csrf/"]` (password reset deferred post-Milestone 3).

---

## 5. REST API Endpoint Contracts

### 5.1 Auth & Security Endpoints (`/api/auth/*` & `/api/csp-reports/`)

| Method & Path | Auth / Throttle | Request Body / Headers | Success Response |
|---|---|---|---|
| `GET /api/auth/csrf/` | `AllowAny` | — | `200` `{ "csrf_token": "<str>" }` + `Set-Cookie: csrftoken=...` |
| `POST /api/auth/register/` | `AllowAny`, `auth` (`5/min`) | `{ "email": str, "username": str, "password": str, "phone"?: str }` | `201` `{ "access": str, "user": UserDTO }` + `Set-Cookie: refresh_token` |
| `POST /api/auth/login/` | `AllowAny`, `auth` (`5/min`), `django-axes` | `{ "email": str, "password": str }` | `200` `{ "access": str, "user": UserDTO }` + `Set-Cookie: refresh_token` |
| `POST /api/auth/token/refresh/` | Refresh cookie + `csrf_protect` + `Origin` pin | Header `X-CSRFToken: <token>` | `200` `{ "access": str }` + rotated `Set-Cookie: refresh_token` |
| `POST /api/auth/logout/` | Refresh cookie + `csrf_protect` + `Origin` pin | Header `X-CSRFToken: <token>` | `204` (blacklists refresh token, clears cookie, `Clear-Site-Data: "cookies", "storage", "cache"`) |
| `GET /api/auth/me/` | `IsAuthenticated` | Header `Authorization: Bearer <jwt>` | `200` `UserDTO`: `{ "id": uuid, "email": str, "username": str, "phone": str, "is_staff": bool }` |
| `POST /api/csp-reports/` | `AllowAny` (`auth=[]`), `csp_report` (`30/min`) | `application/reports+json`, `application/csp-report`, or `application/json` (`<= 16 KB` raw body; `413` if larger) | `204 No Content` |

### 5.2 Catalog Endpoints (`/api/categories/*` & `/api/products/*`)

| Method & Path | Auth | Query Params / Body | Success Response |
|---|---|---|---|
| `GET /api/categories/` | `AllowAny` | — (only `is_active=True`) | `200` `Array<{ "id": uuid, "name": str, "slug": str, "parent": uuid \| null }>` |
| `GET /api/products/` | `AllowAny` | `?category=<slug>&min_price=<num>&max_price=<num>&search=<str>&ordering=<base_price\|-base_price\|-created_at>&page=<int>` | `200` Paginated `ProductListItemDTO`: `{ "id": uuid, "title": str, "slug": str, "category": { "name": str, "slug": str }, "base_price": "49.99", "primary_image_url": str, "in_stock": bool }` |
| `GET /api/products/<slug>/` | `AllowAny` | — (only `is_active=True` product + active variants) | `200` `ProductDetailDTO`: `{ "id": uuid, "title": str, "slug": str, "description": str, "category": { "id": uuid, "name": str, "slug": str }, "base_price": "49.99", "primary_image_url": str, "gallery_images": Array<str>, "variants": Array<{ "id": uuid, "sku": str, "size": str, "color": str, "price": "49.99", "stock": int, "image_url": str }> }` |

### 5.3 Cart & Coupon Preview Endpoints (`/api/cart/*` & `/api/coupons/*`)

| Method & Path | Auth | Request Body | Success Response |
|---|---|---|---|
| `GET /api/cart/` | `IsAuthenticated` + `IsOwner` | — | `200` `CartDTO`: `{ "id": uuid, "updated_at": iso, "subtotal_amount": "99.98", "items": Array<{ "id": uuid, "variant_id": uuid, "product_title": str, "product_slug": str, "primary_image_url": str, "sku": str, "size": str, "color": str, "unit_price": "49.99", "available_stock": int, "quantity": int, "line_total": "99.98" }> }` |
| `POST /api/cart/items/` | `IsAuthenticated` + `IsOwner` | `{ "variant_id": uuid, "quantity": int (>=1) }` (upserts/increments capped by live stock) | `200` / `201` `CartDTO` |
| `PATCH /api/cart/items/<uuid:item_id>/` | `IsAuthenticated` + `IsOwner` | `{ "quantity": int (>=1) }` | `200` `CartDTO` |
| `DELETE /api/cart/items/<uuid:item_id>/` | `IsAuthenticated` + `IsOwner` | — | `200` `CartDTO` |
| `POST /api/cart/merge/` | `IsAuthenticated` + `IsOwner` | `{ "items": Array<{ "variant_id": uuid, "quantity": int (>=1) }> }` (merges guest cart on login, clamping to available stock) | `200` `CartDTO` |
| `POST /api/coupons/validate/` | `IsAuthenticated` | `{ "code": str, "subtotal_amount"?: str }` (computes against server cart subtotal; read-only preview, no lock/redemption) | `200` `{ "code": str, "discount_type": "PERCENT\|FIXED", "discount_value": "10.00", "discount_amount": "10.00", "total_after_discount": "89.98" }` |

### 5.4 Checkout, Orders & Webhooks (`/api/checkout/`, `/api/orders/*`, `/api/payments/*`)

| Method & Path | Auth / Throttle | Request Body / Headers | Success Response |
|---|---|---|---|
| `POST /api/checkout/` | `IsAuthenticated`, `checkout` (`10/min`) | Header `Idempotency-Key?: <str<=64>`<br>Body: `{ "shipping_address": { "full_name": str, "line1": str, "line2"?: str, "city": str, "state": str, "postal_code": str, "country": str, "phone": str }, "coupon_code"?: str, "items"?: Array<{ "variant_id": uuid, "quantity": int }> }` *(defaults to `request.user.cart` items if `items` omitted; ignores any client prices/currency)* | `201` `{ "order": OrderDetailDTO, "payment_session": null \| { "provider": "STRIPE"\|"RAZORPAY", "provider_order_id": str, "amount_minor": int, "currency": str, "client_secret"?: str, "razorpay_key_id"?: str } }` *(`payment_session` is `null` when 100% coupon yields `$0.00` `PAID` order; `409 Conflict` on out-of-stock)* |
| `GET /api/orders/` | `IsAuthenticated` + `IsOwner` | `?page=<int>` | `200` Paginated `OrderSummaryDTO`: `{ "id": uuid, "order_number": str, "status": str, "total_amount": "89.98", "currency": str, "created_at": iso, "expires_at": iso }` |
| `GET /api/orders/<uuid:pk>/` | `IsAuthenticated` + `IsOwner` | — | `200` `OrderDetailDTO`: `{ "id": uuid, "order_number": str, "status": "PENDING\|PAID\|FAILED\|SHIPPED\|CANCELLED\|REFUNDED", "subtotal_amount": str, "discount_amount": str, "total_amount": str, "currency": str, "coupon_code": str \| null, "shipping_address": object, "expires_at": iso, "created_at": iso, "items": Array<{ "id": uuid, "variant_id": uuid, "sku_snapshot": str, "title_snapshot": str, "unit_price_snapshot": str, "quantity": int }>, "payment_status": str \| null }` |
| `POST /api/payments/webhook/stripe/` | `AllowAny` (`auth=[]`, `@csrf_exempt`) | Raw `request.body` + `Stripe-Signature` | `200` `{ "status": "ok" }` (`400` on invalid signature) |
| `POST /api/payments/webhook/razorpay/` | `AllowAny` (`auth=[]`, `@csrf_exempt`) | Raw `request.body` + `X-Razorpay-Signature` | `200` `{ "status": "ok" }` (`400` on invalid signature) |
| `POST /api/payments/webhook/` | `AllowAny` (`auth=[]`, `@csrf_exempt`) | Compatibility router requiring mutually exclusive `Stripe-Signature` XOR `X-Razorpay-Signature` | `200` `{ "status": "ok" }` (`400` if ambiguous/invalid) |

### 5.5 Store Configuration & Customer Inquiry Endpoints (`/api/site-config/` & `/api/contact/`)

| Method & Path | Auth / Throttle | Request Body | Success Response |
|---|---|---|---|
| `GET /api/site-config/` | `AllowAny` | — | `200` `SiteConfigDTO`: `{ "brand_name": str, "tagline": str, "short_description": str, "logo_text": str, "logo_url": str, "primary_color": "#RRGGBB", "accent_color": "#RRGGBB", "currency_code": str, "currency_symbol": str, "country_name": str, "hero_eyebrow": str, "hero_headline": str, "hero_subtitle": str, "hero_primary_cta_label": str, "hero_secondary_cta_label": str, "about_headline": str, "about_intro": str, "about_story": str, "established_year": int \| null, "founder_name": str, "founder_role": str, "founder_quote": str, "about_mission": str, "about_vision": str, "about_values": Array<{ "title": str, "description": str }>, "why_choose_us": Array<{ "title": str, "description": str }>, "achievements": Array<{ "label": str, "value": str }>, "official_email": str, "support_email": str, "support_phone": str, "whatsapp_number": str, "is_online_only": bool, "physical_address": str, "operating_hours": str, "support_hours_note": str, "google_maps_url": str, "enable_contact_form": bool, "social_links": Record<string, string>, "footer_copyright_name": str, "footer_note": str, "show_payment_icons": bool, "supported_payment_methods": Array<str>, "show_author_credit": bool, "author_name": str, "author_url": str, "author_linkedin_url": str, "author_code360_url": str, "seo_title": str, "seo_description": str, "shipping_notice": str, "policies": { "privacy": str, "terms": str, "shipping": str, "refund": str }, "updated_at": iso }` |
| `POST /api/contact/` | `AllowAny` (`auth=[]`), `contact` (`5/min`) | `{ "full_name": str, "email": str, "phone"?: str, "subject": str, "message": str, "website"?: str }` *(honeypot `website` must be empty; returns `400` if populated or if `enable_contact_form` is `False`)* | `201` `{ "id": uuid, "message": str }` |

### 5.6 Saved Shipping Address Book Endpoints (`/api/auth/addresses/*`)

| Method & Path | Auth | Request Body | Success Response |
|---|---|---|---|
| `GET /api/auth/addresses/` | `IsAuthenticated` (`IsOwner` scoped queryset) | — | `200` `Array<SavedAddressDTO>`: `[{ "id": uuid, "label": str, "full_name": str, "line1": str, "line2": str, "city": str, "state": str, "postal_code": str, "country": str, "phone": str, "is_default": bool, "created_at": iso, "updated_at": iso }]` *(ordered by `-is_default`, `-updated_at`)* |
| `POST /api/auth/addresses/` | `IsAuthenticated` | `{ "label"?: str, "full_name": str, "line1": str, "line2"?: str, "city": str, "state": str, "postal_code": str, "country": str, "phone": str, "is_default"?: bool }` *(first saved address automatically defaults to `is_default: true`; max `20` per user)* | `201` `SavedAddressDTO` |
| `PATCH /api/auth/addresses/<uuid:pk>/` | `IsAuthenticated` + `IsOwner` | Partial `SavedAddress` fields *(updating `is_default: true` atomically clears prior default for `request.user`)* | `200` `SavedAddressDTO` (`404` for non-owned IDs) |
| `DELETE /api/auth/addresses/<uuid:pk>/` | `IsAuthenticated` + `IsOwner` | — *(if deleting default address, promotes most recently updated remaining address to default)* | `204 No Content` (`404` for non-owned IDs) |

---

## 6. Required `.env.example` Keys

### 6.1 `backend/.env.example`
```dotenv
DEBUG=False
SECRET_KEY=replace-with-at-least-50-cryptographically-random-characters
ALLOWED_HOSTS=localhost,127.0.0.1,api.yourdomain.com
CORS_ALLOWED_ORIGINS=http://localhost:5173,https://www.yourdomain.com
FRONTEND_ORIGIN=http://localhost:5173
CSRF_COOKIE_DOMAIN=
ADMIN_URL=ops-portal-change-me/
SECURE_HSTS_SECONDS=31536000

# Neon PostgreSQL (?sslmode=require mandatory in staging/prod)
DATABASE_URL=postgresql://user:password@ep-example-pooler.region.aws.neon.tech/ecom_db?sslmode=require
DIRECT_DATABASE_URL=postgresql://user:password@ep-example.region.aws.neon.tech/ecom_db?sslmode=require
DB_CONN_MAX_AGE=300

# Store Currency & Active Payment Provider Adapter (Razorpay INR Primary MVP)
STORE_CURRENCY=INR
PAYMENT_PROVIDER=RAZORPAY

# Cloudinary (Server-Proxied Validated Uploads)
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=

# Stripe
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=

# Razorpay
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=

# Optional Reverse-Proxy XFF Calibration (Leave unset behind Cloudflare)
AXES_IPWARE_PROXY_COUNT=
NUM_PROXIES=
```

### 6.2 `frontend/.env.example`
```dotenv
# PUBLIC ONLY — Never place secrets in VITE_* variables
VITE_API_URL=http://localhost:8000
VITE_PAYMENT_PROVIDER=RAZORPAY
VITE_RAZORPAY_KEY_ID=rzp_test_replace_me
VITE_STRIPE_PUBLISHABLE_KEY=pk_test_optional_future
```
