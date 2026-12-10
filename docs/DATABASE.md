# Database Architecture & Operations (`docs/DATABASE.md`)

## 1. Why PostgreSQL Is Mandatory

EcomSite explicitly disables SQLite in [`backend/config/settings.py`](../backend/config/settings.py#L166-L169). The checkout and promotion engines rely on native PostgreSQL concurrency primitives that SQLite and MySQL cannot emulate safely:

- **`select_for_update(of=('self',))` Row-Level Locking:** Locks target `ProductVariant`, `Cart`, and `Coupon` rows in deterministic ascending UUID order without locking nullable joined tables, eliminating race-condition overselling under concurrent checkouts.
- **Conditional Partial `UniqueConstraint` Rules:**
  - `uniq_order_user_idempotency_key`: Enforces `(user, idempotency_key)` uniqueness strictly when `idempotency_key` is non-null and non-empty.
  - `uniq_single_use_coupon_user`: Enforces `(coupon, user)` uniqueness on `CouponRedemption` strictly when `is_single_use_coupon=True`.
- **Financial Precision:** All catalog/order totals use `DecimalField(max_digits=10, decimal_places=2)` and gateway minor units (`paise`/`cents`) use `BigIntegerField`.

---

## 2. Entity & Table Overview

| App | Model | Primary Key | Purpose & Key Constraints |
|---|---|---|---|
| `accounts` | `User` | `UUIDField` | Custom user model (`USERNAME_FIELD = "email"`), optional `phone`, Argon2 password hash |
| `core` | `StoreSettings` | `UUIDField` | Singleton (`singleton_key="default"`, `unique=True`) storing all branding, hero, About Us, Contact Us, social, footer, and policy settings |
| `core` | `ContactInquiry` | `UUIDField` | Customer contact form submissions (`NEW`, `IN_PROGRESS`, `RESOLVED`) |
| `catalog` | `Category` | `UUIDField` | Self-referential `parent` hierarchy, unique `slug`, `is_active` |
| `catalog` | `Product` | `UUIDField` | `category` FK, unique `slug`, `base_price`, `primary_image_url`, `gallery_images` (`JSONField`), `cloudinary_public_id`, `is_active` |
| `catalog` | `ProductVariant` | `UUIDField` | Unique `sku`, `(product, size, color)` unique constraint, `price`, `stock >= 0`, optional per-variant `image_url`, `is_active` |
| `orders` | `Cart` / `CartItem` | `UUIDField` | One-to-one user cart; `(cart, variant)` unique constraint + `quantity >= 1` check constraint |
| `orders` | `Coupon` / `CouponRedemption` | `UUIDField` | `PERCENT` / `FIXED` discount rules, validity window, global cap, and partial unique constraint for single-use-per-user |
| `orders` | `Order` / `OrderItem` | `UUIDField` | Human-readable `order_number`, immutable SKU/title/price snapshots, shipping JSON snapshot, `expires_at` 15-min reservation window, `(user, idempotency_key)` partial unique constraint |
| `payments` | `Payment` / `WebhookEvent` | `UUIDField` | `amount_minor` (`BigIntegerField`), `provider_order_id`, and `(provider, event_id)` unique webhook deduplication log |

---

## 3. Connection Pooling (Neon / PgBouncer Dual-URL Pattern)

[`backend/config/settings.py`](../backend/config/settings.py#L140-L176) automatically switches between pooled and direct connections:

- **`DATABASE_URL` (Runtime Pooled URL):** Used by Gunicorn/Uvicorn web traffic (`DISABLE_SERVER_SIDE_CURSORS=True`, `prepare_threshold=None` on `psycopg` v3 for transaction-mode PgBouncer compatibility).
- **`DIRECT_DATABASE_URL` (Unpooled Direct URL):** Automatically selected whenever running `migrate`, `makemigrations`, `test`, or `pytest` so DDL schema locks and test database creation bypass the pooler cleanly.

---

## 4. Safe Migration & Seeding Commands

```bash
# Check for ungenerated model changes
python backend/manage.py makemigrations --check --dry-run

# Apply pending migrations
python backend/manage.py migrate

# Seed idempotent 38-product multi-image demo catalog
python backend/manage.py seed_catalog

# Export or apply centralized StoreSettings JSON
python backend/manage.py apply_store_settings --export backup_settings.json
python backend/manage.py apply_store_settings --file custom_settings.json
```

> **Safety Rule:** Never run destructive database resets (`flush`, `sqlflush`, dropping production tables) without a verified PostgreSQL snapshot/branch backup and explicit approval.
