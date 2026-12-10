# Changelog

All notable milestones and releases of the **EcomSite AI-Ready E-commerce Starter Kit** are documented here.

## [1.0.0] — 2026-12-10

### Added
- **AI-Native Starter Kit System:** Cross-platform agent entry points (`AGENTS.md`, `CLAUDE.md`, `.agents/rules/starter_kit_onboarding.md`) and shared onboarding suite (`docs/ai/{ONBOARDING,QUESTIONNAIRE,CUSTOMIZATION_RULES,EXECUTION_WORKFLOW,COMPATIBILITY_MATRIX,VALIDATION_CHECKLIST}.md`), `apply_store_settings` management command, and non-destructive `scripts/setup.{ps1,sh}` installers.
- **Centralized Business Settings & Customer Inquiries:** `StoreSettings` singleton (`GET /api/site-config/`), `ContactInquiry` model (`POST /api/contact/` with honeypot & `5/min` rate limiting), 6-tab `StoreSettingsAdmin` & `ContactInquiryAdmin` in `django-unfold`, plus dynamic `/about`, `/contact`, and `/policies/:slug` storefront pages.
- **Modern Operations Admin Panel (`django-unfold` + 2FA):** Upgraded Django Admin to `django-unfold` (`0.110.1`) combined with `EnforceOTPAdminSite` TOTP 2FA, live INR revenue/order/catalog/low-stock KPI dashboard, self-hosted Unfold 2FA login/setup shell, product studio thumbnails, tabbed variant/order-item inlines, and color-coded status pills.
- **Expanded Multi-Angle Catalog & Branding:** 38 MIT-licensed INR demo products across 94 variants and 134 `.webp` multi-angle studio photos (`Product.gallery_images`, `ProductVariant.image_url`), interactive PDP gallery & variant photo switching, **SK** vector monogram & multi-format favicons (`favicon.svg`, `favicon.ico`, `apple-touch-icon.png`), and configurable footer attribution.
- **Core E-commerce Engine (Milestones 1–5):**
  - Custom UUID `accounts.User`, hybrid 10m in-memory JWT + 7d rotating blacklisted `HttpOnly` refresh cookie, single-flight frontend refresh mutex, `django-axes` brute-force lockout, and `EdgeScopedRateThrottle`.
  - Hierarchical `Category`, `Product`, `ProductVariant`, 5-stage `python-magic` + Pillow + Cloudinary upload validator, `IsOwner`-isolated server `Cart`, and automatic guest-cart login merge.
  - `Coupon` & `CouponRedemption`, 3-phase lock-isolated `POST /api/checkout/` (`Idempotency-Key`), `RazorpayProvider` (`INR`), raw-body HMAC webhook verification + late-payment auto-refund, and `expire_stale_pending_orders` TTL reaper.
  - Production IaC (`render.yaml`, `frontend/vercel.json` enforced CSP + Trusted Types, `.github/workflows/ci.yml`), `138` backend `pytest` tests, and `21` frontend `Vitest` tests.
