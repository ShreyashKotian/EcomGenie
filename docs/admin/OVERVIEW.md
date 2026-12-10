# Admin Panel Overview (`docs/admin/OVERVIEW.md`)

The EcomSite Operations Portal is built on **`django-unfold` (`0.110.1`)** combined with **`django-two-factor-auth` (`EnforceOTPAdminSite`)**. It gives store owners and operations staff a responsive, dark/light-mode management suite without building or maintaining a separate admin SPA.

![Admin Panel Overview](../images/admin/admin-overview.png)

---

## 1. Key Capabilities at a Glance

1. **Hardened Access Perimeter:**
   - Mounted exclusively at a secret environment-configured path (`/{ADMIN_URL}`, e.g., `/ops-portal-9f4c2a/`); `/admin/` returns `404 Not Found`.
   - Enforces **mandatory TOTP Two-Factor Authentication** (`is_staff=True` **and** `request.user.is_verified()`) on every admin view, search endpoint, and action.
2. **Real-Time KPI Dashboard:**
   - Displays **Paid Revenue**, **Order Totals & Pending Count**, **Active Products & Variants**, and **Low Stock (`<= 5` units)** KPI cards alongside **Recent Orders** and **Low-Stock Alerts** tables.
3. **No-Code Centralized Store Settings:**
   - Staff can update brand name, monogram/logo, hex colors, homepage hero copy, About Us story/mission/values, Contact Us channels/WhatsApp/hours, official social media links, and legal policy drafts in one 6-tab editor (**Overview → Store Settings**).
4. **End-to-End Merchandising & Fulfillment:**
   - Manage hierarchical **Categories**, **Products** (with `.webp` studio thumbnails, 5-stage verified Cloudinary image uploads, and tabbed **Product variants** stock/pricing), **Orders** (color-coded status pills + immutable line-item snapshots), **Coupons & Redemptions**, **Payments & Webhook Events**, and **Customer Inquiries**.

---

## 2. Quick Navigation Map

- [`FEATURES.md`](FEATURES.md) — Detailed breakdown of every implemented admin module vs features requiring configuration or development.
- [`USER_GUIDE.md`](USER_GUIDE.md) — Step-by-step operator guide for creating accounts, managing catalog/stock, processing orders, and updating store content.
- [`WORKFLOW.md`](WORKFLOW.md) — Visual 10-step store management lifecycle and customer-to-admin synchronization flow.
- [`ROLES_AND_PERMISSIONS.md`](ROLES_AND_PERMISSIONS.md) — Setting up least-privilege staff roles (Catalog Manager, Order Fulfillment, Customer Support, Superuser).
- [`CUSTOMIZATION.md`](CUSTOMIZATION.md) — Customizing Unfold sidebar links, theme OKLCH palette, KPI cards, and AI-assisted admin extensions.
- [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) — Resolving 2FA enrollment, `django-axes` lockouts, static asset, and Cloudinary upload errors.
