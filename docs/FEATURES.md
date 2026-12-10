# Implemented Features & Roadmap Scope (`docs/FEATURES.md`)

This document provides an exact inventory of features **implemented and tested** in the repository versus optional capabilities that require external credentials or custom development.

---

## 1. Customer Storefront Features (Implemented & Tested)

- **Dynamic Business Personalization (`useSiteConfig`):** Brand monogram/logo, CSS primary/accent theme palette, SEO `<title>`, Homepage hero copy, About Us story/values, Contact Us channels, official social media links, and policy pages update centrally from `StoreSettings`.
- **Catalog Discovery (`/`, `/shop`):** Featured arrivals, category cards, keyword search (with IME-safe Enter composition guard), category filtering, min/max price filtering, mobile `<dialog popover>` filter drawer, price/newest sorting, and 20-item pagination.
- **Multi-Angle Product Detail Page (`/product/:slug`):** LCP-prioritized `<picture>` (`fetchpriority="high"`), deduplicated thumbnail strip + prev/next controls, automatic variant-specific photo switching, live stock badges, out-of-stock button protection, and DOMPurify-sanitized descriptions.
- **Hybrid Guest & Authenticated Cart (`/cart`):** Offline-capable `localStorage` guest cart (`ecom_guest_cart`) that automatically merges into the user's PostgreSQL server cart (`POST /api/cart/merge/`) upon login or registration, clamped to live variant stock.
- **Coupon Preview & Atomic Checkout (`/checkout`):** Lazy-loaded route, read-only coupon discount preview, `Idempotency-Key` double-submit protection, 3-phase lock-isolated PostgreSQL stock reservation, Trusted-Types-safe Razorpay `checkout.js` modal integration, and instant `₹0.00` settlement for 100%-discount coupons.
- **Live Order Tracking (`/orders`, `/orders/:id`):** Native `<dialog>` confirmation modal, live status polling while webhook settlement completes, and immutable line-item/shipping snapshots.
- **About Us, Contact Us & Policies (`/about`, `/contact`, `/policies/:slug`):** Zero-fabrication conditional About Us sections, click-to-call/email/WhatsApp support links, online-only physical address hiding, honeypot + rate-limited PostgreSQL contact inquiry form, and Privacy/Terms/Shipping/Refund policy views.

---

## 2. Operations & Admin Features (Implemented & Tested)

- **`django-unfold` Modern UI (`/{ADMIN_URL}`):** Responsive Tailwind dark/light interface, `Ctrl+K` model search command palette, environment indicator pill (`DEVELOPMENT` / `PRODUCTION`), and live pending-order & new-inquiry sidebar badges.
- **Mandatory TOTP Two-Factor Authentication:** `EnforceOTPAdminSite` blocks unverified staff access, unmounts default `/admin/` (`404`), and provides a self-hosted Unfold-styled TOTP QR enrollment & backup-token login portal.
- **Live KPI Dashboard:** Paid revenue, order counts, active products/variants, low-stock count (`stock <= 5`), Recent Orders table, and Low-Stock Alerts table.
- **6-Tab Centralized Store Settings & Customer Inquiries:** No-code editing of branding, hero, About Us, Contact Us, social links, and policies, plus triaging customer contact messages (`NEW`, `IN_PROGRESS`, `RESOLVED`).
- **5-Stage Verified Cloudinary Product Uploads:** Server-side size, extension, `python-magic` MIME, pixel-dimension, and Pillow re-encode pipeline.

---

## 3. Features Requiring Configuration vs Custom Development

| Capability | Status | What Is Needed |
|---|---|---|
| Live Razorpay UPI / Card Payments | **Requires Configuration** | Add `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, and `VITE_RAZORPAY_KEY_ID` |
| Cloudinary Admin Image Upload | **Requires Configuration** | Add `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` |
| Stripe / Cash on Delivery / PayPal | **Requires Development** | Implement adapter subclass in `backend/apps/payments/providers.py` + checkout UI branch |
| Automated Transactional Emails / Self-Service Password Reset | **Requires Development** | Configure Django `EMAIL_BACKEND` (SMTP/Resend/SendGrid) + email templates/tasks |
| Wishlist, Product Reviews, Newsletter, PDF Invoices | **Requires Development** | Not included in base starter kit |
| Time-Series Admin Revenue Charts / Low-Stock Email Alerts | **Requires Development** | Current dashboard displays real-time KPI totals and low-stock alert tables |
