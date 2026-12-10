# Store Operations & Customer-to-Admin Workflow (`docs/admin/WORKFLOW.md`)

## 1. Ten-Step Store Management Lifecycle

![Admin Management Workflow](../images/admin/admin-workflow.svg)

1. **Step 1 — Secure 2FA Admin Login:** Staff authenticate at `/{ADMIN_URL}` via `EnforceOTPAdminSite` (`email` + `password` + `TOTP 6-digit token` or emergency backup token).
2. **Step 2 — Operations KPI Dashboard:** Review live **Paid Revenue**, **Order Counts**, **Active Catalog**, **Recent Orders**, and **Low-Stock Alerts (`<= 5` units)**.
3. **Step 3 — Business & Storefront Configuration:** Update brand name, monogram, hex palette, hero copy, About Us, Contact Us, social URLs, and policies under **Store Settings** (`StoreSettings` singleton).
4. **Step 4 — Category, Product & Variant Merchandising:** Create hierarchical categories, add products with verified Cloudinary or `.webp` studio images, and set SKU prices and stock quantities in the **Product variants** tab.
5. **Step 5 — Real-Time Storefront Synchronization:** Active products (`is_active=True` in active categories) and `StoreSettings` updates immediately appear on the React storefront via `/api/products/` and `/api/site-config/`.
6. **Step 6 — Customer Discovery & Atomic Checkout:** Buyers browse, add items to guest or authenticated carts, preview coupons, and submit `/api/checkout/` (locking PostgreSQL variant stock for 15 minutes while Razorpay processes payment).
7. **Step 7 — Webhook Settlement & Order Review:** Verified Razorpay webhooks transition the order from `PENDING` → `PAID` (or the 5-minute TTL reaper cancels abandoned `PENDING` orders and restores stock). Staff review `PAID` orders under **Orders**.
8. **Step 8 — Inventory Replenishment & Fulfillment:** Staff pack items, update order status to `SHIPPED`, and restock any variant flagged in the **Low-Stock Alerts** table.
9. **Step 9 — Customer Support & Inquiry Triage:** Customer submissions from `/contact` appear under **Customer Inquiries** (`NEW` badge). Staff respond via email/WhatsApp and update status to `IN_PROGRESS` → `RESOLVED`.
10. **Step 10 — Continuous Merchandising Loop:** Use dashboard order trends, coupon redemption logs, and low-stock indicators to adjust pricing, launch new `Coupon` campaigns, and expand catalog offerings. *(Note: Historical chart visualizations and automated email alerts require custom extension.)*

---

## 2. How the Customer Storefront and Admin Panel Work Together

![Customer and Admin Integration](../images/admin/customer-admin-workflow.svg)

![Admin Technical Architecture](../images/admin/admin-architecture.svg)
