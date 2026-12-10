# Admin Panel Operator User Guide (`docs/admin/USER_GUIDE.md`)

## 1. Creating an Administrator & Enrolling TOTP 2FA

1. Generate a staff superuser from the terminal:
   ```bash
   # macOS / Linux
   ./.venv/bin/python backend/manage.py createsuperuser

   # Windows PowerShell
   .\.venv\Scripts\python.exe backend\manage.py createsuperuser
   ```
2. Open your secret admin URL in the browser: `http://localhost:8000/<ADMIN_URL>` (check `ADMIN_URL` in `backend/.env`).
3. Sign in with your email and password on the **Two-Factor Protected Operations Portal** screen.
4. Because 2FA is mandatory (`EnforceOTPAdminSite`), first-time staff users are automatically redirected to `/account/two_factor/setup/`:
   - Scan the QR code using Google Authenticator, Authy, 1Password, or Apple Passwords.
   - Enter the 6-digit verification token to confirm enrollment.
   - Optionally generate emergency backup tokens at `/account/two_factor/backup/tokens/`.
5. Navigate back to `http://localhost:8000/<ADMIN_URL>` to enter the **EcomSite Admin** dashboard.

---

## 2. Updating Store Branding, About Us, Contact Us & Social Links (No Code)

1. In the left sidebar under **Overview**, click **Store Settings**.
2. Switch across the 6 horizontal tabs at the top of the form:
   - **Business & Branding:** Edit `Brand name`, `Tagline`, `Logo text` (1–3 letter monogram), `Primary color` / `Accent color` (`#RRGGBB`), and currency display labels.
   - **Homepage Hero:** Update the homepage hero badge, headline, subtitle, and CTA button text.
   - **About Us:** Update your origin story, mission, vision, and JSON lists for `About values` and `Why choose us`. Leave `Established year`, `Founder name`, and `Achievements` blank unless you want those sections displayed on `/about`.
   - **Contact & Support:** Update `Support email`, `Support phone`, `Whatsapp number` (digits with country code, e.g., `919876543210`), and `Operating hours`. Keep `Is online only` checked to hide physical address and Google Maps links, or uncheck it to display a brick-and-mortar store address.
   - **Social & Footer:** Add official `https://` URLs inside `Social links` JSON (e.g., `{"instagram": "https://www.instagram.com/yourbrand"}`), edit copyright/payment pills, or toggle `Show author credit`.
   - **SEO, Shipping & Policies:** Edit browser `<title>` / meta description, shipping summary, and Privacy / Terms / Shipping / Refund policy texts.
3. Click **Save**—refresh the storefront (`http://localhost:5173`) to see changes immediately.

---

## 3. Managing Categories, Products & Variant Inventory

1. **Categories (`Catalog & Inventory → Categories`):**
   - Click **Add category**, enter `Name` (`Slug` auto-populates), optionally choose a `Parent` category, ensure `Is active` is checked, and click **Save**.
2. **Products & Variants (`Catalog & Inventory → Products`):**
   - Click **Add product** (or select an existing product).
   - On the **General** tab, fill in `Category`, `Title`, `Slug`, `Description`, and `Base price`.
   - For images: either upload a `.jpg`/`.png`/`.webp` file (`<= 5 MB`) via **Upload Product Image** (when Cloudinary credentials are configured in `backend/.env`) or provide validated `https://...` / `/products/...` URLs in `Primary image url` and `Gallery images`.
   - Switch to the **Product variants** tab to add or update SKUs (`SKU`, `Size`, `Color`, `Price`, `Stock`, optional variant `Image url`, and `Is active`).
   - Click **Save**. Variants with `Stock <= 5` automatically surface in the dashboard **Low-Stock Alerts** table; variants with `Stock = 0` display **Out of Stock** on the storefront.

---

## 4. Processing Orders, Coupons & Customer Inquiries

- **Orders (`Orders & Promotions → Orders`):**
  - The sidebar badge shows how many `PENDING` orders are currently awaiting payment.
  - Open an order to inspect the customer's immutable `Shipping address` JSON, financial totals, and **Order items** tab.
  - Once a `PAID` order is packed and handed to your courier, update `Status` to **`SHIPPED`** and click **Save**—the customer's `/orders` page immediately reflects `SHIPPED`.
- **Coupons (`Orders & Promotions → Coupons`):**
  - Create percentage (`PERCENT`) or flat (`FIXED`) promo codes with `Min order amount`, `Max total uses`, `Single use per user`, and `Valid from` / `Valid until` timestamps.
- **Customer Inquiries (`Overview → Customer Inquiries`):**
  - Submissions from `/contact` arrive with status `NEW` (incrementing the sidebar badge). Open an inquiry, record internal resolution details in `Staff notes`, and update `Status` to `IN_PROGRESS` or `RESOLVED`.
