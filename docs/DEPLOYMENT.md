# Deployment Guide (`docs/DEPLOYMENT.md`)

## 1. Recommended Production Topology (Native IaC Included)

The repository ships ready-to-adapt Infrastructure-as-Code for:
- **Frontend SPA:** **Vercel** ([`frontend/vercel.json`](../frontend/vercel.json)) — Global CDN, SPA rewrite, HSTS, COOP, and enforced `Content-Security-Policy` + `Trusted Types`.
- **Backend API, 2FA Admin & Cron Reaper:** **Render** ([`render.yaml`](../render.yaml)) — Gunicorn + Uvicorn worker web service, WhiteNoise compressed static assets, pre-deploy `DIRECT_DATABASE_URL` migration hook, and 5-minute `expire_stale_pending_orders` cron job.
- **Database:** **Neon Serverless PostgreSQL** (`sslmode=require`, pooled `DATABASE_URL` + unpooled `DIRECT_DATABASE_URL`).

---

## 2. Step-by-Step Deployment: Neon + Render + Vercel

### Step 1 — Provision Production PostgreSQL (Neon)
1. Create a Neon project in the region closest to your backend (e.g., `ap-southeast-1` Singapore to match `render.yaml`).
2. Copy both connection strings (`?sslmode=require`):
   - **Pooled URL** → `DATABASE_URL`
   - **Direct (Unpooled) URL** → `DIRECT_DATABASE_URL`

### Step 2 — Deploy Django Backend & TTL Reaper Cron (Render)
1. Connect your repository to Render Blueprints ([`render.yaml`](../render.yaml)) or create a Web Service (`rootDir: backend`, build `./build.sh`, start `gunicorn config.wsgi:application -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT --workers 2 --timeout 60`).
2. Configure environment variables on **both** the Web Service and the Cron Service:
   - `DEBUG=False`
   - `SECRET_KEY=<64-char-cryptographic-random-string>`
   - `ADMIN_URL=<unique-non-default-slug>/` (never `admin/`)
   - `ALLOWED_HOSTS=api.yourdomain.com`
   - `FRONTEND_ORIGIN=https://www.yourdomain.com`
   - `CORS_ALLOWED_ORIGINS=https://www.yourdomain.com`
   - `CSRF_COOKIE_DOMAIN=.yourdomain.com` *(if using custom subdomains `www.` + `api.`; leave blank if using Vercel same-origin `/api/*` proxy rewrites so `__Host-refresh_token` activates)*
   - `DATABASE_URL` & `DIRECT_DATABASE_URL`
   - `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
   - `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
3. Create your production superuser via Render Shell (`python manage.py createsuperuser`) and immediately enroll TOTP 2FA at `https://api.yourdomain.com/<ADMIN_URL>`.

### Step 3 — Configure Razorpay Production Webhook
1. In Razorpay Dashboard → **Developers → Webhooks**, register:
   - **URL:** `https://api.yourdomain.com/api/payments/webhook/razorpay/`
   - **Events:** `payment.captured`, `order.paid`, `payment.failed`
   - **Secret:** Match `RAZORPAY_WEBHOOK_SECRET` in Render.

### Step 4 — Deploy React Storefront (Vercel)
1. Edit [`frontend/vercel.json`](../frontend/vercel.json) and replace `https://api.yourdomain.com` in `Reporting-Endpoints` and `Content-Security-Policy` (`connect-src`) with your actual backend HTTPS origin.
2. Import the repository into Vercel with **Root Directory** set to `frontend`.
3. Set Vercel environment variables (public keys only — never secrets!):
   - `VITE_API_URL=https://api.yourdomain.com`
   - `VITE_PAYMENT_PROVIDER=RAZORPAY`
   - `VITE_RAZORPAY_KEY_ID=rzp_live_...` (or `rzp_test_...` for staging)
4. Deploy and verify `https://www.yourdomain.com`.

---

## 3. Alternative Hosting Topologies

- **Hostinger KVM VPS / DigitalOcean Droplet / AWS EC2 (Ubuntu 24.04):**
  - Install Python 3.12, Node 20, PostgreSQL 16 (or connect to Neon), and Nginx/Caddy (automatic Let's Encrypt TLS).
  - Serve `frontend/dist` directly from Nginx/Caddy, proxy `/api/` and `/<ADMIN_URL>` and `/account/` and `/static/` to Gunicorn (`127.0.0.1:8000`), and add a `cron` / `systemd` timer running `python backend/manage.py expire_stale_pending_orders` every 5 minutes.
  - Set `AXES_IPWARE_PROXY_COUNT=1` and `NUM_PROXIES=2` in `backend/.env` when running behind 1 local Nginx reverse proxy without Cloudflare.
- **Note on Shared PHP Hosting (Hostinger Shared / cPanel):**
  - Incompatible with the Django 5.2 backend runtime. Host the backend on Render/Railway or upgrade to a KVM VPS.

---

## 4. Mandatory Pre-Launch Verification

Run before switching live payment keys:
```bash
DEBUG=False python backend/manage.py check --deploy --fail-level WARNING
python -m pip_audit
cd frontend && npm audit --audit-level=high --omit=dev && npm run build
```
