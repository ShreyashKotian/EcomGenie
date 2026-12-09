---
description: "Activate when implementing or auditing authentication, CSRF/CORS, RBAC/IDOR, file uploads, atomic checkout locking, payment webhooks, CSP headers, or dependency/secret hygiene."
trigger: model_decision
---

# Security Hardening & OWASP Audit Checklist

Verify every security-sensitive change against these non-negotiable invariants:

1. **Session, Cookie & CSRF Boundary:**
   - Refresh JWT is `HttpOnly; SameSite=Lax` (`Secure` in prod), scoped to `/api/auth/` (Option A `Domain=.yourdomain.com`) or `__Host-refresh_token` (`Path=/`, `CSRF_COOKIE_DOMAIN=None` under Option B).
   - Cookie-authenticated DRF POST views (`/api/auth/token/refresh/`, `/api/auth/logout/`) enforce `@method_decorator(csrf_protect, name="dispatch")` AND strict `request.headers.get("Origin") == settings.FRONTEND_ORIGIN` equality (sibling subdomains under `.yourdomain.com` must be rejected).
   - Logout blacklists refresh `jti`, clears cookie, and emits `Clear-Site-Data: "cookies", "storage", "cache"`.

2. **Brute-Force & Rate-Limit Spoof Resistance:**
   - `AXES_USERNAME_FORM_FIELD = "email"` matches `User.USERNAME_FIELD = "email"`; login after 5 failed attempts with a valid password must return `401`/`403`.
   - `EdgeScopedRateThrottle` never trusts raw `HTTP_X_FORWARDED_FOR` when `NUM_PROXIES is None`. If `XFF` mode is explicitly configured on non-Cloudflare proxies, `REST_FRAMEWORK["NUM_PROXIES"] = k + 1` must pair with `AXES_IPWARE_PROXY_COUNT = k` and `IPWARE_STRICT = False`.

3. **Authorization (IDOR) & Admin 2FA:**
   - User-owned resources (`Cart`, `CartItem`, `Order`) filter `get_queryset()` by `request.user` AND enforce `IsOwner` object permissions.
   - Django Admin runs at secret `os.environ["ADMIN_URL"]` using `EnforceOTPAdminSite` (`CustomAdminConfig.default_site`) without weakening `super().has_permission(request)`.

4. **Financial, Concurrency & Webhook Integrity:**
   - Ignore all client-sent prices, discounts, and currencies. Lock `Cart`, sorted `ProductVariant` rows (`of=('self',)`), and `Coupon` inside Phase A `transaction.atomic()`; invoke Stripe/Razorpay strictly outside DB locks in Phase B.
   - Verify webhooks against raw `request.body` (`Stripe-Signature` via `construct_event`; `X-Razorpay-Signature` via `RAZORPAY_WEBHOOK_SECRET`), verify minor-unit amount + currency match, and deduplicate via `WebhookEvent(provider, event_id)`.

5. **Media, CSP & Supply Chain:**
   - Enforce 5 MB cap, `{.jpg, .jpeg, .png, .webp}` extension, `python-magic` MIME (reject `image/svg+xml`), `Image.MAX_IMAGE_PIXELS = 16_777_216`, and Pillow `verify()` + fresh buffer re-encode.
   - `POST /api/csp-reports/` caps raw `request.body <= 16_384` bytes before JSON parsing and accepts `application/reports+json` and `application/csp-report`.
   - Pre-release gates: `python manage.py check --deploy`, `pip-audit`, and `npm audit --audit-level=high --omit=dev` must exit `0`.
