# Centralized Business Configuration Reference (`docs/BUSINESS_CONFIGURATION.md`)

All business-facing storefront copy, branding, About Us storytelling, Contact Us channels, social media profiles, footer settings, and legal policy templates are managed in the **`StoreSettings`** singleton (`apps.core.models.StoreSettings`) and exposed publicly at `GET /api/site-config/`.

---

## 1. Where Each Setting Appears on the Website

| Tab in Unfold Admin | Key Fields | Automatically Updates |
|---|---|---|
| **1. Business & Branding** | `brand_name`, `tagline`, `short_description`, `logo_text`, `logo_url`, `primary_color`, `accent_color`, `currency_code`, `currency_symbol`, `country_name` | Navbar logo & monogram, CSS `--brand-primary` / `--brand-accent` theme colors, Sign In / Register headings, Checkout header & Razorpay modal name, About/Contact headings, and Footer brand column |
| **2. Homepage Hero** | `hero_eyebrow`, `hero_headline`, `hero_subtitle`, `hero_primary_cta_label`, `hero_secondary_cta_label` | Storefront `/` hero banner headline, eyebrow badge, subcopy, and CTA button labels |
| **3. About Us** | `about_headline`, `about_intro`, `about_story`, `established_year`, `founder_name`, `founder_role`, `founder_quote`, `about_mission`, `about_vision`, `about_values`, `why_choose_us`, `achievements` | `/about` page. Optional fields (`established_year`, `founder_*`, `achievements`) render **only** when populated—preventing empty cards or placeholder facts |
| **4. Contact & Support** | `official_email`, `support_email`, `support_phone`, `whatsapp_number`, `is_online_only`, `physical_address`, `operating_hours`, `support_hours_note`, `google_maps_url`, `enable_contact_form` | `/contact` support sidebar (`mailto:`, `tel:`, `https://wa.me/`), interactive Contact Inquiry form (`POST /api/contact/`), and Footer Support column. When `is_online_only = true`, physical address & Google Maps link are hidden everywhere |
| **5. Social & Footer** | `social_links`, `footer_copyright_name`, `footer_note`, `show_payment_icons`, `supported_payment_methods`, `show_author_credit`, `author_*` | Global Footer social icons (renders **only** platforms with valid `https://` URLs), payment badges (`UPI`, `Cards`, `NetBanking`, etc.), dynamic copyright year, and optional author attribution toggle |
| **6. SEO, Shipping & Policies** | `seo_title`, `seo_description`, `shipping_notice`, `privacy_policy`, `terms_and_conditions`, `shipping_policy`, `refund_policy` | Browser `document.title`, `/policies/privacy`, `/policies/terms`, `/policies/shipping`, and `/policies/refund` |

---

## 2. JSON Field Schemas

When editing JSON fields in **Store Settings** or passing a JSON file to `manage.py apply_store_settings --file ...`, use these exact structures:

### `about_values` & `why_choose_us`
```json
[
  {
    "title": "Transparent Pricing",
    "description": "Direct-to-customer pricing with zero hidden checkout fees."
  },
  {
    "title": "Verified Stock",
    "description": "Real-time PostgreSQL inventory reservation prevents overselling."
  }
]
```

### `achievements` *(Leave `[]` unless verified metrics exist)*
```json
[
  {
    "label": "Orders Fulfilled",
    "value": "10,000+"
  }
]
```

### `social_links` *(Include only real `https://` profile URLs)*
```json
{
  "instagram": "https://www.instagram.com/yourbrand",
  "linkedin": "https://www.linkedin.com/company/yourbrand",
  "youtube": ""
}
```
*(Empty strings `""` or omitted keys are automatically filtered out on the storefront.)*

### `supported_payment_methods`
```json
["UPI", "Cards", "NetBanking", "Razorpay"]
```

---

## 3. Built-In Validation & Security Safeguards

`StoreSettings.clean()` and `frontend/src/lib/sanitize.ts` enforce strict validation on both write and render:
- **Hex Color Validation:** `primary_color` and `accent_color` must match `^#[0-9a-fA-F]{6}$`, preventing CSS injection.
- **HTTPS Scheme Enforcement:** `social_links` values, `google_maps_url`, `logo_url` (when external), and `author_*_url` reject `javascript:`, `data:`, `http://`, and embedded-credential URLs.
- **Plain-Text Sanitization:** `about_story` and all 4 policy fields are stripped of raw HTML tags via `DOMPurify` before rendering as clean paragraphs.
- **Policy Legal Notice:** Policy pages automatically display a visible reminder when starter template drafts are active; always have qualified counsel review final store policies before commercial launch.
