# Business & Technical Customization Rules (`docs/ai/CUSTOMIZATION_RULES.md`)

Follow these single-source-of-truth rules when applying the user's confirmed answers from [`QUESTIONNAIRE.md`](QUESTIONNAIRE.md). Never scatter hardcoded business strings across unrelated components.

---

## 1. Centralized Business Content (`StoreSettings` Singleton)

All non-sensitive business identity, theme palette, homepage hero copy, About Us sections, Contact Us channels, social links, footer settings, and policy drafts live in **one canonical schema**:

1. **Runtime Database Singleton (Primary Source of Truth):**
   - Model: `apps.core.models.StoreSettings` ([`backend/apps/core/models.py`](../../backend/apps/core/models.py))
   - Public Read Endpoint: `GET /api/site-config/` ([`backend/apps/core/views.py`](../../backend/apps/core/views.py))
   - Admin UI Editor: **Store Settings** in `django-unfold` Admin (`/{ADMIN_URL}core/storesettings/`), organized into 6 tabs (`Business & Branding`, `Homepage Hero`, `About Us`, `Contact & Support`, `Social & Footer`, `SEO, Shipping & Policies`).
2. **CLI Automation Command (Preferred Way for AI Agents to Apply Onboarding Answers):**
   - Write the user's approved configuration to a JSON file (e.g., `backend/store_settings.custom.json` or scratch JSON) and validate + apply it atomically:
     ```bash
     # Validate first without touching DB (--dry-run)
     python backend/manage.py apply_store_settings --file path/to/store_settings.json --dry-run

     # Apply to PostgreSQL StoreSettings singleton
     python backend/manage.py apply_store_settings --file path/to/store_settings.json
     ```
   - *(On Windows with Smart App Control, always invoke `.\.venv\Scripts\python.exe backend\manage.py ...`.)*
3. **Frontend Instant Fallback (`DEFAULT_SITE_CONFIG`):**
   - File: [`frontend/src/lib/defaultSiteConfig.ts`](../../frontend/src/lib/defaultSiteConfig.ts)
   - Used as TanStack Query `placeholderData` before `/api/site-config/` resolves (eliminating layout shift / flash of unbranded text).
   - When customizing the repository permanently for a specific business fork, update **both** `StoreSettings` (via `apply_store_settings`) **and** `DEFAULT_SITE_CONFIG` + [`frontend/index.html`](../../frontend/index.html) (`<title>`, `<meta name="description">`, `<meta name="theme-color">`) so initial SSR/static HTML metadata matches the database state.

---

## 2. Exact Field-Level Validation & Anti-Hallucination Rules

| Setting Area | Rules Enforced by Backend & Frontend |
|---|---|
| **Theme Colors (`primary_color`, `accent_color`)** | Must match strict 6-digit hex `^#[0-9a-fA-F]{6}$`. `Layout.tsx` syncs them safely onto `:root` (`--brand-primary`, `--brand-accent`). |
| **Brand Logo & Favicons** | Set `logo_text` (`1–3` uppercase characters, e.g., `"AV"`) for automatic vector monogram rendering in `SkBrandLogo.tsx`, OR set `logo_url` to a local `/logo.svg` asset (or `https://res.cloudinary.com/...` URL permitted by CSP `img-src`). Regenerate `frontend/public/{favicon.svg,favicon.ico,apple-touch-icon.png}` to match. |
| **Online-Only vs Physical Store** | Set `"is_online_only": true` for online-only businesses—this automatically hides physical store address and Google Maps links on `/contact` and in the footer. Only set `"is_online_only": false` when the user provides a real physical address. |
| **About Us Optional Sections** | Keep `established_year: null`, `founder_name: ""`, `founder_role: ""`, `founder_quote: ""`, and `achievements: []` unless explicitly provided and approved by the user. `AboutPage.tsx` omits empty sections cleanly. |
| **Social Media Links (`social_links`)** | Dictionary mapping platform keys (`instagram`, `facebook`, `youtube`, `linkedin`, `x`, `pinterest`, `tiktok`, `threads`, `telegram`, `github`, `other`) to `https://...` URLs. Never insert `#`, `https://instagram.com/yourbrand`, or fake handles—omit or set `""` so unprovided icons stay hidden. |
| **Original Author Credit (`show_author_credit`)** | Controlled via `StoreSettings.show_author_credit` (`boolean`). Set to `false` if the business owner wants a white-label footer without starter-kit attribution, while preserving MIT copyright in [`LICENSE`](../../LICENSE). |
| **Policies (`privacy_policy`, `terms_and_conditions`, `shipping_policy`, `refund_policy`)** | Customize with the merchant's return window, shipping timeline, and contact email, and keep a clear reminder for the merchant to review policies for local legal/tax compliance. |

---

## 3. Currency, Catalog & Admin Branding Customization

1. **Currency (`STORE_CURRENCY`):**
   - Set `STORE_CURRENCY` in `backend/.env` (e.g., `INR`, `USD`, `EUR`) and matching `currency_code` / `currency_symbol` in `StoreSettings`.
   - Note: [`frontend/src/types/api.ts`](../../frontend/src/types/api.ts) (`formatINR`) formats prices with `en-IN` / `INR` by default. If the user switches store currency away from `INR`, update the formatter in `frontend/src/types/api.ts` (and `frontend/src/lib/format.ts` if present) plus `backend/config/admin.py` KPI symbols, and confirm their selected payment gateway supports that currency (`RazorpayProvider` supports `INR` and international currencies enabled on the merchant account).
2. **Product Categories & Demo Catalog:**
   - Starter catalog seed data lives in [`backend/apps/catalog/management/commands/catalog_seed_data.json`](../../backend/apps/catalog/management/commands/catalog_seed_data.json) and [`seed_catalog.py`](../../backend/apps/catalog/management/commands/seed_catalog.py).
   - Either replace `catalog_seed_data.json` with the merchant's real categories/products/variants or let staff manage catalog items via the Unfold Admin Panel (`Products` & `Categories`) with Cloudinary image uploads.
3. **Admin Panel Branding (`UNFOLD` in `backend/config/settings.py`):**
   - Update `UNFOLD["SITE_TITLE"]`, `UNFOLD["SITE_HEADER"]`, and `UNFOLD["SITE_SUBHEADER"]` in [`backend/config/settings.py`](../../backend/config/settings.py) (plus [`backend/templates/two_factor/_base.html`](../../backend/templates/two_factor/_base.html) portal header) when the user asks to brand the Admin Panel for their company.
   - Always generate a fresh non-default `ADMIN_URL` slug in `backend/.env` (never `/admin/`).
4. **Content Security Policy (`frontend/vercel.json`):**
   - Whenever production API domain (`https://api.yourdomain.com`) or external image CDN changes, update `connect-src`, `img-src`, and `Reporting-Endpoints` in [`frontend/vercel.json`](../../frontend/vercel.json) so enforced CSP never blocks legitimate storefront requests.
