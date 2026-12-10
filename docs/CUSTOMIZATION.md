# Developer & AI Customization Guide (`docs/CUSTOMIZATION.md`)

This starter kit separates **data-driven business customization** (no code edits required) from **structural code customization** (extending gateways, currencies, or schemas).

---

## 1. Three Ways to Customize Your Store

### Method 1 — AI-Assisted Guided Onboarding (Fastest)
Share the repository URL with **Claude Code** or **Google Antigravity** using the **Copy-Ready AI Setup Prompt** in [`README.md`](../README.md). The agent will interview you via [`docs/ai/QUESTIONNAIRE.md`](ai/QUESTIONNAIRE.md), validate your hosting and database plan, generate a `store_settings.json` payload, apply it via `apply_store_settings`, update favicons/HTML metadata, and run all tests.

### Method 2 — Live via the `django-unfold` Admin Panel (No Code)
Sign into `http://localhost:8000/<ADMIN_URL>` with your TOTP-verified staff account and click **Store Settings** in the left sidebar. Every update saved across its 6 tabs (`Business & Branding`, `Homepage Hero`, `About Us`, `Contact & Support`, `Social & Footer`, `SEO, Shipping & Policies`) immediately takes effect on the React storefront via `GET /api/site-config/`.

### Method 3 — Declarative JSON CLI (`apply_store_settings`)
Export the current settings to JSON, edit any of the 54 fields, dry-run validation, and apply:

```bash
# 1. Export current configuration
python backend/manage.py apply_store_settings --export store_settings.json

# 2. Validate edits without modifying the database
python backend/manage.py apply_store_settings --file store_settings.json --dry-run

# 3. Persist to PostgreSQL
python backend/manage.py apply_store_settings --file store_settings.json
```

---

## 2. Permanent Fork Branding Checklist

When creating a permanent branded fork of this repository, synchronize these static first-paint files with your `StoreSettings` values so visitors see zero flash of default demo metadata before `/api/site-config/` loads:

1. **[`frontend/src/lib/defaultSiteConfig.ts`](../frontend/src/lib/defaultSiteConfig.ts):** Update `DEFAULT_SITE_CONFIG` to match your exported `store_settings.json`.
2. **[`frontend/index.html`](../frontend/index.html):** Update `<title>`, `<meta name="description">`, `<meta property="og:*">`, and `<meta name="theme-color">`.
3. **Favicons (`frontend/public/`):** Replace `favicon.svg`, `favicon.ico`, and `apple-touch-icon.png` with your brand mark.
4. **Admin Header Branding ([`backend/config/settings.py`](../backend/config/settings.py) & [`backend/templates/two_factor/_base.html`](../backend/templates/two_factor/_base.html)):** Update `UNFOLD["SITE_TITLE"]`, `UNFOLD["SITE_HEADER"]`, and `UNFOLD["SITE_SUBHEADER"]`.

---

## 3. Customizing Theme Colors & Typography

- **Colors:** `StoreSettings.primary_color` and `StoreSettings.accent_color` (strict `#RRGGBB` hex) automatically update CSS variables `--brand-primary` and `--brand-accent` in [`Layout.tsx`](../frontend/src/components/Layout.tsx). Additional surface, border, and semantic status tokens live at the top of [`frontend/src/styles/index.css`](../frontend/src/styles/index.css).
- **Typography:** Configured via `--font-sans` / `font-family` on `:root` in [`frontend/src/styles/index.css`](../frontend/src/styles/index.css). If loading Google Fonts, self-host `.woff2` files in `frontend/public/fonts/` (recommended for privacy and CSP simplicity) or add `https://fonts.googleapis.com` / `https://fonts.gstatic.com` to `style-src` / `font-src` in [`frontend/vercel.json`](../frontend/vercel.json).

---

## 4. Customizing Catalog Categories & Products

- **Via Admin UI:** Manage hierarchical categories under **Catalog & Inventory → Categories** and products + variants under **Catalog & Inventory → Products** (supports `.jpg`, `.png`, `.webp` Cloudinary uploads or `/products/...` local WebP assets).
- **Via Seed Dataset:** Edit [`backend/apps/catalog/management/commands/catalog_seed_data.json`](../backend/apps/catalog/management/commands/catalog_seed_data.json) and run `python backend/manage.py seed_catalog`.

---

## 5. Adding a New Payment Provider (e.g., Stripe or Cashfree)

1. Implement the `PaymentProvider` protocol in [`backend/apps/payments/providers.py`](../backend/apps/payments/providers.py) (`create_order`, `verify_webhook`, `refund_payment`) and register it in `get_payment_provider()`.
2. Wire the raw-body webhook endpoint in [`backend/apps/payments/views.py`](../backend/apps/payments/views.py), preserving `WebhookEvent(provider, event_id)` deduplication and minor-unit amount verification.
3. Add the client checkout launcher in `frontend/src/lib/` (registering any external script URL in the Trusted Types policy and `frontend/vercel.json` CSP).
4. Add unit and webhook replay/tamper tests in `backend/apps/payments/tests/`.
