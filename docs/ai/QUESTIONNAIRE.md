# Interactive AI Onboarding Questionnaire (`docs/ai/QUESTIONNAIRE.md`)

Conduct this interview **before** installing dependencies or modifying application code whenever the user selects **Guided Customization** or **Advanced Customization** (see [`ONBOARDING.md`](ONBOARDING.md)).

## Interview Conduct Rules
- **Pacing:** Ask **1 to 2 groups at a time** (roughly `4–7` questions per turn). Never dump all 80+ questions in a single wall of text.
- **Adaptive Skipping:** Skip any question the user has already answered. Allow optional questions to be skipped (`"skip"`).
- **Recommendations:** When a user is unsure (e.g., database or hosting), recommend the natively tested path (**Neon Serverless PostgreSQL** + **Vercel** frontend + **Render** or **VPS/Docker** backend).
- **Zero Secrets in Chat:** Ask *which* providers they plan to use, never their secret API keys or database passwords.
- **Record Answers:** Save confirmed non-sensitive answers into a local gitignored `customization/store_settings.json` (excluded from Git or applied via `python backend/manage.py apply_store_settings --file ...`).

---

## Group 1 — Business Identity & Storefront Positioning
Ask:
1. **Business / Brand Name:** What is your business or brand name (and 1–3 letter monogram if you don't have a logo file yet)?
2. **Tagline:** Do you have a short tagline (or would you like me to suggest 3 options)?
3. **What You Do & Sell:** What products or services do you sell, and what industry do you operate in?
4. **Product Type:** Do you sell physical products, digital products, or both? *(Note: Shipping address collection is native for physical goods; digital file delivery requires development.)*
5. **Target Customers & Differentiator:** Who are your target customers, and what makes your brand different from competitors?
6. **Regions & Store Model:** Which countries/regions do you serve, and are you **online-only** or do you also operate a **physical store**?
7. **Stage & Existing Assets:** Is this a new or established business, and do you have an existing website or product catalog CSV/JSON?
8. **Currency & Language:** Which currency (`INR` native default; `USD`/`EUR`/etc. configurable) and primary language (`en` native; multilingual UI requires development) should the store use?

---

## Group 2 — Design, Branding & Homepage Content
Ask:
1. **Logo:** Do you have an `https://` or local SVG/PNG logo file, or should we generate a custom vector monogram badge matching your brand initials?
2. **Brand Palette & Theme:** What are your primary and accent hex colors (`#RRGGBB`)? Do you want to retain the clean light-surface storefront with dark slate/indigo accents or customize the palette/typography?
3. **Reference Websites:** Any reference websites whose visual tone you admire?
4. **Homepage Sections & Categories:** Which initial product categories and hero headline/CTA focus should appear on the homepage?

---

## Group 3 — About Us Page Story & Trust Signals
*Rule: Never fabricate founding dates, founder bios, customer counts, certifications, or milestones.*

Ask:
1. **Origin Story:** How and why did you start the business? What is your brand's story?
2. **Founding Details (Optional):** When was the business established, and who founded it? Do you want a founder/team section displayed?
3. **Mission, Vision & Core Values:** What are your mission, vision, and 3–4 core values?
4. **Customer Promises ("Why Choose Us"):** What specific quality, pricing, or service promises do you make to buyers?
5. **Genuine Milestones / Photos (Optional):** Do you have real brand/founder photos or verified achievements/certifications to include? *(If skipped, those sections stay cleanly hidden.)*

*If the user only gives a brief summary, draft concise About Us copy from their actual facts, label it `[DRAFT FOR APPROVAL]`, and ask confirmation before saving.*

---

## Group 4 — Contact Us, Support & Social / Footer Preferences
Ask:
1. **Emails:** What are your official business email and customer support email addresses?
2. **Phone & WhatsApp:** What business phone number (`tel:`) and/or WhatsApp Business number (`https://wa.me/`) should appear for click-to-contact?
3. **Physical Location (Only if NOT online-only):** What is your store/office address and optional Google Maps `https://` listing URL? *(Skip and set `is_online_only: true` for online-only brands.)*
4. **Operating & Support Hours:** What are your operating hours and expected support response window?
5. **Contact Form Handling:** Do you want the built-in spam-protected Contact Us form enabled (stores inquiries directly in PostgreSQL and displays them in the Admin Panel under **Customer Inquiries**)? *(Note: Automated SMTP email notifications/acknowledgements require configuring an SMTP/email provider.)*
6. **Official Social Media URLs:** Which platforms do you actively use (Instagram, Facebook, YouTube, LinkedIn, X/Twitter, Pinterest, TikTok, Threads, Telegram, etc.)? Please share only real `https://` profile URLs—unprovided platforms will stay hidden.
7. **Footer & Policies:**
   - What copyright business name and short description should appear in the footer?
   - Which starter policy drafts (`Privacy`, `Terms`, `Shipping`, `Refund`) and payment method badges (`UPI`, `Cards`, `NetBanking`, etc.) should be displayed?
   - Do you require a newsletter signup form? *(Disclose honestly: newsletter backend/ESP integration is not built-in yet and requires development or external provider wiring.)*

---

## Group 5 — Database, Hosting Plan & Technical Environment
*Detect local OS, Python, Node.js, Git, and Docker automatically first where possible, then ask:*

1. **Database Preference:**
   - Explain clearly: This starter kit **natively requires PostgreSQL** (uses PostgreSQL row-level `select_for_update(of=('self',))` locking and partial unique constraints for zero-oversell atomic checkout).
   - Ask: Do you already have a PostgreSQL database (local Postgres, **Neon**, **Supabase Postgres**, Railway/Render Postgres), or would you like guided setup for a free Neon PostgreSQL instance? Do you have existing data to migrate?
2. **Hosting Provider, Exact Plan & Budget:**
   - Ask: Which hosting provider and **exact plan** have you purchased (or plan to use), what is your monthly budget, do you own a custom domain, and do you have SSH/terminal access?
   - Validate immediately against [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) (e.g., flag if they purchased **Hostinger Shared/Premium Web Hosting** which lacks Python runtime/persistent Gunicorn processes, and recommend either **Hostinger KVM VPS**, **Vercel (Frontend) + Render/Railway (Backend + Cron)**, or **Docker VPS**).
3. **Target Goal Today:** Are we setting up **local development + customization** today, or also preparing **production deployment** configs?

---

## Group 6 — Payments, Storefront Features & Admin Panel Requirements
1. **Payment Methods:**
   - Which payment methods do you need: **Razorpay** (UPI/Cards/NetBanking — **Native Support**), **Stripe** (adapter slot scaffolded — **Requires Development** to wire SDK), **Cash on Delivery (COD)** (**Requires Development**), PayPal, or Bank Transfer?
2. **Storefront Features Check:**
   - Confirm which native features they need (`Auth`, `Catalog/Variants/Multi-Image Gallery`, `Guest + Server Cart`, `Coupons`, `Atomic Checkout`, `Order Tracking`, `SEO`, `About/Contact/Policies`) vs any extra features that require custom development (`Wishlist`, `Product Reviews`, `Automated Email/SMS`, `Shipping Carrier API`, `Multi-currency live FX`, `Multilingual i18n`, `AI Chatbot`, `Multi-vendor`).
3. **Admin Panel Requirements (`django-unfold` + Mandatory TOTP 2FA):**
   - First summarize what the existing Admin Panel already provides: **KPI Dashboard** (paid revenue, order status counts, active catalog, low-stock `<= 5` alerts, recent orders), **Products & Tabbed Variants** (with 5-stage verified Cloudinary image upload), **Categories**, **Orders & Status Updates**, **Coupons & Redemptions**, **Payments & Webhook Logs**, **Tabbed Store Settings** (branding, hero, About Us, Contact Us, social links, policies), **Customer Inquiries**, and **Users / RBAC Groups / TOTP 2FA / Login Lockouts**.
   - Ask:
     - Do you want to retain this existing `django-unfold` 2FA admin panel and customize its header/title branding for your team?
     - How many staff members will manage the store, and do you need separate staff permission groups (e.g., Catalog Manager vs Order Fulfillment vs Superadmin)?
     - Do you want to manage Homepage hero, About Us, Contact Us, and Footer/Social links directly from the **Store Settings** tab in Admin?
     - Do you require any additional admin reports, revenue charts, or automated low-stock email alerts (which require custom development)?
