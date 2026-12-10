# Admin Panel Feature Matrix (`docs/admin/FEATURES.md`)

Every administrative capability below is audited directly against `backend/config/admin.py` and `backend/apps/{core,accounts,catalog,orders,payments}/admin.py`. Unimplemented features are explicitly marked so operators know exact system boundaries.

---

## 1. Module-by-Module Implementation Matrix

| Sidebar Group & Module | Admin Route (relative to `/{ADMIN_URL}`) | Status | Implemented Functionality |
|---|---|---|---|
| **Overview → Dashboard** | `/` | **Native Support** | 4 KPI cards (`Paid Revenue`, `Orders`, `Active Products`, `Low Stock <= 5`), `Recent Orders` table (latest 8), `Low-Stock Alerts` table (lowest 8 active variants `<= 5`), app quick-links, recent admin actions log, `Ctrl+K` search palette, dark/light theme toggle |
| **Overview → Store Settings** | `core/storesettings/` | **Native Support** | Auto-redirects directly to the singleton 6-tab editor: `Business & Branding`, `Homepage Hero`, `About Us`, `Contact & Support`, `Social & Footer`, `SEO, Shipping & Policies` with hex color and `https://` URL validation |
| **Overview → Customer Inquiries** | `core/contactinquiry/` | **Native Support** | Live `NEW` sidebar count badge, color-coded status pills (`NEW`, `IN_PROGRESS`, `RESOLVED`), date-range filter, full-text search, read-only customer submission snapshot + editable `status` and internal `staff_notes` |
| **Catalog & Inventory → Products** | `catalog/product/` | **Native Support** | `.webp` / Cloudinary studio thumbnail column, annotated variant count & total active stock columns, `RangeNumericFilter` on `base_price`, `RangeDateFilter` on `created_at`, auto-slug, 5-stage Cloudinary `image_upload`, `gallery_images` JSON validation, and tabbed `Product variants` inline (`SKU`, `size`, `color`, `price`, `stock`, `image_url`, `is_active`) |
| **Catalog & Inventory → Categories** | `catalog/category/` | **Native Support** | Create/edit/delete categories, self-referential `parent` subcategory hierarchy, auto-slug prepopulation, `is_active` filter |
| **Orders & Promotions → Orders** | `orders/order/` | **Native Support** | Live pending-order sidebar badge, color-coded status pills (`PENDING`, `PAID`, `FAILED`, `SHIPPED`, `CANCELLED`, `REFUNDED`), currency-formatted totals, numeric & date range filters, read-only financial/address snapshots, status updates, and tabbed read-only `Order items` inline |
| **Orders & Promotions → Coupons** | `orders/coupon/` | **Native Support** | `PERCENT` / `FIXED` discount creation, `min_order_amount`, `max_total_uses`, live `times_used` counter, `single_use_per_user` toggle, `valid_from` / `valid_until` schedule, `is_active` toggle |
| **Orders & Promotions → Redemptions** | `orders/couponredemption/` | **Native Support** | Audit trail linking `Coupon`, `User`, `Order`, `is_single_use_coupon`, and `redeemed_at` timestamp |
| **Payments & Webhooks → Payments** | `payments/payment/` | **Native Support** | Displays `provider_order_id`, `provider_payment_id`, linked `Order`, major-unit formatted amount (`amount_minor / 100`), provider badge, and color-coded status (`CREATED`, `SUCCEEDED`, `FAILED`, `REFUNDED`) |
| **Payments & Webhooks → Webhook Events** | `payments/webhookevent/` | **Native Support** | Idempotent webhook delivery log (`provider`, `event_type`, `event_id`, linked `Payment`, `processed_at`) |
| **Access & Security → Users & Groups** | `accounts/user/`, `auth/group/` | **Native Support** | Unfold-styled `UserAdmin` (email/username/phone search, `is_staff`/`is_superuser`/`is_active` badges, Argon2 password change form, group assignment) + RBAC `Group` permission management |
| **Access & Security → TOTP Devices & Login Lockouts** | `otp_totp/totpdevice/`, `axes/accessattempt/` | **Native Support** | Manage enrolled staff 2FA authenticator devices (`TOTPDevice`, `StaticDevice`) and inspect/clear `django-axes` failed-login lockout records (`AccessAttempt`), plus SimpleJWT `OutstandingToken` / `BlacklistedToken` tables under *All applications* |

---

## 2. Capabilities Not Implemented Out of the Box

| Inspection Item | Classification | Notes |
|---|---|---|
| Cloudinary Direct File Upload in Product Form | **Requires Configuration** | Works automatically once `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` are set in `backend/.env` |
| Time-Series Revenue Line/Bar Charts | **Requires Development** | Unfold ships `Chart.js` support, so historical chart widgets can be added to `dashboard_callback` if needed |
| One-Click Gateway Refund Button inside `OrderAdmin` | **Requires Development** | Late-payment refunds on expired orders run automatically via webhooks; manual staff-initiated refunds currently occur in the Razorpay Dashboard followed by updating `Order.status = REFUNDED` |
| PDF Tax Invoice Generation & Shipping Label Printing | **Requires Development** | Not included in base starter kit |
| Automated Low-Stock Email Alerts | **Requires Development** | Low-stock items (`stock <= 5`) appear live on the Admin Dashboard KPI card and Low-Stock Alerts table |
| Product Reviews, Wishlist & Newsletter Admin | **Requires Development** | Not included in base starter kit |
