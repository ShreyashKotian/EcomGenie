# REST API Reference (`docs/API.md`)

All backend REST endpoints are prefixed with `/api/` (trailing slash required per Django `APPEND_SLASH`) and use `snake_case` JSON fields. Full schema invariants are maintained in [`CONTRACTS.md`](../CONTRACTS.md).

---

## 1. Standard Response Envelopes

### Error Envelope (`4xx` / `5xx`)
```json
{
  "error": {
    "code": "validation_error | authentication_failed | permission_denied | not_found | conflict | throttled | bad_gateway",
    "message": "Human-readable summary safe for UI display.",
    "fields": {
      "email": ["Enter a valid email address."]
    }
  }
}
```

### Paginated List Envelope (`PAGE_SIZE = 20`)
```json
{
  "count": 38,
  "next": "http://localhost:8000/api/products/?page=2",
  "previous": null,
  "results": []
}
```

---

## 2. Authentication & Security Endpoints

| Method & Endpoint | Auth / Rate Limit | Description |
|---|---|---|
| `GET /api/auth/csrf/` | `AllowAny` | Sets `csrftoken` cookie and returns `{ "csrf_token": "..." }` |
| `POST /api/auth/register/` | `AllowAny` (`5/min`) | Creates customer account, sets `HttpOnly` `refresh_token` cookie, returns `{ "access": "<jwt>", "user": UserDTO }` (`201`) |
| `POST /api/auth/login/` | `AllowAny` (`5/min` + `django-axes` 5-attempt lockout) | Authenticates email + password, sets `HttpOnly` `refresh_token` cookie, returns `{ "access": "<jwt>", "user": UserDTO }` (`200`) |
| `POST /api/auth/token/refresh/` | `refresh_token` cookie + `X-CSRFToken` + `Origin == FRONTEND_ORIGIN` | Rotates & blacklists old refresh token, returns `{ "access": "<jwt>" }` (`200`) |
| `POST /api/auth/logout/` | `refresh_token` cookie + `X-CSRFToken` + `Origin == FRONTEND_ORIGIN` | Blacklists refresh token, clears cookie, emits `Clear-Site-Data` (`204`) |
| `GET /api/auth/me/` | `Bearer <jwt>` | Returns current `UserDTO` (`id`, `email`, `username`, `phone`, `is_staff`) |
| `GET / POST /api/auth/addresses/` | `Bearer <jwt>` (`IsOwner`) | Lists (`Array<SavedAddressDTO>`) or saves a customer shipping address (`max 20`, auto-defaults first address) |
| `PATCH / DELETE /api/auth/addresses/<id>/` | `Bearer <jwt>` (`IsOwner`) | Updates/sets default address or deletes owned address (returning `404` for non-owned IDs) |
| `POST /api/csp-reports/` | `AllowAny` (`30/min`, `<= 16 KB` raw body cap) | Logs browser CSP violation reports (`204`; returns `413` if `> 16 KB`) |

---

## 3. Store Configuration & Contact Inquiry Endpoints

| Method & Endpoint | Auth / Rate Limit | Description |
|---|---|---|
| `GET /api/site-config/` | `AllowAny` | Returns singleton `SiteConfigDTO` (branding, theme colors, hero copy, About Us, Contact Us, social links, footer settings, and policy drafts) |
| `POST /api/contact/` | `AllowAny` (`5/min` + `website` honeypot check) | Validates `{ "full_name", "email", "phone"?, "subject", "message", "website"? }`, persists `ContactInquiry`, returns `{ "id": "<uuid>", "message": "..." }` (`201`) |

---

## 4. Catalog Endpoints

| Method & Endpoint | Auth | Query Parameters & Response |
|---|---|---|
| `GET /api/categories/` | `AllowAny` | Active categories list (`id`, `name`, `slug`, `parent`) |
| `GET /api/products/` | `AllowAny` | `?category=<slug>&min_price=<num>&max_price=<num>&search=<q>&ordering=<base_price\|-base_price\|-created_at>&page=<n>` → Paginated `ProductListItemDTO` |
| `GET /api/products/<slug>/` | `AllowAny` | `ProductDetailDTO` including `gallery_images` (`string[]`) and active `variants` (`id`, `sku`, `size`, `color`, `price`, `stock`, `image_url`) |

---

## 5. Cart, Coupons, Checkout, Orders & Webhooks

| Method & Endpoint | Auth / Rate Limit | Description |
|---|---|---|
| `GET /api/cart/` | `Bearer <jwt>` (`IsOwner`) | Returns user's server `CartDTO` with live `available_stock` and `subtotal_amount` |
| `POST /api/cart/items/` | `Bearer <jwt>` (`IsOwner`) | `{ "variant_id": "<uuid>", "quantity": 1 }` — upserts item clamped to live stock |
| `PATCH /api/cart/items/<item_id>/` | `Bearer <jwt>` (`IsOwner`) | `{ "quantity": 2 }` — updates quantity (`>= 1`) |
| `DELETE /api/cart/items/<item_id>/` | `Bearer <jwt>` (`IsOwner`) | Removes cart item and returns updated `CartDTO` |
| `POST /api/cart/merge/` | `Bearer <jwt>` (`IsOwner`) | `{ "items": [{ "variant_id", "quantity" }] }` — merges guest cart upon sign-in |
| `POST /api/coupons/validate/` | `Bearer <jwt>` | `{ "code": "WELCOME10" }` — read-only discount preview against server cart |
| `POST /api/checkout/` | `Bearer <jwt>` (`10/min`, optional `Idempotency-Key` header) | Executes 3-phase atomic stock/coupon reservation and Razorpay order creation (`201`, or `409 Conflict` if out of stock) |
| `GET /api/orders/` | `Bearer <jwt>` (`IsOwner`) | Paginated order history for authenticated customer |
| `GET /api/orders/<order_id>/` | `Bearer <jwt>` (`IsOwner`) | Full `OrderDetailDTO` with immutable item snapshots and `payment_status` |
| `POST /api/payments/webhook/razorpay/` | Raw-body `X-Razorpay-Signature` HMAC | Idempotent payment settlement & late-payment auto-refund handler |
