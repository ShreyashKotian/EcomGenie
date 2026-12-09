---
description: "Django 5.2 LTS, DRF, Neon PgBouncer pooling, SimpleJWT + django-axes, OTP 2FA Admin, Cloudinary upload validation, and atomic checkout/webhook rules."
trigger: glob
globs: "**/backend/**/*.py, **/backend/**/*.sh"
---

# Django 5.2 LTS & DRF Backend Standards

0. **Windows Virtualenv Execution:** Always invoke tools via the signed Python interpreter (`<repo_root>\.venv\Scripts\python.exe manage.py ...` and `<repo_root>\.venv\Scripts\python.exe -m pytest`), never unsigned `.venv\Scripts\*.exe` wrappers (blocked by Windows Smart App Control).

1. **Neon PgBouncer Transaction Pooling (`config/settings.py`):**
   - Runtime `DATABASE_URL` uses `-pooler` with `ssl_require=True`, `conn_health_checks=True`, `disable_server_side_cursors=True`, and `OPTIONS={"sslmode": "require", "prepare_threshold": None}`.
   - Run `migrate` against unpooled `DIRECT_DATABASE_URL` in production pre-deploy hooks.

2. **Middleware & Security Hardening:**
   - Exact `MIDDLEWARE` order: `SecurityMiddleware` -> `WhiteNoiseMiddleware` -> `CorsMiddleware` -> `SessionMiddleware` -> `CommonMiddleware` -> `CsrfViewMiddleware` -> `AuthenticationMiddleware` -> `OTPMiddleware` -> `MessageMiddleware` -> `XFrameOptionsMiddleware` -> `AxesMiddleware` (last).
   - `CORS_ALLOW_ALL_ORIGINS = False`, `CORS_ALLOW_CREDENTIALS = True`, `Argon2PasswordHasher` primary, `MinimumLengthValidator(min_length=10)`.

3. **Hybrid JWT, CSRF & `django-axes` Lockout:**
   - Access token (10m) in JSON body; refresh token (7d, `ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True`) in `HttpOnly; SameSite=Lax` cookie (`Secure=not DEBUG`).
   - Decorate `/api/auth/token/refresh/` and `/api/auth/logout/` with `@method_decorator(csrf_protect, name="dispatch")` AND enforce `request.headers.get("Origin") == settings.FRONTEND_ORIGIN`.
   - Keep stock `TokenObtainPairSerializer` `email` auth kwargs (`AXES_USERNAME_FORM_FIELD = "email"`); never override with `authenticate(username=...)`. Decorate login view with `@method_decorator(transaction.non_atomic_requests, name="dispatch")`.
   - `EdgeScopedRateThrottle.get_ident()` delegates to `axes.helpers.get_client_ip_address` / `REMOTE_ADDR` / `None` when `NUM_PROXIES is None` (never raw `X-Forwarded-For`).

4. **Secret 2FA Admin & Media Pipeline:**
   - Wire `CustomAdminConfig.default_site = "config.admin.EnforceOTPAdminSite"` on `os.environ["ADMIN_URL"]` (never `/admin/`), preserving `super().has_permission(request)` and redirecting unenrolled staff via `user_has_device` to `two_factor:setup`.
   - Validate uploads in 5 stages: `<= 5 MB`, `{.jpg, .jpeg, .png, .webp}`, `python-magic` MIME (block SVG), scoped `Image.MAX_IMAGE_PIXELS = 16_777_216` (`4096x4096`) + `verify()` + `seek(0)` + fresh `BytesIO` re-encode before `cloudinary.uploader.upload()`.

5. **IDOR, 3-Phase Atomic Checkout & Webhooks:**
   - Always filter `get_queryset()` by `user=request.user` alongside `IsOwner` (`check_object_permissions` on `APIView`).
   - Checkout Phase A (`transaction.atomic()`): lock `Cart`, check normalized `Idempotency-Key` (`None`, never `""`), lock `ProductVariant.objects.select_for_update(of=('self',)).order_by('pk')`, validate active product/variant & stock, lock/increment `Coupon`, handle `$0.00` total immediately as `PAID`, else commit `Order(PENDING, expires_at=+15m)`. Phase B (outside DB lock): call `PaymentProvider`. Phase C: save `Payment(CREATED)` or run deterministic ascending-PK compensating stock/coupon rollback.
   - Webhooks verify raw `request.body` (`stripe.Webhook.construct_event` / `razorpay` `verify_webhook_signature` with `RAZORPAY_WEBHOOK_SECRET`), deduplicate via `WebhookEvent`, keep retryable failures `PENDING` until `expires_at`, and auto-refund late settlements on `CANCELLED` orders.
