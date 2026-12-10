# Security Policy (`SECURITY.md`)

## Built-In Security Architecture

This starter kit implements defense-in-depth controls aligned with OWASP ASVS across authentication, checkout concurrency, media handling, admin operations, and browser headers:

1. **Hybrid Token & Cookie Session Boundary**
   - `10-minute` access JWTs are stored exclusively in non-persisted JavaScript memory (`frontend/src/stores/authStore.ts`)—never in `localStorage` or `sessionStorage`.
   - `7-day` single-use rotating blacklisted refresh tokens (`rest_framework_simplejwt.token_blacklist`) are delivered via `HttpOnly; SameSite=Lax` cookies (`__Host-refresh_token` under same-origin HTTPS).
   - Cookie-authenticated endpoints (`/api/auth/token/refresh/`, `/api/auth/logout/`) enforce Django `csrf_protect` **and** exact `Origin == settings.FRONTEND_ORIGIN` matching, emitting `Clear-Site-Data` on sign-out.
2. **Brute-Force & Spoof-Resistant Rate Limiting**
   - Passwords use **Argon2** (`Argon2PasswordHasher`) with minimum 10-character validation.
   - `django-axes` locks out `["username", "ip_address"]` pairs for 15 minutes after 5 failed login attempts.
   - `EdgeScopedRateThrottle` ignores spoofable `X-Forwarded-For` headers unless explicit `NUM_PROXIES = AXES_IPWARE_PROXY_COUNT + 1` reverse-proxy pairing is configured.
3. **Non-Default Admin Path & Mandatory Staff TOTP 2FA**
   - Default `/admin/` is unmounted (`404 Not Found`); `settings.py` refuses to boot if `ADMIN_URL` is blank or `"admin"`.
   - `EnforceOTPAdminSite` (`django-two-factor-auth` + `django-otp`) requires `is_staff` + `is_verified()` TOTP authentication and redirects unenrolled staff directly to QR 2FA setup.
4. **3-Phase Lock-Isolated Checkout & Raw-Body Webhook Verification**
   - Server ignores all client-submitted prices, discounts, and currencies.
   - Stock and coupons lock deterministically inside `transaction.atomic()` (`select_for_update(of=('self',))` ordered by PK); external payment gateway HTTP calls run strictly outside DB row locks with automatic compensating rollback on gateway failure.
   - Payment webhooks verify HMAC-SHA256 signatures against raw `request.body`, validate minor-unit totals and currency, deduplicate via `WebhookEvent(provider, event_id)`, and trigger automated refunds if a late payment settles after TTL order expiration.
5. **5-Stage Media Pipeline & Enforced Browser CSP / Trusted Types**
   - Product uploads enforce `<= 5 MB`, `{.jpg, .jpeg, .png, .webp}` extension allowlist, `python-magic` MIME sniffing (rejecting `image/svg+xml`), `<= 4096x4096` decompression-bomb pixel cap, and Pillow `verify()` + fresh buffer re-encode (stripping EXIF/polyglots).
   - `frontend/vercel.json` enforces `Content-Security-Policy`, `require-trusted-types-for 'script'`, `X-Frame-Options: DENY`, `Strict-Transport-Security`, and reports violations to the `<= 16 KB` bounded `POST /api/csp-reports/` endpoint.

---

## Reporting a Vulnerability

- **Do not open a public GitHub issue for security vulnerabilities.**
- Use GitHub's **Private Vulnerability Reporting** ("Report a vulnerability" under the repository's **Security** tab) or contact the maintainer privately via the profile listed in `README.md`.
- Include reproduction steps, affected endpoint/file, and impact assessment.

## Pre-Production Security Checklist for Adopters

Before launching a customized store to real customers:
1. Set `DEBUG=False`, generate a fresh 64-character random `SECRET_KEY`, and set a unique secret `ADMIN_URL`.
2. Ensure `.env` files were never committed and rotate any credential ever exposed during testing.
3. Update `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_ORIGIN`, and `frontend/vercel.json` CSP origins to your exact HTTPS domains.
4. Run `DEBUG=False python backend/manage.py check --deploy --fail-level WARNING`, `python -m pip_audit`, and `npm audit --audit-level=high --omit=dev`.
