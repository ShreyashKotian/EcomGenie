# Installation & Local Setup Guide (`docs/INSTALLATION.md`)

## 1. Prerequisites

| Tool | Supported Version | Notes |
|---|---|---|
| **Python** | `3.12+` | Uses `psycopg2-binary` on Windows and `psycopg[binary]` v3 on macOS/Linux |
| **Node.js & npm** | `Node 20+` (`npm 10+`) | Frontend uses Vite 6 + React 19 (`@rollup/wasm-node` override ensures cross-platform compatibility including Windows Smart App Control) |
| **PostgreSQL** | `15+` (Local or Cloud) | **Mandatory.** Free [Neon Serverless PostgreSQL](https://neon.tech) or local PostgreSQL 15/16 works out of the box. SQLite is unsupported. |
| **Git** | `2.35+` | Required for cloning and branch/worktree workflows |

---

## 2. Option A — Automated Setup (Recommended)

Clone the repository and run the non-destructive setup script for your OS. Neither script will ever overwrite an existing `.env` file.

### macOS / Linux
```bash
git clone https://github.com/ShreyashKotian/EcomGenie EcomGenie
cd EcomGenie
bash scripts/setup.sh
```

### Windows (PowerShell)
```powershell
git clone https://github.com/ShreyashKotian/EcomGenie EcomGenie
cd EcomGenie
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

What the setup script does automatically:
1. Verifies `python` and `node` versions.
2. Creates `.venv` if missing.
3. Copies `backend/.env.example` → `backend/.env` (generating a fresh cryptographic `SECRET_KEY`, `DEBUG=True`, and a random secret `ADMIN_URL` slug) and `frontend/.env.example` → `frontend/.env`.
4. Installs `backend/requirements.txt` and `frontend` npm packages (`npm ci`).

---

## 3. Configure PostgreSQL & Run Migrations

1. Open `backend/.env` and set `DATABASE_URL` (and `DIRECT_DATABASE_URL` if using Neon/Supabase connection pooling):
   ```dotenv
   # Example A: Neon Serverless PostgreSQL
   DATABASE_URL=postgresql://user:password@ep-example-pooler.region.aws.neon.tech/neondb?sslmode=require
   DIRECT_DATABASE_URL=postgresql://user:password@ep-example.region.aws.neon.tech/neondb?sslmode=require

   # Example B: Local PostgreSQL without SSL
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ecomsite
   DIRECT_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ecomsite
   DB_SSL_REQUIRE=False
   ```
2. Apply migrations and optionally seed the 38-product multi-image demo catalog + test coupons (`WELCOME10`, `FLAT200`, `FREE100`):

   **macOS / Linux:**
   ```bash
   ./.venv/bin/python backend/manage.py migrate
   ./.venv/bin/python backend/manage.py seed_catalog
   ```

   **Windows PowerShell** *(invoke via `python.exe` directly to stay compatible with Windows Smart App Control)*:
   ```powershell
   .\.venv\Scripts\python.exe backend\manage.py migrate
   .\.venv\Scripts\python.exe backend\manage.py seed_catalog
   ```

---

## 4. Create Your 2FA Administrator Account

Create a local staff superuser:

```bash
# macOS / Linux
./.venv/bin/python backend/manage.py createsuperuser

# Windows PowerShell
.\.venv\Scripts\python.exe backend\manage.py createsuperuser
```

Look up your generated `ADMIN_URL` in `backend/.env` (for example, `ADMIN_URL=ops-portal-a1b2c3d4/`). On first login at `http://localhost:8000/<ADMIN_URL>`, `EnforceOTPAdminSite` will guide you through scanning a TOTP QR code with Google Authenticator, Authy, 1Password, or Apple Passwords.

---

## 5. Start the Local Development Servers

Run Backend and Frontend in two terminals:

**Terminal 1 — Django API & Unfold Admin (`http://localhost:8000`):**
```bash
# macOS / Linux
./.venv/bin/python backend/manage.py runserver localhost:8000

# Windows PowerShell
.\.venv\Scripts\python.exe backend\manage.py runserver localhost:8000
```

**Terminal 2 — React Storefront (`http://localhost:5173`):**
```bash
cd frontend
npm run dev
```

- **Storefront:** `http://localhost:5173`
- **2FA Admin Panel:** `http://localhost:8000/<ADMIN_URL>` *(remember `/admin/` intentionally returns `404`)*

---

## 6. Optional Sandbox Integrations (Razorpay & Cloudinary)

- **Zero-Key Checkout Testing:** Even before adding Razorpay keys, you can test the entire authenticated cart → coupon → atomic checkout → order confirmation flow using a `100%` discount coupon (`FREE100` if seeded or created in Admin Coupons), which settles `₹0.00` orders atomically.
- **Razorpay Test Mode:** Add `RAZORPAY_KEY_ID=rzp_test_...` and `RAZORPAY_KEY_SECRET=...` to `backend/.env`, plus `VITE_RAZORPAY_KEY_ID=rzp_test_...` to `frontend/.env`.
- **Cloudinary Image Uploads:** Local `/products/*.webp` images render immediately without Cloudinary. To upload new product images through the Admin Panel's 5-stage image pipeline, set `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` in `backend/.env`.
