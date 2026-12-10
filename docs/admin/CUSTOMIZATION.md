# Customizing the Admin Panel (`docs/admin/CUSTOMIZATION.md`)

The Admin Panel uses **`django-unfold`** configured in [`backend/config/settings.py`](../../backend/config/settings.py) (`UNFOLD` dictionary), [`backend/config/admin.py`](../../backend/config/admin.py), and [`backend/templates/admin/index.html`](../../backend/templates/admin/index.html).

---

## 1. Customizing Admin Branding, Colors & Sidebar (Code Config)

Open [`backend/config/settings.py`](../../backend/config/settings.py) and locate the `UNFOLD = { ... }` dictionary:

- **Header Titles & Icon:**
  ```python
  UNFOLD = {
      "SITE_TITLE": "YourBrand Operations",
      "SITE_HEADER": "YourBrand Admin",
      "SITE_SUBHEADER": "Catalog, Orders & Store Settings",
      "SITE_SYMBOL": "shopping_bag",  # Any Material Symbols icon name
      "SITE_URL": FRONTEND_ORIGIN,
      ...
  }
  ```
- **2FA Login Card Title:** Update the portal title in [`backend/templates/two_factor/_base.html`](../../backend/templates/two_factor/_base.html) to match `SITE_HEADER`.
- **OKLCH Color Palette:** Customize `UNFOLD["COLORS"]["primary"]` (`50`–`950` shades) to match your brand's primary hue across buttons, active tabs, and focus rings in both light and dark modes.
- **Sidebar Navigation & Live Badges:** Edit `UNFOLD["SIDEBAR"]["navigation"]` to add new model links or badge callbacks (like `pending_orders_badge_callback` and `new_inquiries_badge_callback` in [`backend/config/admin.py`](../../backend/config/admin.py)).

> **Important:** Whenever you change static templates or upgrade `django-unfold`, re-run `python backend/manage.py collectstatic --no-input` so WhiteNoise serves the latest assets.

---

## 2. Adding New Dashboard KPI Cards or Tables

1. Open [`backend/config/admin.py`](../../backend/config/admin.py) and update `dashboard_callback(request, context)`:
   - Append or modify entries in `context["dashboard_kpis"]` (`label`, `value`, `caption`, `badge`, `href`).
   - Add table dictionaries (`{"headers": [...], "rows": [...]}`) and render them in [`backend/templates/admin/index.html`](../../backend/templates/admin/index.html) using Unfold's built-in components (`{% component "unfold/components/card.html" %}`, `{% component "unfold/components/table.html" %}`).
2. Note on Tailwind Classes: `django-unfold` ships a pre-compiled CSS bundle (`unfold/css/styles.css`). Prefer Unfold's built-in `{% component %}` tags or standard classes already present in Unfold templates so styles always compile cleanly without a custom Tailwind build step.

---

## 3. Customizing the Admin Panel with Claude Code or Google Antigravity

You can ask your AI coding agent to extend the Admin Panel while preserving `EnforceOTPAdminSite` 2FA:

> *"Keep `EnforceOTPAdminSite` intact in `backend/config/admin.py`. Add a CSV export action on `OrderAdmin` for `PAID` and `SHIPPED` orders, and add a new KPI card in `dashboard_callback` showing today's customer inquiries count, with pytest coverage in `backend/apps/core/tests/test_security.py`."*

**Security Invariant for AI Extensions:** Always subclass `unfold.admin.ModelAdmin` (and `unfold.admin.TabularInline`), escape all dynamic values with `django.utils.html.format_html`, and never remove `AdminSiteOTPRequired` from `EnforceOTPAdminSite`.
