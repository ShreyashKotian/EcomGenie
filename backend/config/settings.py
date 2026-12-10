"""
Django 5.2 LTS settings for EcomSite backend.
Aligned with ECOMMERCE_ENGINEERING_BLUEPRINT.md (§4.1, §5.1, §5.3, §8.2, §9.2) and CONTRACTS.md.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from datetime import timedelta
from pathlib import Path

import dj_database_url
from corsheaders.defaults import default_headers
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse_lazy
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)
load_dotenv(BASE_DIR.parent / ".env.local", override=False)

DEBUG = os.environ.get("DEBUG", "False").strip().lower() == "true"

SECRET_KEY = os.environ.get("SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY environment variable is required.")
if not DEBUG and (
    len(SECRET_KEY) < 50
    or SECRET_KEY.startswith("django-insecure-")
    or SECRET_KEY.startswith("replace-with-")
):
    raise ImproperlyConfigured(
        "Production SECRET_KEY must be at least 50 high-entropy random characters."
    )

ALLOWED_HOSTS = [
    h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()
]
_render_hostname = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if _render_hostname and _render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_render_hostname)
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("ALLOWED_HOSTS environment variable must not be empty.")

# Non-guessable Django Admin path (never /admin/)
_raw_admin_url = os.environ.get("ADMIN_URL", "").strip().strip("/")
if not _raw_admin_url or _raw_admin_url.lower() == "admin":
    raise ImproperlyConfigured(
        "ADMIN_URL must be set to a non-default secret slug (never 'admin')."
    )
ADMIN_URL = f"{_raw_admin_url}/"

# Strict CORS & CSRF Topology (Option A custom subdomains or Option B same-origin proxy)
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")
    if o.strip()
]
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = (
    *default_headers,
    "idempotency-key",
)
CSRF_TRUSTED_ORIGINS = list(CORS_ALLOWED_ORIGINS)
CSRF_COOKIE_DOMAIN = os.environ.get("CSRF_COOKIE_DOMAIN", "").strip() or None
FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "").strip().rstrip("/")
if not FRONTEND_ORIGIN:
    raise ImproperlyConfigured("FRONTEND_ORIGIN environment variable is required.")

# Hybrid Refresh Cookie Topology
# Use __Host- prefix ONLY when Secure=True and Domain is unset (Option B in HTTPS prod)
_use_host_cookie_prefix = (not DEBUG) and (CSRF_COOKIE_DOMAIN is None)
REFRESH_COOKIE_NAME = (
    "__Host-refresh_token" if _use_host_cookie_prefix else "refresh_token"
)
REFRESH_COOKIE_PATH = "/" if _use_host_cookie_prefix else "/api/auth/"
REFRESH_COOKIE_DOMAIN = None if _use_host_cookie_prefix else CSRF_COOKIE_DOMAIN
REFRESH_COOKIE_SECURE = not DEBUG
REFRESH_COOKIE_HTTPONLY = True
REFRESH_COOKIE_SAMESITE = "Lax"

INSTALLED_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "config.apps.CustomAdminConfig",  # Replaces django.contrib.admin with EnforceOTPAdminSite
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "axes",
    "django_otp",
    "django_otp.plugins.otp_static",
    "django_otp.plugins.otp_totp",
    "two_factor",
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.orders",
    "apps.payments",
]

# Critical Middleware Order (Blueprint §5.1):
# WhiteNoise after SecurityMiddleware; CorsMiddleware before CommonMiddleware; AxesMiddleware LAST.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Neon PostgreSQL Configuration (Pooled runtime URL; direct unpooled URL for DDL/migrations/test DB creation)
_is_ddl_or_test = (
    any(cmd in sys.argv for cmd in ("migrate", "makemigrations", "test"))
    or "pytest" in sys.modules
)
_runtime_db_url = os.environ.get("DATABASE_URL", "").strip()
_direct_db_url = (
    os.environ.get("DIRECT_DATABASE_URL", "").strip()
    or os.environ.get("DATABASE_URL_UNPOOLED", "").strip()
)
_active_db_url = (
    _direct_db_url if (_is_ddl_or_test and _direct_db_url) else _runtime_db_url
)
if not _active_db_url:
    raise ImproperlyConfigured(
        "DATABASE_URL is required (configure Neon PostgreSQL dev branch in backend/.env)."
    )

_db_ssl_require = os.environ.get("DB_SSL_REQUIRE", "True").strip().lower() != "false"
DATABASES = {
    "default": dj_database_url.parse(
        _active_db_url,
        conn_max_age=int(os.environ.get("DB_CONN_MAX_AGE", "300")),
        conn_health_checks=True,
        ssl_require=_db_ssl_require,
    )
}
if DATABASES["default"].get("ENGINE") != "django.db.backends.postgresql":
    raise ImproperlyConfigured(
        "Only PostgreSQL (django.db.backends.postgresql) is supported; SQLite fallback is disabled."
    )
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
DATABASES["default"].setdefault("OPTIONS", {})
if _db_ssl_require:
    DATABASES["default"]["OPTIONS"]["sslmode"] = "require"
if importlib.util.find_spec("psycopg") is not None:
    DATABASES["default"]["OPTIONS"]["prepare_threshold"] = None

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "two_factor:login"
LOGIN_REDIRECT_URL = f"/{ADMIN_URL}"

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Reverse-Proxy IP Resolution Parity (DRF NUM_PROXIES vs django-axes/ipware)
_raw_num_proxies = os.environ.get("NUM_PROXIES", "").strip()
_raw_axes_proxy_count = os.environ.get("AXES_IPWARE_PROXY_COUNT", "").strip()
_drf_num_proxies = int(_raw_num_proxies) if _raw_num_proxies else None
_axes_proxy_count = int(_raw_axes_proxy_count) if _raw_axes_proxy_count else None

if (_drf_num_proxies is not None or _axes_proxy_count is not None) and (
    _drf_num_proxies is None
    or _axes_proxy_count is None
    or _axes_proxy_count < 1
    or _drf_num_proxies != _axes_proxy_count + 1
):
    raise ImproperlyConfigured(
        "XFF mode requires AXES_IPWARE_PROXY_COUNT = k (>= 1) paired with NUM_PROXIES = k + 1."
    )

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=10),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "apps.core.throttling.EdgeScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "auth": "5/minute",
        "password_reset": "3/minute",
        "checkout": "10/minute",
        "contact": "5/minute",
        "csp_report": "30/minute",
    },
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "COERCE_DECIMAL_TO_STRING": True,
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",
    "NUM_PROXIES": _drf_num_proxies,
}

# django-axes Brute-Force Lockout Configuration
AXES_ENABLED = True
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_USERNAME_FORM_FIELD = "email"
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
if _axes_proxy_count is not None:
    AXES_IPWARE_META_PRECEDENCE_ORDER = ["HTTP_X_FORWARDED_FOR", "REMOTE_ADDR"]
    AXES_IPWARE_PROXY_ORDER = "left-most"
    AXES_IPWARE_PROXY_COUNT = _axes_proxy_count
    IPWARE_STRICT = False
else:
    AXES_IPWARE_META_PRECEDENCE_ORDER = [
        "HTTP_CF_CONNECTING_IP",
        "HTTP_TRUE_CLIENT_IP",
        "REMOTE_ADDR",
    ]

# Store, Media & Payment Gateway Settings (Razorpay INR Primary MVP)
STORE_CURRENCY = os.environ.get("STORE_CURRENCY", "INR").strip().upper()
PAYMENT_PROVIDER = os.environ.get("PAYMENT_PROVIDER", "RAZORPAY").strip().upper()

CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME", "").strip()
CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY", "").strip()
CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET", "").strip()

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()

STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "").strip()
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip()

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

UNFOLD = {
    "SITE_TITLE": "EcomSite Operations",
    "SITE_HEADER": "EcomSite Admin",
    "SITE_SUBHEADER": "Storefront, Inventory & Payments",
    "SITE_URL": FRONTEND_ORIGIN,
    "SITE_SYMBOL": "shopping_bag",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": True,
    "SHOW_BACK_BUTTON": True,
    "ENVIRONMENT": "config.admin.environment_callback",
    "DASHBOARD_CALLBACK": "config.admin.dashboard_callback",
    "COMMAND": {
        "search_models": True,
        "show_history": True,
    },
    "COLORS": {
        "base": {
            "50": "oklch(98.5% .002 247.839)",
            "100": "oklch(96.8% .007 247.896)",
            "200": "oklch(92.9% .013 255.508)",
            "300": "oklch(86.9% .022 252.894)",
            "400": "oklch(70.4% .04 256.788)",
            "500": "oklch(55.4% .046 257.417)",
            "600": "oklch(44.6% .043 257.281)",
            "700": "oklch(37.2% .044 257.287)",
            "800": "oklch(27.9% .041 260.031)",
            "900": "oklch(20.8% .042 265.755)",
            "950": "oklch(12.9% .042 264.695)",
        },
        "primary": {
            "50": "oklch(96.2% .018 272.314)",
            "100": "oklch(93% .034 272.788)",
            "200": "oklch(87% .065 274.039)",
            "300": "oklch(78.5% .115 274.713)",
            "400": "oklch(67.3% .182 276.935)",
            "500": "oklch(58.5% .233 277.117)",
            "600": "oklch(51.1% .262 276.966)",
            "700": "oklch(45.7% .24 277.023)",
            "800": "oklch(39.8% .195 277.366)",
            "900": "oklch(35.9% .144 278.697)",
            "950": "oklch(25.7% .09 281.288)",
        },
        "font": {
            "subtle-light": "var(--color-base-500)",
            "subtle-dark": "var(--color-base-400)",
            "default-light": "var(--color-base-600)",
            "default-dark": "var(--color-base-300)",
            "important-light": "var(--color-base-900)",
            "important-dark": "var(--color-base-100)",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": True,
        "navigation": [
            {
                "title": "Overview",
                "separator": False,
                "collapsible": False,
                "items": [
                    {
                        "title": "Dashboard",
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                    {
                        "title": "Store Settings",
                        "icon": "tune",
                        "link": reverse_lazy("admin:core_storesettings_changelist"),
                    },
                    {
                        "title": "Customer Inquiries",
                        "icon": "mail",
                        "link": reverse_lazy("admin:core_contactinquiry_changelist"),
                        "badge": "config.admin.new_inquiries_badge_callback",
                    },
                ],
            },
            {
                "title": "Catalog & Inventory",
                "separator": True,
                "collapsible": False,
                "items": [
                    {
                        "title": "Products",
                        "icon": "inventory_2",
                        "link": reverse_lazy("admin:catalog_product_changelist"),
                    },
                    {
                        "title": "Categories",
                        "icon": "category",
                        "link": reverse_lazy("admin:catalog_category_changelist"),
                    },
                ],
            },
            {
                "title": "Orders & Promotions",
                "separator": True,
                "collapsible": False,
                "items": [
                    {
                        "title": "Orders",
                        "icon": "shopping_cart",
                        "link": reverse_lazy("admin:orders_order_changelist"),
                        "badge": "config.admin.pending_orders_badge_callback",
                    },
                    {
                        "title": "Coupons",
                        "icon": "sell",
                        "link": reverse_lazy("admin:orders_coupon_changelist"),
                    },
                    {
                        "title": "Redemptions",
                        "icon": "redeem",
                        "link": reverse_lazy("admin:orders_couponredemption_changelist"),
                    },
                ],
            },
            {
                "title": "Payments & Webhooks",
                "separator": True,
                "collapsible": False,
                "items": [
                    {
                        "title": "Payments",
                        "icon": "payments",
                        "link": reverse_lazy("admin:payments_payment_changelist"),
                    },
                    {
                        "title": "Webhook Events",
                        "icon": "webhook",
                        "link": reverse_lazy("admin:payments_webhookevent_changelist"),
                    },
                ],
            },
            {
                "title": "Access & Security",
                "separator": True,
                "collapsible": False,
                "items": [
                    {
                        "title": "Users",
                        "icon": "group",
                        "link": reverse_lazy("admin:accounts_user_changelist"),
                    },
                    {
                        "title": "Groups",
                        "icon": "shield_person",
                        "link": reverse_lazy("admin:auth_group_changelist"),
                    },
                    {
                        "title": "TOTP Devices",
                        "icon": "phonelink_lock",
                        "link": reverse_lazy("admin:otp_totp_totpdevice_changelist"),
                    },
                    {
                        "title": "Login Lockouts",
                        "icon": "security",
                        "link": reverse_lazy("admin:axes_accessattempt_changelist"),
                    },
                ],
            },
        ],
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
FORMS_URLFIELD_ASSUME_HTTPS = True

# Production HTTPS, Proxy & Cookie Hardening (Blueprint §8.2)
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    # Allow internal HTTP health probes on the public read-only health check path without 301 loop.
    SECURE_REDIRECT_EXEMPT = [r"^api/categories/$"]
    SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
