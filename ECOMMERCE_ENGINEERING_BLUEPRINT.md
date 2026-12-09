# E-Commerce Engineering Blueprint: React.js + Django + Future AI Chatbot

**Target Workspace:** `c:\Users\Shreyash Kotian\Desktop\Projects\EcomSite`  
**Status:** Greenfield Architecture & Implementation Specification  
**Standards Alignment:** Django 5.2 LTS / Django REST Framework, React + Vite + React Router v7+, `/modern-web-guidance` (v1.0.4), OWASP ASVS & OWASP Top 10 for LLM Applications

---

## Table of Contents

1. [Executive Summary & Recommended Primary Stack](#1-executive-summary--recommended-primary-stack)
2. [Structured Stack Comparisons & Recommendations](#2-structured-stack-comparisons--recommendations)
3. [System Architecture & Modern Web Guidance Alignment](#3-system-architecture--modern-web-guidance-alignment)
4. [Database & Media Storage Stack](#4-database--media-storage-stack)
5. [Backend API & Admin Specification](#5-backend-api--admin-specification)
6. [Payments & Webhooks Architecture](#6-payments--webhooks-architecture)
7. [Frontend Storefront Architecture on Vercel](#7-frontend-storefront-architecture-on-vercel)
8. [Security Architecture & Hardening Summary](#8-security-architecture--hardening-summary)
9. [Deployment, Operations & Phased Implementation Roadmap](#9-deployment-operations--phased-implementation-roadmap)
10. [Future AI Chatbot Integration Plan](#10-future-ai-chatbot-integration-plan)
11. [Verified Official References](#11-verified-official-references)
12. [Checklist Traceability Matrix](#12-checklist-traceability-matrix)

---

## 1. Executive Summary & Recommended Primary Stack

This blueprint defines a production-ready, security-hardened, greenfield e-commerce architecture separating a **React + Vite Single-Page Application (SPA)** on **Vercel** from a **Django + Django REST Framework (DRF)** API and **Django Admin** running on persistent containers (**Render**), backed by **Neon Serverless PostgreSQL** (with `pgvector` readiness) and **Cloudinary** for responsive media delivery.

Because `EcomSite` starts empty, the design avoids legacy Create React App (CRA, sunset in February 2025) and avoids cramming stateful Django workloads onto ephemeral serverless functions. Instead, it establishes clean service boundaries, atomic PostgreSQL concurrency controls for inventory and coupons, cryptographic webhook verification for payments, hybrid in-memory + `HttpOnly` cookie JWT authentication, and server-mediated Server-Sent Events (SSE) extension points for a future AI shopping assistant.

### Recommended Primary Stack At-a-Glance

| Layer | Primary Recommendation | Runner-Up / Conditional Alternative | Key Architectural Rationale |
|---|---|---|---|
| **Frontend Framework & Bundler** | **React + Vite + React Router (`react-router` v7+)** | Next.js (if SSR/SEO becomes primary) | CRA is deprecated; Vite provides fast HMR, clean ESM builds, and explicit `VITE_*` public env scoping. |
| **Frontend Hosting** | **Vercel (Static SPA + `vercel.json`)** | Cloudflare Pages | Zero-config edge CDN for static Vite bundles with `vercel.json` catch-all SPA rewrites. |
| **Client & Server State** | **Zustand + TanStack Query** | Redux Toolkit + RTK Query | Separates client UI/guest cart (`~1.2 kB` Zustand `persist`) from DRF server cache (TanStack Query) with minimal boilerplate. |
| **Backend Framework** | **Django 5.2 LTS + DRF + `django-filter`** | Django 6.x (verify 3rd-party 2FA/Axes support) | Mature ORM, `transaction.atomic()` + `select_for_update()`, built-in Admin with inline variants, and strong security defaults. |
| **Backend Hosting** | **Render (Persistent Web Service + WhiteNoise)** | Railway (Runner-Up); **Avoid** Vercel Serverless for Django | Persistent Gunicorn/Uvicorn process supports `conn_max_age`, `django-axes`, WhiteNoise, up to 100-min SSE streams, and WebSockets. |
| **Primary Database** | **Neon PostgreSQL (Serverless + PgBouncer)** | Supabase PostgreSQL | Pure Postgres without redundant BaaS layers; 1 GB free tier/project, DB branching, zero 7-day pause, built-in `pgvector`. |
| **Media Storage & CDN** | **Cloudinary** | Supabase Storage (if consolidating DB+Storage) | Multi-CDN + `f_auto,q_auto` (AVIF/WebP) transforms for LCP Core Web Vitals; 25 monthly free credits with no 7-day pause. |
| **Payments & Webhooks** | **Stripe (Global Primary)** / **Razorpay (India Primary)** via **Adapter Pattern** | Single-provider integration | Stripe delivers best-in-class global DX (`stripe listen`, `<PaymentElement />`); Razorpay is mandatory for India UPI Intent & INR compliance. |
| **Future AI Chatbot** | **`google-genai` / `openai` (or LangGraph) + `pgvector` + ASGI (`UvicornWorker`) SSE** | Django Channels (`wss://`) if full-duplex voice/collab added | Reuses Neon `pgvector` + Render ASGI streaming (`async def` generator) + `fetch` `ReadableStream` without client-side `EventSource` header limits or WSGI worker starvation. |

---

## 2. Structured Stack Comparisons & Recommendations

Each open technology decision in the requirements is evaluated across operational fit, security, Django/React ergonomics, limits, and future AI readiness.

### 2.1 Database Stack: Neon vs. Supabase PostgreSQL

| Dimension | Neon (Serverless PostgreSQL) | Supabase PostgreSQL |
|---|---|---|
| **Architecture** | Decoupled storage and compute; auto-suspends compute after 5 min idle; instant copy-on-write DB branching. | Dedicated always-on Postgres instance per project bundled with BaaS services (GoTrue Auth, PostgREST, Storage, Realtime). |
| **Connection Pooling** | Built-in **PgBouncer** (transaction pooling via `-pooler` hostname); separate direct endpoint for migrations. | Built-in **Supavisor** (transaction pooling on port `6543`; session/direct connection on port `5432`). |
| **Django & `psycopg3` Caveats** | Transaction pooling requires `?sslmode=require`, `disable_server_side_cursors=True`, `OPTIONS={'prepare_threshold': None}`, and `conn_health_checks=True` (`conn_max_age=0` or `300` for scale-to-zero). | Identical transaction-pooler constraints on port `6543` (`disable_server_side_cursors=True`, `prepare_threshold: None`, `?sslmode=require`). |
| **Free Tier Limits** | **1 GB storage/project** (up to 20 GB total), **100 CU-hours/mo** (up to 0.25 CU / 1 GB RAM), **100 projects**, 10 branches/project, **no 7-day hard pause**. | **500 MB DB/project**, shared CPU / 500 MB RAM, **max 2 active projects**, **pauses after 7 days of inactivity** (manual resume required). |
| **Paid Tier Model** | Pay-as-you-go CU-hours + storage (`~$0.35/GB-mo`); idle staging branches cost near $0. | Flat **$25/mo Pro** (always-on Micro, 8 GB disk included, 100 GB storage, 250 GB egress). |
| **`pgvector` (Future AI)** | Native `CREATE EXTENSION vector;` supported out of the box (`ivfflat`/`hnsw`). | Native `CREATE EXTENSION vector;` supported out of the box. |
| **Fit for Django-First App** | **High** — pure Postgres without redundant Auth/PostgREST surfaces; branching pairs cleanly with PR migrations. | **Medium** — BaaS features duplicate Django Auth, DRF, and Admin unless Supabase Storage/Realtime are adopted. |

**Recommendation: Neon PostgreSQL (Primary)**  
Django owns authentication (`SimpleJWT` + `django-two-factor-auth`), ORM models, permissions, and Admin. Neon provides twice the free database storage (`1 GB` vs `500 MB`), `1 GB` RAM compute bursts, zero 7-day inactivity pauses, database branching for migration verification, native PgBouncer pooling, and `pgvector` for the future chatbot.

> **Mandatory PgBouncer / Supavisor Pooling Caveats:**  
> In transaction pooling mode, PgBouncer swaps physical PostgreSQL backend connections between transactions. Consequently:
> 1. **Enforce TLS:** Append `?sslmode=require` (or `ssl_require=True` in `dj-database-url`).
> 2. **Disable Server-Side Cursors:** Set `disable_server_side_cursors=True` (`DISABLE_SERVER_SIDE_CURSORS = True`), otherwise `QuerySet.iterator()` fails with `InvalidCursorName: cursor "_django_curs_..." does not exist`.
> 3. **Disable Implicit `psycopg3` Prepared Statements:** Set `OPTIONS['prepare_threshold'] = None` to prevent `ERROR: prepared statement "s_1" does not exist` across swapped pooled connections (unless running PgBouncer `>= 1.22` with `max_prepared_statements > 0` and `psycopg >= 3.2`).
> 4. **Enable Health Checks:** Set `conn_health_checks=True` (`CONN_HEALTH_CHECKS = True`) alongside `conn_max_age=300` (or `0` in serverless) so Django transparently recycles connections dropped during Neon's 5-minute scale-to-zero idle suspension.
> 5. **Direct URL for Migrations:** Run `python manage.py migrate` against the unpooled direct connection string (`DIRECT_DATABASE_URL`) rather than `-pooler`.

---

### 2.2 Media Storage: Supabase Storage vs. Cloudinary

| Dimension | Supabase Storage | Cloudinary |
|---|---|---|
| **Core Purpose** | S3-compatible object storage bucket integrated with Supabase RLS policies. | Programmable Digital Asset Management (DAM) & media transformation CDN. |
| **Upload Security Patterns** | **Django-proxied:** Django validates file (`python-magic` + Pillow + 5 MB cap) then uploads via `supabase-py` using `SUPABASE_SERVICE_KEY`. **Direct signed:** `create_signed_upload_url()` bypasses Django byte inspection unless a post-upload webhook scans objects. | **Django-proxied:** Django validates file then calls `cloudinary.uploader.upload()`. **Direct signed:** Django issues a short-lived HMAC signature (`cloudinary.utils.api_sign_request`) with `allowed_formats=['jpg','png','webp']` and `max_file_size` enforced by Cloudinary ingest. |
| **Image Optimization & LCP** | Global CDN; image resizing/transforms are **paid-tier only** (unavailable on free tier). | Tier-1 multi-CDN (Akamai/Fastly/CloudFront); automatic `f_auto` (AVIF/WebP), `q_auto`, responsive crop/resize URLs (`w_400,h_400,c_fill,g_auto`) on **all tiers**. |
| **Free Tier & Scaling** | **1 GB storage**, **5 GB egress** (+5 GB cached), **pauses after 7 days** of project inactivity; Pro starts at **$25/mo**. | **25 credits/mo** (1 credit = 1 GB storage OR 1 GB bandwidth OR 1,000 transformations), **never pauses for inactivity**; Plus ~$89/mo+. |
| **Django Integration** | `supabase-py` or S3-compatible `django-storages`; requires manual thumbnail generation pipelines. | Official `cloudinary` Python SDK / `django-cloudinary-storage`; zero backend thumbnail worker needed. |

**Recommendation: Cloudinary (Primary)**  
E-commerce conversion and Core Web Vitals (LCP/CLS) depend heavily on serving right-sized AVIF/WebP product thumbnails and zoom images. Cloudinary handles `f_auto,q_auto` optimization at the CDN edge without inactivity pauses. Pair Cloudinary with Django's strict pre-upload validation pipeline (extension whitelist, `python-magic` MIME verification, Pillow `verify()` + re-encode, SVG blocking, 5 MB limit) before calling `cloudinary.uploader.upload()` (or enforce signed upload parameters via `api_sign_request`). *(Conditional fallback: choose Supabase Storage only if the team consolidates on Supabase PostgreSQL under a single vendor bill.)*

---

### 2.3 Payments & Webhooks: Razorpay vs. Stripe

| Dimension | Stripe | Razorpay |
|---|---|---|
| **Target Geography & Currencies** | Global-first (**40+ countries**, **135+ currencies**); India onboarding is invite-only/export-oriented. | India-first (**RBI Payment Aggregator licensed**); INR domestic + 135+ international currencies. |
| **Payment Methods & UX** | Embedded `<PaymentElement />` (`@stripe/react-stripe-js`) or Checkout Sessions; Cards, Apple Pay, Google Pay, Link (**PCI DSS SAQ A**). | Standard Checkout hosted modal (`checkout.js` / `react-razorpay`); **UPI Intent**, Netbanking, RuPay, Domestic Cards, Wallets (**PCI DSS SAQ A**). |
| **Typical Transaction Fees** | `~2.9% + $0.30` US domestic; `~3.3–4.3%+` (+`~2%` FX) for India export cards. | `~2% + GST` domestic UPI/cards; `~3% + GST` international cards. |
| **Backend SDK & Webhook Crypto** | `stripe` Python SDK; `Stripe-Signature` header verified via `stripe.Webhook.construct_event(payload=request.body, sig_header=sig, secret=whsec_...)` (includes timestamp replay check). | `razorpay` Python SDK; `X-Razorpay-Signature` verified via `client.utility.verify_webhook_signature(raw_body, sig, RAZORPAY_WEBHOOK_SECRET)` (HMAC-SHA256 via `hmac.compare_digest`). |
| **Local Development & Testing DX** | Gold-standard DX: **Stripe CLI** (`stripe listen --forward-to` + `stripe trigger`) delivers webhooks to `localhost` without public tunnels. Test cards (`4242...`). | Test Mode (`rzp_test_*`), test cards + `success@razorpay` UPI; local webhook testing requires a public HTTPS tunnel (e.g., `zrok`; some generic tunnel domains are restricted). |

**Recommendation: Stripe (Global Primary) / Razorpay (India Primary) via Adapter Pattern**  
- **If targeting Global / US / EU customers:** Select **Stripe** as the primary gateway for multi-currency coverage, embedded `<PaymentElement />` UX, built-in replay protection in `construct_event`, and frictionless local webhook testing via Stripe CLI.
- **If targeting India domestic customers:** Select **Razorpay** as the primary gateway because **UPI Intent**, domestic INR pricing (`~2% + GST`), and RBI PA compliance are non-negotiable for Indian conversion rates.
- **Engineering Architecture:** Implement a thin `PaymentProvider` adapter interface in Django (`create_payment_session()`, `verify_webhook()`) so switching primary gateways or routing INR traffic to Razorpay and USD/EUR traffic to Stripe requires zero changes to `Order` or `Cart` business logic.

---

### 2.4 Backend Hosting: Render / Railway vs. Vercel Serverless (`vercel.json`) for Django

| Dimension | Render (Recommended Primary) | Railway (Runner-Up) | Vercel Serverless (`@vercel/python`) |
|---|---|---|---|
| **Execution Model** | Persistent Gunicorn / Uvicorn container. | Persistent Gunicorn / Uvicorn container (Nixpacks/Dockerfile). | Ephemeral serverless functions (Python 3.12–3.14 via `vercel.json`). |
| **Cold Starts** | None on Starter+ (`$7/mo`); `~30–60s` on Free (sleeps after 15 min idle). | None on Hobby/Pro (`$5/mo` base + usage). | Cold starts on idle scale-to-zero (mitigated, not eliminated, by Fluid Compute). |
| **PostgreSQL & `select_for_update()`** | Persistent sockets (`conn_max_age=300` + `conn_health_checks=True`); full `select_for_update()` support (`DISABLE_SERVER_SIDE_CURSORS=True` for Neon `-pooler`). | Same persistent connection ergonomics. | Must use `conn_max_age=0` + external pooler + `DISABLE_SERVER_SIDE_CURSORS=True`; 500 MB uncompressed bundle cap. |
| **Streaming & Future AI Chatbot** | Up to **100 min** HTTP/SSE request ceiling; **WebSockets** with no fixed timeout. | **15 min** public HTTP timeout; **WebSockets** supported. | **300s** (Hobby) / **800s GA** (Pro) Fluid Compute ceiling; requires `VERCEL_FORCE_PYTHON_STREAMING=1`; **no native WebSockets**. |
| **`django-axes`, Static Files & Workers** | Native `whitenoise`, persistent background workers (Celery/RQ), cron jobs. | Native `whitenoise`, visual multi-service canvas for workers & Redis. | Ephemeral read-only FS breaks `FileSystemCache`/`LocMemCache` for `django-axes` (forces external Redis) and prevents Celery daemons. |
| **Pricing Model** | Predictable flat pricing (`$7/mo` Starter web + `$0` Neon free or `$6/mo` Basic Postgres; note Render's free Postgres expires after 30 days). | Usage-based (`$5/mo` Hobby includes `$5` credit; metered RAM/CPU/egress). | Hobby `$0` (non-commercial only) / Pro `$20/mo/seat`. |

**Recommendation: Render for Django Backend (Railway Runner-Up); Avoid Vercel Serverless for Django**  
Keep **Vercel strictly for the React + Vite SPA** and host **Django + DRF on Render** (paired with **Neon PostgreSQL**, avoiding Render's 30-day-expiring free Postgres). Render's persistent Gunicorn/Uvicorn containers give predictable `$7/mo` always-on pricing, seamless WhiteNoise static serving for Django Admin, native `django-axes` reliability, background worker support, and a 100-minute HTTP/SSE timeout ceiling ideal for the future AI chatbot. **Railway** is an equally capable runner-up if the team prefers metered usage billing and a multi-service canvas, though its 15-minute HTTP ceiling is tighter for long-lived streams.

---

### 2.5 Frontend State Management: Redux Toolkit vs. Zustand vs. React Context

| Dimension | Redux Toolkit (`@reduxjs/toolkit`) | Zustand + TanStack Query (Recommended) | React Context (`createContext` / `useContext`) |
|---|---|---|---|
| **Architecture** | Centralized Flux store, slices, reducers, `<Provider>` wrapper. | Atomic hook-based stores (no `<Provider>`) + dedicated async server-cache manager. | Built-in React tree context + `useState`/`useReducer`. |
| **Bundle Footprint** | `~6–8 kB` gzipped (with `react-redux`). | `~1.2 kB` gzipped (Zustand) + `~13 kB` (TanStack Query). | `0 kB` (built into React). |
| **Boilerplate** | Moderate–High (store setup, slices, typed hooks). | Very Low (`create(...)` selector hooks + declarative `useQuery`/`useMutation`). | Low setup, high manual plumbing for caching, deduping, and race conditions. |
| **Server / Async State** | Built-in **RTK Query** (tags, cache invalidation). | **TanStack Query** (stale-while-revalidate, optimistic cart mutations, pagination, retries). | Manual `useEffect` + loading/error state (race-prone). |
| **Re-Render Isolation** | Fine-grained via `useSelector`. | Fine-grained via atomic selectors (`useAuthStore((s) => s.accessToken)`). | **Coarse:** every consumer re-renders whenever the context object value changes. |
| **Guest Cart Persistence** | Requires `redux-persist` or custom middleware. | Built-in `persist` middleware (`localStorage` for guest cart only; **never** auth tokens). | Manual `localStorage` synchronization. |

**Recommendation: Zustand + TanStack Query (Primary)**  
E-commerce applications naturally partition into **server state** (catalog listings, category/price filters, product details, server-synced cart, order history) and **client UI state** (in-memory JWT access token, anonymous guest cart prior to login, slide-over cart/filter drawers, checkout step, and AI chat drawer state). **TanStack Query** eliminates manual `useEffect` fetch bugs and keeps catalog/order caches synchronized via `queryClient.invalidateQueries()`, while **Zustand** manages ephemeral UI state and persisted guest cart items in `~1.2 kB` with zero provider boilerplate. *(Runner-up: Redux Toolkit + RTK Query if an enterprise engineering standard mandates single-store Flux conventions.)*

---

## 3. System Architecture & Modern Web Guidance Alignment

### 3.1 End-to-End Architecture & Domain / Cookie Topology

Production uses a decoupled frontend/backend architecture:
- **Frontend:** Static React + Vite SPA served globally from Vercel Edge CDN.
- **Backend:** Gunicorn (WSGI for Phases 1–5; transitioning to **ASGI via `uvicorn.workers.UvicornWorker` + `config/asgi.py`** in Phase 6 for non-blocking SSE streaming) Django + DRF service on Render, serving `/api/*`, `/<ADMIN_URL>/*`, and `/static/*` via WhiteNoise.
- **Data & Media:** Neon PostgreSQL (pooled `-pooler` URL with `?sslmode=require` for app queries; direct URL for migrations; future `pgvector`) + Cloudinary CDN for optimized AVIF/WebP product media.
- **External Gateways:** Stripe / Razorpay APIs + signed webhooks (`POST /api/payments/webhook/stripe/` & `/api/payments/webhook/razorpay/`, or unified `/api/payments/webhook/` compatibility dispatch).

#### Critical Cross-Origin Cookie Topology (`HttpOnly; Secure; SameSite=Lax`)
Hosting the frontend on `*.vercel.app` and the backend on `*.onrender.com` places them on **different registrable domains (eTLD+1)**—meaning browsers treat every API request as **cross-site**. Under modern browser rules, **`SameSite=Lax` cookies are dropped on cross-site XHR/`fetch` POST requests** (breaking `/api/auth/token/refresh/`), while `SameSite=None; Secure` is blocked by Safari ITP and Brave Shields third-party cookie protections.

Therefore, production **MUST** adopt one of two same-site/same-origin topologies:

1. **Option A — Custom Subdomains under One Root Domain (Strongly Preferred for Production):**
   - Frontend on Vercel: `https://www.yourdomain.com` (or `https://shop.yourdomain.com`)
   - Backend on Render: `https://api.yourdomain.com`
   - Both share the registrable site `yourdomain.com`, making requests **same-site** across Chrome, Safari, Firefox, and Brave.
   - Django issues the refresh cookie with `HttpOnly; Secure; SameSite=Lax; Domain=.yourdomain.com; Path=/api/auth/` alongside `CORS_ALLOW_CREDENTIALS = True`, `CORS_ALLOWED_ORIGINS = ["https://www.yourdomain.com"]`, and `CSRF_TRUSTED_ORIGINS = ["https://www.yourdomain.com"]`.
   - *Cross-Subdomain CSRF Bootstrap & Sibling Hardening:* Because JavaScript on `www.yourdomain.com` cannot read a host-only `csrftoken` cookie scoped to `api.yourdomain.com`, configure `CSRF_COOKIE_DOMAIN = os.environ.get("CSRF_COOKIE_DOMAIN", ".yourdomain.com")` (note: the `__Host-` cookie prefix is **forbidden** whenever `Domain` is set and is strictly reserved for Option B) and expose **`GET /api/auth/csrf/`** (`@ensure_csrf_cookie`) returning `{ "csrfToken": get_token(request) }`. Because a `.yourdomain.com` cookie or `Sec-Fetch-Site: same-site` header would otherwise trust sibling subdomains (e.g., `blog.yourdomain.com`), cookie-authenticated DRF views (`/api/auth/token/refresh/` and `/api/auth/logout/`) **MUST** explicitly enforce `@method_decorator(csrf_protect, name="dispatch")` **AND** validate strict `Origin == "https://www.yourdomain.com"` equality (never relying on `Sec-Fetch-Site: same-site` alone).

2. **Option B — Vercel Rewrite Proxy (Staging / `.vercel.app` without Custom Domain):**
   - Configure `vercel.json` to proxy `/api/:path*` to `https://your-backend.onrender.com/api/:path*`.
   - From the browser's perspective, `/api/*` is **same-origin**, so `__Host-refresh_token` (`HttpOnly; Secure; SameSite=Lax; Path=/`, with `CSRF_COOKIE_DOMAIN = None`) works on `.vercel.app` without third-party cookie blocking.
   - **Caveats of Option B:** Vercel's edge/serverless proxy imposes a **~4.5 MB request body cap** (which conflicts with 5 MB multipart image uploads—mitigated by capping admin uploads to 4 MB or using direct signed Cloudinary uploads) and limits long-running proxy responses (making Option A mandatory once the future SSE AI chatbot ships).

### 3.2 Overall System Architecture Flowchart

```mermaid
flowchart TB
    Browser["User Browser (React + Vite SPA)"]
    Vercel["Vercel Edge CDN (www.yourdomain.com)"]
    Cloudinary["Cloudinary Media CDN (AVIF / WebP / Signed Upload)"]
    Render["Render Web Service (Gunicorn / Uvicorn ASGI + Django + DRF + WhiteNoise)"]
    NeonPool["Neon PgBouncer Pooler (-pooler, ?sslmode=require)"]
    NeonDirect["Neon Direct Postgres (Migrations + pgvector)"]
    Gateway["Payment Gateway (Stripe / Razorpay)"]
    FutureLLM["Future LLM API (Gemini / OpenAI) + RAG"]

    Browser -->|"HTTPS Static Assets + SPA"| Vercel
    Browser -->|"HTTPS Optimized Product Images"| Cloudinary
    Browser -->|"HTTPS REST + Bearer JWT + HttpOnly Cookie (api.yourdomain.com)"| Render
    Render -->|"Transaction-Pooled SQL (select_for_update)"| NeonPool
    NeonPool -->|"Pooled Backend Conn"| NeonDirect
    Render -->|"Server-Side Order / PaymentIntent"| Gateway
    Render -->|"Cloudinary SDK Upload / HMAC Sign"| Cloudinary
    Gateway -->|"Async Signed Webhook POST /api/payments/webhook/"| Render
    Render -.->|"Future ASGI SSE Streaming + PII-Redacted Prompts"| FutureLLM
```

### 3.3 Alignment with `/modern-web-guidance` (v1.0.4)

| Guidance Area | Baseline / Availability | Concrete Engineering Requirement for `EcomSite` |
|---|---|---|
| **Bundler & Framework** | Baseline | Use **Vite + React + React Router (`react-router` v7+)**; do not scaffold with sunset CRA. Keep CSS `:root` / `@starting-style` rules unscoped; generate unique accessible IDs with React `useId()`. |
| **Security Headers & COOP** | Baseline | Enforce HTTPS + staged HSTS (`max-age=31536000; includeSubDomains; preload`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `frame-ancestors 'none'` + `X-Frame-Options: DENY`, and **`Cross-Origin-Opener-Policy: same-origin-allow-popups`** (critical so Razorpay checkout popups and OAuth windows retain `window.opener` instead of breaking under strict `same-origin`). |
| **CSP, Trusted Types & DOM Sinks** | Baseline / Limited (`setHTML`) | Configure strict CSP in `vercel.json` (`object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`, `trusted-types dompurify default;`, `require-trusted-types-for 'script'`, `Reporting-Endpoints`, staging via `Content-Security-Policy-Report-Only` while auditing third-party Stripe/Razorpay loaders). Never use `innerHTML`, `outerHTML`, `eval`, or raw `dangerouslySetInnerHTML`. For rich product descriptions or future AI Markdown output, sanitize via code-split `import('dompurify')` (`ALLOWED_TAGS`/`ALLOWED_ATTR`, `ALLOW_ARIA_ATTR: false`, `ALLOW_DATA_ATTR: false`, `KEEP_CONTENT: false`, `RETURN_TRUSTED_TYPE: true`); note that native `Element.setHTML()` does **not** execute `DOMPurify`'s `afterSanitizeAttributes` hook, so link-bearing AI Markdown **MUST** either use `DOMPurify.sanitize(..., { RETURN_TRUSTED_TYPE: true })` consistently OR run a post-sanitization DOM pass over `el.querySelectorAll("a[href]")` after `el.setHTML()` (or omit `"a"`/`"href"` from `setHTML()`), validating `href` via `new URL(href, window.location.origin)` (`parsed.protocol === "https:" && !parsed.username && !parsed.password && TRUSTED_ORIGINS.has(parsed.origin)`) with `rel="noopener noreferrer"`. |
| **Logout Hygiene** | Baseline | Send `Clear-Site-Data: "cookies", "storage", "cache"` from `api.yourdomain.com/api/auth/logout/` alongside clearing the `HttpOnly` refresh cookie. *(Origin-scope note: sent from `api.`, this header clears `api.yourdomain.com` storage/cache and `.yourdomain.com` cookies including domain-scoped `csrftoken`, NOT `www.yourdomain.com` `localStorage`; React must still explicitly call `useAuthStore.getState().clearAuth()`.)* |
| **Native `<dialog>` & Popovers** | Baseline (`<dialog>`) / Newly Available (`popover`) | Use native `<dialog>` + `.showModal()` via React `ref` for checkout confirmation, quick-view, and delete confirmations (eliminating custom focus traps and manual `aria-modal`); apply `overscroll-behavior: contain` on `dialog:modal`, and apply **both** `overflow: hidden; overscroll-behavior: contain;` on `dialog::backdrop` (mandatory—without `overflow: hidden`, `::backdrop` is not a scroll container and ignores `overscroll-behavior`). Use `<dialog popover>` for the non-modal filter drawer and future AI chat drawer (with feature-detected `@oddbird/popover-polyfill` if legacy browser support is required). |
| **LCP, CLS & Image Priority** | Baseline | Give only the primary hero / product detail image `fetchpriority="high"` + eager load + explicit `width`/`height` + `<picture>` with AVIF/WebP `<source>` (`f_auto,q_auto` from Cloudinary). Never combine `fetchpriority="high"` with `loading="lazy"`. Use `loading="lazy"` on below-the-fold catalog cards and pair `content-visibility: auto;` with `contain-intrinsic-size: auto 320px;` on long product grids to prevent layout shift and scrollbar jumping. Keep catalog `Cache-Control: no-cache` (never `no-store`) to preserve bfcache; use `no-store` only for `/checkout` and auth responses. |
| **INP 50ms Rule & Code Splitting** | Baseline | Keep synchronous event handlers `< 50ms`; yield `50–250ms` tasks via `scheduler.yield()` (`setTimeout(0)` fallback); route-split heavy checkout/admin/chat bundles via dynamic `import()`. |
| **Accessible Autofill Forms** | Baseline | Use semantic `<form>`, `<label for>`, `autocomplete` tokens (`email`, `current-password`, `new-password`, `shipping address-line1`, `cc-number`, `cc-exp`, `cc-csc`), `spellcheck="false"` on email/username, allow password pasting, use `type="text" inputmode="numeric"` (not `type="number"`) for OTP/card fields, place format hints **above** inputs via `aria-describedby`, and set `enterkeyhint` (`search`/`next`/`done`). |
| **IME-Safe Enter Submit** | Baseline | Search bar and future AI chat `<textarea>` must guard Enter-to-submit against CJK/IME composition (`!e.nativeEvent.isComposing && e.keyCode !== 229` plus `< 50ms` `compositionend` timestamp guard for Safari WebKit bug 165004) alongside an explicit `<button type="submit">`. |
| **Gated Experimental AI APIs** | **Excluded (Volatile / Origin Trial)** | Per `/modern-web-guidance` gating policy, **do not** depend on Chrome's `LanguageModel` (Volatile) or `WebMCP` (Origin Trial) for production features. Use cross-browser server-mediated SSE (`fetch` + `ReadableStream`). |

---

## 4. Database & Media Storage Stack

### 4.1 Neon PostgreSQL Configuration (`DATABASE_URL` & Pooling)

Provision two connection strings from the Neon dashboard:
1. **`DATABASE_URL` (Pooled Runtime URL):** Uses Neon's `-pooler` hostname and appends `?sslmode=require` (e.g., `postgresql://app_user:<password>@ep-cool-mode-123456-pooler.us-east-2.aws.neon.tech/ecom_db?sslmode=require`).
2. **`DIRECT_DATABASE_URL` (Unpooled Migration URL):** Uses the non-pooler hostname with `?sslmode=require` for `python manage.py migrate` and `CREATE EXTENSION IF NOT EXISTS vector;` in CI/CD release steps.

```python
# config/settings.py (Database Section)
import os
import dj_database_url

DATABASES = {
    "default": dj_database_url.config(
        default=os.environ.get("DATABASE_URL"),
        conn_max_age=int(os.environ.get("DB_CONN_MAX_AGE", "300")),
        conn_health_checks=True,
        ssl_require=True,
        disable_server_side_cursors=True,
    )
}
# Required for psycopg3 behind PgBouncer in transaction pooling mode
DATABASES["default"].setdefault("OPTIONS", {})
DATABASES["default"]["OPTIONS"]["sslmode"] = "require"
DATABASES["default"]["OPTIONS"]["prepare_threshold"] = None
```

> **Driver Choice:** Install `"psycopg[binary]>=3.2,<4.0"` and `dj-database-url>=2.2.0`. Django 5.2 LTS automatically binds `django.db.backends.postgresql` to `psycopg` (psycopg3).

### 4.2 Complete Relational Schema & Django Model Specifications

All financial figures use fixed-point `DecimalField(max_digits=10, decimal_places=2)` (never `FloatField`) on orders/products, and integer minor units (`BigIntegerField` cents/paise) on `Payment` records to match Stripe and Razorpay APIs exactly.

```python
# apps/accounts/models.py
import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]
```

```python
# apps/catalog/models.py
import uuid
from django.db import models

class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children"
    )
    is_active = models.BooleanField(default=True)

class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=240, unique=True)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    primary_image_url = models.URLField(max_length=500, blank=True)
    cloudinary_public_id = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["is_active", "category"]),
            models.Index(fields=["base_price"]),
        ]

class ProductVariant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    sku = models.CharField(max_length=64, unique=True)
    size = models.CharField(max_length=32, blank=True)
    color = models.CharField(max_length=48, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Authoritative checkout price
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "size", "color"], name="uniq_variant_product_size_color"
            )
        ]
```

```python
# apps/orders/models.py
import uuid
from django.conf import settings
from django.db import models
from apps.catalog.models import ProductVariant

class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart"
    )
    updated_at = models.DateTimeField(auto_now=True)

class CartItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["cart", "variant"], name="uniq_cart_variant"),
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="chk_cart_qty_gte_1"),
        ]

class Coupon(models.Model):
    class DiscountType(models.TextChoices):
        PERCENT = "PERCENT", "Percent"
        FIXED = "FIXED", "Fixed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=40, unique=True)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_total_uses = models.PositiveIntegerField(null=True, blank=True)
    times_used = models.PositiveIntegerField(default=0)
    single_use_per_user = models.BooleanField(default=True)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    is_active = models.BooleanField(default=True)

class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Payment"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Payment Failed"
        SHIPPED = "SHIPPED", "Shipped"
        CANCELLED = "CANCELLED", "Cancelled"
        REFUNDED = "REFUNDED", "Refunded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )
    order_number = models.CharField(max_length=32, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    coupon = models.ForeignKey(Coupon, null=True, blank=True, on_delete=models.SET_NULL)
    subtotal_amount = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    shipping_address = models.JSONField(default=dict)
    idempotency_key = models.CharField(max_length=64, null=True, blank=True)
    expires_at = models.DateTimeField(db_index=True)  # e.g., created_at + 15 min TTL for PENDING orders
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "idempotency_key"],
                condition=models.Q(idempotency_key__isnull=False) & ~models.Q(idempotency_key=""),
                name="uniq_order_user_idempotency_key",
            )
        ]

class CouponRedemption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    coupon = models.ForeignKey(Coupon, on_delete=models.PROTECT, related_name="redemptions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="coupon_redemption")
    is_single_use_coupon = models.BooleanField(default=True)
    redeemed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["coupon", "user"],
                condition=models.Q(is_single_use_coupon=True),
                name="uniq_single_use_coupon_user",
            )
        ]

class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT)
    sku_snapshot = models.CharField(max_length=64)
    title_snapshot = models.CharField(max_length=220)
    unit_price_snapshot = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="chk_order_item_qty_gte_1"),
        ]

class Payment(models.Model):
    class Provider(models.TextChoices):
        STRIPE = "STRIPE", "Stripe"
        RAZORPAY = "RAZORPAY", "Razorpay"

    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="payment")
    provider = models.CharField(max_length=16, choices=Provider.choices)
    provider_order_id = models.CharField(max_length=128, unique=True)  # pi_... or order_...
    provider_payment_id = models.CharField(max_length=128, blank=True)
    amount_minor = models.BigIntegerField()  # cents (USD) or paise (INR)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.CREATED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class WebhookEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(
        Payment, null=True, blank=True, on_delete=models.SET_NULL, related_name="webhook_events"
    )
    provider = models.CharField(max_length=16, choices=Payment.Provider.choices)
    event_id = models.CharField(max_length=128)
    event_type = models.CharField(max_length=64)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["provider", "event_id"], name="uniq_webhook_provider_event"),
        ]
```

#### Future AI Chatbot Database Extension Hooks (Neon `pgvector`)
Enable `CREATE EXTENSION IF NOT EXISTS vector;` in Neon and reserve these migration-ready models in `apps/assistant/models.py`:
- **`ProductEmbedding`:** `product` (`OneToOneField` to `Product`), `content_chunk` (`TextField`), `embedding` (`VectorField(dimensions=768)` or `1536` matching embedding model) indexed with HNSW (`cosine_ops`), `updated_at`.
- **`ChatSession`:** `id` (UUID), `user` (`ForeignKey` to `User`, nullable for guest sessions bound to a signed `HttpOnly` guest cookie/HMAC token), `created_at`, `expires_at` (TTL retention policy).
- **`ChatMessage`:** `id` (UUID), `session` (`ForeignKey` to `ChatSession`), `role` (`user|assistant|tool`), `redacted_content` (`TextField`), `created_at`.

### 4.3 Database ER & Media Storage Diagrams

```mermaid
erDiagram
    USER ||--o| CART : "owns"
    USER ||--o{ ORDER : "places"
    USER ||--o{ COUPON_REDEMPTION : "redeems"
    USER |o--o{ CHAT_SESSION : "starts"
    CATEGORY ||--o{ CATEGORY : "parents"
    CATEGORY ||--o{ PRODUCT : "contains"
    PRODUCT ||--o{ PRODUCT_VARIANT : "has"
    PRODUCT ||--o| PRODUCT_EMBEDDING : "indexes"
    CART ||--o{ CART_ITEM : "holds"
    PRODUCT_VARIANT ||--o{ CART_ITEM : "referenced_in"
    ORDER ||--o{ ORDER_ITEM : "contains"
    PRODUCT_VARIANT ||--o{ ORDER_ITEM : "purchased_as"
    COUPON ||--o{ ORDER : "applied_to"
    COUPON ||--o{ COUPON_REDEMPTION : "tracked_by"
    ORDER ||--o| COUPON_REDEMPTION : "locks"
    ORDER ||--o| PAYMENT : "settled_by"
    PAYMENT |o--o{ WEBHOOK_EVENT : "logged_by"
    CHAT_SESSION ||--o{ CHAT_MESSAGE : "logs"

    USER {
        uuid id PK
        varchar email UK
        varchar password
        boolean is_staff
    }
    CATEGORY {
        uuid id PK
        varchar name
        varchar slug UK
        uuid parent_id FK
    }
    PRODUCT {
        uuid id PK
        uuid category_id FK
        varchar title
        varchar slug UK
        decimal(10,2) base_price
        varchar primary_image_url
    }
    PRODUCT_VARIANT {
        uuid id PK
        uuid product_id FK
        varchar sku UK
        varchar size
        varchar color
        decimal(10,2) price
        int stock
    }
    CART {
        uuid id PK
        uuid user_id FK
    }
    CART_ITEM {
        uuid id PK
        uuid cart_id FK
        uuid variant_id FK
        int quantity
    }
    COUPON {
        uuid id PK
        varchar code UK
        varchar discount_type
        decimal(10,2) discount_value
        boolean single_use_per_user
    }
    COUPON_REDEMPTION {
        uuid id PK
        uuid coupon_id FK
        uuid user_id FK
        uuid order_id FK
        boolean is_single_use_coupon
    }
    ORDER {
        uuid id PK
        uuid user_id FK
        varchar order_number UK
        varchar status
        decimal(10,2) total_amount
        varchar idempotency_key
        timestamp expires_at
    }
    ORDER_ITEM {
        uuid id PK
        uuid order_id FK
        uuid variant_id FK
        decimal(10,2) unit_price_snapshot
        int quantity
    }
    PAYMENT {
        uuid id PK
        uuid order_id FK
        varchar provider
        varchar provider_order_id UK
        bigint amount_minor
        varchar status
    }
    WEBHOOK_EVENT {
        uuid id PK
        uuid payment_id FK
        varchar provider
        varchar event_id
        varchar event_type
        timestamp processed_at
    }
    PRODUCT_EMBEDDING {
        uuid id PK
        uuid product_id FK
        vector embedding
    }
    CHAT_SESSION {
        uuid id PK
        uuid user_id FK
        timestamp expires_at
    }
    CHAT_MESSAGE {
        uuid id PK
        uuid session_id FK
        varchar role
    }
```

### 4.4 Public Media Bucket & Pre-Upload Security Pipeline (Cloudinary)

Every product image upload passes through a strict 5-stage validation pipeline before touching Cloudinary (using **Django-proxied uploads** for Admin/Staff product management, keeping `CLOUDINARY_API_SECRET` exclusively on Render):

1. **Size Cap (`<= 5 MB`):** Reject `uploaded_file.size > 5 * 1024 * 1024` immediately before loading into memory.
2. **Extension Whitelist:** Normalize lowercase suffix via `pathlib.Path(uploaded_file.name).suffix.lower()`; permit **only** `{".jpg", ".jpeg", ".png", ".webp"}`.
3. **Magic-Byte MIME Verification:** Do **not** trust the HTTP `Content-Type` header. Read the first `2048` bytes and inspect via `python-magic` (`magic.from_buffer(head, mime=True)`); allow only `{"image/jpeg", "image/png", "image/webp"}`. **Explicitly block `image/svg+xml` and `.svg`** to prevent Stored XSS.
4. **Pillow Decompression-Bomb Guard, Structural Verify & Re-Encode:** Configure `Image.MAX_IMAGE_PIXELS = 16_777_216` (`4096 * 4096` cap, preventing decompression-bomb OOM on a 512 MB Render Starter container) and wrap `Image.open()` / `verify()` inside a **scoped** `with warnings.catch_warnings(): warnings.simplefilter("error", Image.DecompressionBombWarning)` block in the upload validator (preferred over process-global `warnings.simplefilter` mutation, which is unsafe across multi-threaded Gunicorn/Uvicorn workers), while also checking `width <= 4096 and height <= 4096` from header metadata before decoding—ensuring valid `4096x4096` images pass without warnings while oversized or bomb images raise cleanly before decoding. Call `Image.open(uploaded_file).verify()` to detect truncated/corrupted headers, then `uploaded_file.seek(0)`, re-open, and re-encode into a fresh `BytesIO` buffer (`RGB`/`RGBA` -> clean JPEG/PNG/WebP). Re-encoding strips trailing polyglot scripts and malicious EXIF payloads that `verify()` alone leaves intact.
5. **Cloudinary Upload & Delivery:** Call `cloudinary.uploader.upload(clean_buffer, folder="products/", resource_type="image", allowed_formats=["jpg", "png", "webp"], unique_filename=True)` and serve via `https://res.cloudinary.com/<cloud_name>/image/upload/f_auto,q_auto,w_800/<public_id>`.

```mermaid
flowchart LR
    Staff["Staff / Admin Upload"] -->|"1. Size <= 5 MB"| SizeCheck{"Size <= 5 MB?"}
    SizeCheck -->|"No"| Reject["400 ValidationError"]
    SizeCheck -->|"Yes"| ExtCheck{"Ext in .jpg .png .webp?"}
    ExtCheck -->|"No (e.g. .svg)"| Reject
    ExtCheck -->|"Yes"| MagicCheck{"python-magic MIME valid?"}
    MagicCheck -->|"No / image/svg+xml"| Reject
    MagicCheck -->|"Yes"| PillowCheck["Pillow verify() + seek(0) + Re-encode"]
    PillowCheck -->|"Corrupt"| Reject
    PillowCheck -->|"Clean Buffer"| CloudUpload["cloudinary.uploader.upload()"]
    CloudUpload -->|"Store public_id + URL"| NeonDB["Neon PostgreSQL"]
    CloudUpload -->|"f_auto,q_auto Edge Delivery"| ReactUI["React Storefront CDN"]
```

---

## 5. Backend API & Admin Specification

### 5.1 Core `settings.py` Configuration

- **Dependencies:** `Django>=5.2,<5.3`, `djangorestframework`, `djangorestframework-simplejwt`, `django-filter`, `django-cors-headers`, `dj-database-url>=2.2.0`, `psycopg[binary]>=3.2`, `whitenoise`, `argon2-cffi`, `django-axes`, `django-ipware`, `django-two-factor-auth`, `django-otp`, `cloudinary`, `python-magic`, `Pillow`, `stripe`, `razorpay`, `pip-audit`.
- **Middleware Order (Critical):** `SecurityMiddleware` -> `WhiteNoiseMiddleware` -> `CorsMiddleware` (must precede `CommonMiddleware`) -> `SessionMiddleware` -> `CommonMiddleware` -> `CsrfViewMiddleware` -> `AuthenticationMiddleware` -> `OTPMiddleware` -> `MessageMiddleware` -> `XFrameOptionsMiddleware` -> `AxesMiddleware` (must be last in `MIDDLEWARE`).

```python
# config/settings.py (Security, CORS, Passwords, Auth & Throttling Excerpt)
import os
from datetime import timedelta

DEBUG = os.environ.get("DEBUG", "False").lower() == "true"  # Must be False in prod
SECRET_KEY = os.environ["SECRET_KEY"]  # Enforced >= 50 random chars in production
ALLOWED_HOSTS = [h.strip() for h in os.environ["ALLOWED_HOSTS"].split(",") if h.strip()]

# Strict CORS (Wildcard '*' is illegal when CORS_ALLOW_CREDENTIALS = True)
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = [
    o.strip() for o in os.environ["CORS_ALLOWED_ORIGINS"].split(",") if o.strip()
]
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
# Option A (www. + api.): ".yourdomain.com"; Option B (Vercel same-origin rewrite): None
CSRF_COOKIE_DOMAIN = os.environ.get("CSRF_COOKIE_DOMAIN") or None
FRONTEND_ORIGIN = os.environ["FRONTEND_ORIGIN"]  # Strict single origin e.g. "https://www.yourdomain.com"

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "two_factor:login"
LOGIN_REDIRECT_URL = f"/{os.environ.get('ADMIN_URL', '').lstrip('/')}"  # Never fall back to nonexistent /accounts/profile/

# Password Hashing (Argon2id primary, PBKDF2 fallback)
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

INSTALLED_APPS = [
    "config.apps.CustomAdminConfig",  # Replaces "django.contrib.admin" so admin.site uses EnforceOTPAdminSite
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "axes",
    "django_otp",
    "django_otp.plugins.otp_static",
    "django_otp.plugins.otp_totp",
    "two_factor",
    "apps.accounts",
    "apps.catalog",
    "apps.orders",
    "apps.payments",
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=10),  # 5-15 min short-lived in-memory
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        # Standardize Render + Cloudflare on single-IP edge headers so DRF and django-axes agree 1:1:
        "apps.core.throttling.EdgeScopedRateThrottle",  # Delegates to axes/ipware (HTTP_CF_CONNECTING_IP -> HTTP_TRUE_CLIENT_IP -> REMOTE_ADDR) or NUM_PROXIES=k+1 XFF
    ),
    "DEFAULT_THROTTLE_RATES": {
        "auth": "5/minute",
        "password_reset": "3/minute",
        "checkout": "10/minute",
        "csp_report": "30/minute",
    },
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    # Do NOT set NUM_PROXIES = 1 alongside AXES_IPWARE_PROXY_COUNT = 1 (off-by-one bug):
    # On XFF "client, proxy1", DRF NUM_PROXIES=1 picks addrs[-1] (proxy1!), while ipware proxy_count=1 picks addrs[-2] (client).
    # Leave NUM_PROXIES unset (None) in Cloudflare single-IP header mode; set NUM_PROXIES = k + 1 (with IPWARE_STRICT = False) ONLY on Railway / non-CF XFF deployments.
}

# django-axes behind Render / Cloudflare reverse proxy
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_USERNAME_FORM_FIELD = "email"  # Matches User.USERNAME_FIELD = "email"
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
# Preferred behind Cloudflare: CF-Connecting-IP MUST precede True-Client-IP because Cloudflare Free/Pro/Business
# always overwrites CF-Connecting-IP whereas True-Client-IP is Enterprise-only.
# WARNING: Do NOT trust CF-Connecting-IP/True-Client-IP on Railway, non-CF proxies, or direct *.onrender.com origin
# paths lacking Authenticated Origin Pulls / Cloudflare IP allowlisting — use the XFF fallback below instead.
AXES_IPWARE_META_PRECEDENCE_ORDER = [
    "HTTP_CF_CONNECTING_IP",
    "HTTP_TRUE_CLIENT_IP",
    "REMOTE_ADDR",
]
# Mandatory fallback on Railway / non-Cloudflare proxies (enable ONLY after staging confirms >= k + 1 hops in XFF):
# AXES_IPWARE_META_PRECEDENCE_ORDER = ["HTTP_X_FORWARDED_FOR", "REMOTE_ADDR"]
# AXES_IPWARE_PROXY_ORDER = "left-most"  # Standard XFF (client, proxy1); python-ipware indexes chain[-(k+1)]
# AXES_IPWARE_PROXY_COUNT = k            # Paired with DRF REST_FRAMEWORK["NUM_PROXIES"] = k + 1 (NEVER equal!)
# IPWARE_STRICT = False                  # CRITICAL when edge proxy appends rather than strips client XFF (allows >= k proxies; default True rejects spoofed 3-entry XFF as None and bypasses lockout); optionally set AXES_IPWARE_PROXY_TRUSTED_IPS or strip client XFF at edge
```

### 5.2 Hybrid JWT Authentication Flow & Cookie/CSRF Hardening

To eliminate XSS token theft from `localStorage` while preserving seamless silent authentication across browser tabs and reloads:
1. **Access Token (10 min):** Returned in the JSON response body on `/api/auth/login/` and `/api/auth/token/refresh/`. Stored strictly in React JS memory (Zustand non-persisted slice) and sent via `Authorization: Bearer <token>`.
2. **Refresh Token (7 days):** Never returned to JS when issued as a cookie. Set by Django in an **`HttpOnly; Secure; SameSite=Lax; Path=/api/auth/`** cookie (with `Domain=.yourdomain.com` under Option A custom subdomains, or `__Host-refresh_token` with `Path=/` and `CSRF_COOKIE_DOMAIN = None` under Option B Vercel same-origin rewrite).
3. **Rotation & Blacklisting:** `ROTATE_REFRESH_TOKENS = True` + `BLACKLIST_AFTER_ROTATION = True` (`token_blacklist` migrations applied) guarantees every refresh token is single-use.
4. **Explicit DRF CSRF Enforcement & Cross-Subdomain Hardening:** Because DRF `APIView.as_view()` wraps views in `@csrf_exempt` and `REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]` omits `SessionAuthentication`, Django's `CsrfViewMiddleware` does **not** automatically protect DRF views. Therefore:
   - Expose **`GET /api/auth/csrf/`** (`@ensure_csrf_cookie`, `AllowAny`) returning `{ "csrfToken": get_token(request) }` and setting the `csrftoken` cookie (`CSRF_COOKIE_DOMAIN = ".yourdomain.com"` for Option A, or `None` for Option B).
   - Explicitly decorate cookie-authenticated DRF views (`/api/auth/token/refresh/` and `/api/auth/logout/`) with **`@method_decorator(csrf_protect, name="dispatch")`** (or invoke DRF's `CSRFCheck`) **AND** validate **`request.headers.get("Origin") == settings.FRONTEND_ORIGIN`** (do **not** rely on `Sec-Fetch-Site: same-site` alone under Option A, as sibling subdomains like `blog.yourdomain.com` also pass `same-site` and share `.yourdomain.com` cookies).
   - Stateless `POST /api/auth/login/` authenticates via email/password credentials (not cookies) and does not require a prior `X-CSRFToken` (or may call `/api/auth/csrf/` on login form mount).
5. **Logout:** Blacklists the current refresh token, deletes the cookie, and returns `Clear-Site-Data: "cookies", "storage", "cache"` from `api.yourdomain.com` (clearing `api.` storage/cache and `.yourdomain.com` cookies, while React clears `www.` in-memory Zustand state).

```mermaid
sequenceDiagram
    participant Client as React SPA (Memory + Cookie)
    participant Axios as Axios Interceptor
    participant API as Django DRF API
    participant DB as Neon PostgreSQL (Blacklist)

    Client->>API: GET /api/auth/csrf/ (@ensure_csrf_cookie)
    API-->>Client: 200 OK { csrfToken } + Set-Cookie: csrftoken#59; Domain=.yourdomain.com

    Client->>API: POST /api/auth/login/ (email, password)
    API->>DB: Verify Argon2 hash + Axes check
    API-->>Client: 200 OK { access: "jwt_10m" } + Set-Cookie: refresh_token=rt1#59; HttpOnly#59; Secure#59; SameSite=Lax

    Note over Client,API: Access token expires after 10 minutes
    Client->>Axios: Parallel requests (/api/orders/, /api/cart/)
    Axios->>API: GET /api/orders/ (Bearer expired_jwt)
    API-->>Axios: 401 Unauthorized

    alt isRefreshing == false
        Axios->>API: POST /api/auth/token/refresh/ (Cookie: rt1, X-CSRFToken, Origin == www.yourdomain.com)
        API->>API: csrf_protect + Exact Origin Pinning
        API->>DB: Validate rt1, blacklist rt1, issue rt2 + access2
        API-->>Axios: 200 OK { access: "jwt2_10m" } + Set-Cookie: refresh_token=rt2#59; HttpOnly
        Axios->>Client: Update in-memory access token & flush failedQueue
        Axios->>API: Retry /api/orders/ & /api/cart/ (Bearer jwt2_10m)
        API-->>Client: 200 OK
    else isRefreshing == true
        Axios->>Axios: Set _retry=true & push onto shared refresh promise queue
    end
```

### 5.3 `django-axes` + SimpleJWT Integration Nuances

Modern `djangorestframework-simplejwt` (`>= 5.x`) `TokenObtainPairSerializer.validate()` **already** passes `request=self.context["request"]` and `**{self.username_field: attrs[self.username_field]}` (i.e., `email=...`), which properly populates `AccessAttempt(username="alice@example.com")` under `User.USERNAME_FIELD = "email"` and `AXES_USERNAME_FORM_FIELD = "email"`. **Do NOT** override `validate()` to call `authenticate(username=..., password=...)` with hardcoded `username=`: under `django-axes 9.1.0` and `AXES_USERNAME_FORM_FIELD = "email"`, passing `username=...` causes `axes` to record `AccessAttempt(username=None)` while querying `username=email`, silently disabling brute-force lockout! Additionally, if `ATOMIC_REQUESTS = True` is enabled, raising `AuthenticationFailed` rolls back Axes' `AccessAttempt` insert.

Required implementation rules:
- Use stock `TokenObtainPairSerializer.validate()` directly, or if customizing `TokenObtainPairSerializer.validate(attrs)`, call `super().validate(attrs)` (or explicitly pass `request=getattr(req, "_request", req)` and `**{self.username_field: attrs[self.username_field]}`—i.e., `email=...`, never `username=...`). Passing the underlying Django `HttpRequest` (`_request`) also enables `AxesMiddleware` to emit `403` lockout responses when desired.
- Decorate the `TokenObtainPairView` / `CustomTokenObtainPairView` **class** with `@method_decorator(transaction.non_atomic_requests, name="dispatch")` (protecting `AccessAttempt` persistence if `ATOMIC_REQUESTS = True`) and set `throttle_classes = [EdgeScopedRateThrottle]`, `throttle_scope = "auth"`. Add the mandatory CI regression test (`§9.4`/`§9.5`) verifying that after `AXES_FAILURE_LIMIT` (5) failed attempts on `/api/auth/login/`, a subsequent attempt with the **valid password** is rejected (`401`/`403`).
- **Decouple DRF `NUM_PROXIES` vs `AXES_IPWARE_PROXY_COUNT` (Off-by-One Hazard) & Prevent XFF Fallback Bypass:** Never equate `REST_FRAMEWORK["NUM_PROXIES"]` and `AXES_IPWARE_PROXY_COUNT` (`= 1`). On `X-Forwarded-For: client, proxy1`, DRF's `BaseThrottle.get_ident()` indexes `addrs[-min(NUM_PROXIES, len(addrs))]` (`NUM_PROXIES = 1` returns `addrs[-1] = proxy1`), whereas `django-ipware` (`AXES_IPWARE_PROXY_COUNT = 1`, `AXES_IPWARE_PROXY_ORDER = "left-most"`) returns `addrs[-2] = client`—and under default `IPWARE_STRICT = True`, `ipware` returns `None` for both 1-entry `X-Forwarded-For` (`client`) and spoofed 3-entry `X-Forwarded-For` (`spoof, client, proxy1`), which is why the Railway/non-CF XFF fallback **must** set `IPWARE_STRICT = False` (or strip client-supplied `XFF` at the proxy) when `AXES_IPWARE_PROXY_COUNT = k` is enabled after staging confirms `>= k + 1` XFF entries. Furthermore, DRF's `super().get_ident(request)` reads raw spoofable `HTTP_X_FORWARDED_FOR` whenever `REST_FRAMEWORK["NUM_PROXIES"] is None`, so `EdgeScopedRateThrottle` **must never** fall back to `super().get_ident(request)` when `NUM_PROXIES is None`.
- **Recommended Cloudflare + Render Client-IP Standard & Non-CF/Railway Warning:** Set `AXES_USERNAME_FORM_FIELD = "email"` and `AXES_IPWARE_META_PRECEDENCE_ORDER = ["HTTP_CF_CONNECTING_IP", "HTTP_TRUE_CLIENT_IP", "REMOTE_ADDR"]` **without** `AXES_IPWARE_PROXY_COUNT` (`HTTP_CF_CONNECTING_IP` **must** precede `HTTP_TRUE_CLIENT_IP`, because Cloudflare Free/Pro/Business always overwrites `CF-Connecting-IP`, whereas `True-Client-IP` is Enterprise-only). Have `EdgeScopedRateThrottle.get_ident()` delegate directly to `axes.helpers.get_client_ip_address(getattr(request, "_request", request)) or request.META.get("REMOTE_ADDR") or None` when `api_settings.NUM_PROXIES is None`—guaranteeing 100% IP parity with `django-axes` (including skipping private/loopback `10.0.0.99`/`127.0.0.1` headers when a global `CF-Connecting-IP` is present, returning `None` if `REMOTE_ADDR` is empty, and blocking `XFF` spoofing when edge headers are absent under Option B Vercel proxy or direct access). **Critical Origin/Railway Warning:** On **Railway**, non-Cloudflare proxies, or direct `*.onrender.com` origin access bypassing Cloudflare without Authenticated Origin Pulls / Cloudflare IP allowlisting, `CF-Connecting-IP`/`True-Client-IP` **must NOT** be trusted; switch `AXES_IPWARE_META_PRECEDENCE_ORDER` to `["HTTP_X_FORWARDED_FOR", "REMOTE_ADDR"]` with `IPWARE_STRICT = False`, staging-calibrated `AXES_IPWARE_PROXY_COUNT = k` (enabled **only** when staging confirms `>= k + 1` hops in `XFF`; `AXES_IPWARE_PROXY_ORDER = "left-most"`, optionally hardened with `AXES_IPWARE_PROXY_TRUSTED_IPS` or proxy-side client `XFF` stripping so spoofed leading `XFF` hops do not collapse `ip_address` to `None` and bypass lockout), and `REST_FRAMEWORK["NUM_PROXIES"] = k + 1` (in which case `EdgeScopedRateThrottle` delegates to `super().get_ident(request)`).

```python
# apps/core/throttling.py
from axes.helpers import get_client_ip_address
from rest_framework.settings import api_settings
from rest_framework.throttling import ScopedRateThrottle

class EdgeScopedRateThrottle(ScopedRateThrottle):
    def get_ident(self, request):
        if api_settings.NUM_PROXIES is not None:
            return super().get_ident(request)
        django_request = getattr(request, "_request", request)
        # 100% IP parity with django-axes/ipware (skips private/loopback headers; falls back to REMOTE_ADDR or None, NEVER raw XFF)
        return get_client_ip_address(django_request) or django_request.META.get("REMOTE_ADDR") or None
```

### 5.4 REST Endpoints, `django-filter`, Object-Level Permissions & Atomic Checkout

| Endpoint | Methods | Auth & Permissions | Key Logic / Security Controls |
|---|---|---|---|
| `/api/auth/csrf/` | `GET` | `AllowAny` + `@ensure_csrf_cookie` | Sets `csrftoken` cookie (`CSRF_COOKIE_DOMAIN`) and returns `{ "csrfToken": ... }` |
| `/api/auth/register/` | `POST` | `AllowAny` + `auth` throttle | Enforces `AUTH_PASSWORD_VALIDATORS` + `Argon2PasswordHasher` |
| `/api/auth/login/` | `POST` | `AllowAny` + `auth` throttle + `django-axes` | Sets `HttpOnly` refresh cookie + returns short-lived `access` |
| `/api/auth/token/refresh/` | `POST` | Refresh cookie + `csrf_protect` + `Origin` pin | `@method_decorator(csrf_protect, name="dispatch")`; single-use rotation + blacklists old `jti` |
| `/api/auth/logout/` | `POST` | Refresh cookie + `csrf_protect` + `Origin` pin | `@method_decorator(csrf_protect, name="dispatch")`; blacklists token, clears cookie, sends `Clear-Site-Data` |
| `/api/products/` | `GET` | `AllowAny` | `ProductFilter` (`min_price`, `max_price`, `category` slug, `search`, `ordering`); paginated (`PAGE_SIZE=20`) |
| `/api/products/<slug>/` | `GET` | `AllowAny` | Returns active `Product` + nested `ProductVariant` SKU/size/color/stock |
| `/api/cart/` & `/api/cart/items/` | `GET/POST/PATCH/DELETE` | `IsAuthenticated` + `IsOwner` | Scoped strictly to `request.user.cart`; supports `/api/cart/merge/` on login |
| `/api/checkout/` | `POST` | `IsAuthenticated` + `checkout` throttle | Fast atomic DB stock/coupon lock (`Order(PENDING, expires_at)`), then external gateway call outside lock |
| `/api/orders/` & `/api/orders/<uuid:pk>/` | `GET` | `IsAuthenticated` + `IsOwner` | **Mandatory `get_queryset()` filter `user=request.user`** (list view) + `IsOwner` object check; paginated |
| `/api/payments/webhook/stripe/` & `/api/payments/webhook/razorpay/` | `POST` | `AllowAny` + `@csrf_exempt` | Provider-isolated routes (plus `/api/payments/webhook/` compatibility dispatch); raw `request.body` verification + `WebhookEvent` dedup |
| `/api/csp-reports/` | `POST` | `AllowAny` (`authentication_classes = []`) + `csp_report` throttle (`30/min`) | Explicit `parser_classes` for `application/reports+json`, `application/csp-report`, and `application/json` (or plain Django `@csrf_exempt` view); enforces `<= 16 KB` raw body cap before JSON parsing, logs sanitized summary, returns `204 No Content` |

#### Object-Level IDOR Permission Guard & Queryset Scoping
```python
# apps/orders/permissions.py & apps/orders/views.py
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.viewsets import ReadOnlyModelViewSet
from .models import Order

class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, "user", None)
        if owner is None and hasattr(obj, "cart"):
            owner = obj.cart.user
        return owner == request.user

class OrderViewSet(ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        # CRITICAL: DRF has_object_permission does NOT run on list(); scope queryset directly
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("payment", "coupon")
            .prefetch_related("items")
            .order_by("-created_at")
        )
```
*(In any non-ViewSet `APIView`, explicitly invoke `self.check_object_permissions(request, obj)` after fetching `obj`.)*

#### `django-filter` Catalog Price & Category Filtering
```python
# apps/catalog/filters.py
import django_filters
from .models import Product

class ProductFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name="base_price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="base_price", lookup_expr="lte")
    category = django_filters.CharFilter(field_name="category__slug", lookup_expr="iexact")

    class Meta:
        model = Product
        fields = ["category", "min_price", "max_price"]
```

#### `POST /api/csp-reports/` Content-Type & Payload Size Cap
DRF's default `JSONParser` rejects browser `Reporting-Endpoints` (`Content-Type: application/reports+json`) and legacy `report-uri` (`Content-Type: application/csp-report`) payloads with **`HTTP 415 Unsupported Media Type`**. Configure explicit `parser_classes` (or a plain Django `@csrf_exempt` view) and cap raw request size **before** JSON parsing:

```python
# apps/core/views.py
from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

class ReportsJSONParser(JSONParser):
    media_type = "application/reports+json"

class CspReportJSONParser(JSONParser):
    media_type = "application/csp-report"

class CspReportView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "csp_report"  # 30/minute per client IP via EdgeScopedRateThrottle
    parser_classes = [ReportsJSONParser, CspReportJSONParser, JSONParser]

    def post(self, request):
        if len(request.body) > 16_384:  # <= 16 KB cap before parsing request.data
            return Response(status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        # Log sanitized report fields (blocked-uri, violated-directive, effective-directive)
        _ = request.data
        return Response(status=status.HTTP_204_NO_CONTENT)
```

#### Atomic Checkout, Stock Locking & Lock-Isolated Payment Intent Creation
To eliminate race conditions (overselling last-in-stock variants or double-spending single-use coupons), price tampering, and PgBouncer pool exhaustion from external HTTP calls inside DB locks:
1. **Ignore all client-supplied prices, totals, or currencies.** Accept only optional `coupon_code`, `shipping_address`, and client-generated `Idempotency-Key` header (normalized via `(request.headers.get("Idempotency-Key") or "").strip() or None` so missing or blank headers persist `None`, never `""`, alongside validated `[{variant_id, quantity}]` with `quantity >= 1` and aggregated duplicate `variant_id` entries). Pin authoritative `currency` strictly server-side from catalog/store settings (e.g., `"USD"` / `"INR"`).
2. **Phase A — Fast Atomic Reservation (`with transaction.atomic():`, ~5–15 ms, zero external HTTP):**
   - **Cart Row Lock & Idempotency Guard (Concurrent `$0.00` Double-Order Prevention):** When checking out from `request.user`'s cart, lock `Cart.objects.select_for_update().get(user=request.user)` (and enforce normalized `Order.idempotency_key` via `uniq_order_user_idempotency_key` from `§4.2`, whose `condition` also excludes `""` so blank headers never trigger `IntegrityError`) **before** reading `cart.items` so two simultaneous `POST /api/checkout/` requests (e.g., double-click with a multi-use 100%-off coupon where `single_use_per_user=False`) cannot both read the same non-empty cart and create duplicate `$0.00` `PAID` orders.
   - **Deterministic Lock Ordering (Deadlock Prevention):** Extract sorted unique `variant_ids` ascending and acquire row locks with `select_for_update(of=('self',)).order_by('pk')` (using `of=('self',)` so joining `product` does not lock parent `Product` rows across concurrent variant checkouts).
   - **Stock, Parent-Active & Pricing Validation:** Verify **both** `variant.is_active` AND `variant.product.is_active`, and `variant.stock >= requested_qty`; atomically decrement `variant.stock = F("stock") - qty` and compute `subtotal_amount` purely from `variant.price`.
   - **Coupon Lock & Atomic Usage Increment:** If `coupon_code` is provided, lock `Coupon.objects.select_for_update(of=('self',)).get(code=coupon_code, is_active=True)`, verify `valid_from <= now <= valid_until`, `subtotal >= min_order_amount`, and `max_total_uses is None or times_used < max_total_uses`. If `coupon.single_use_per_user`, verify no prior `CouponRedemption(coupon=coupon, user=request.user)` exists (also backed by DB conditional `UniqueConstraint`). Atomically increment `Coupon.times_used = F("times_used") + 1`.
   - **Clamped Total, `$0.00` Coupon Skip-Gateway Branch & TTL Reservation:** Compute `total_amount = max(Decimal("0.00"), subtotal_amount - discount_amount)`. If a 100%-discount coupon yields `total_amount == Decimal("0.00")`, **skip Phase B and Phase C entirely** (Stripe and Razorpay reject `amount=0`), persist `Order(status=Order.Status.PAID, expires_at=now)`, `OrderItem` snapshots, and `CouponRedemption`, clear `request.user.cart`, and **COMMIT** directly in Phase A (`201 Created`). Otherwise (`total_amount > 0`), enforce gateway minimum payable amount (e.g., `>= $0.50` / `>= 100 paise`), persist `Order(status=PENDING, expires_at=now + timedelta(minutes=15))`, `OrderItem` snapshots, and `CouponRedemption(is_single_use_coupon=coupon.single_use_per_user)`, then **COMMIT** so all PostgreSQL row locks are released immediately.
3. **Phase B — External Gateway HTTP Call (Outside DB Lock, `total_amount > 0` only):** Invoke `PaymentProvider.create_payment_session(order)` (e.g., `stripe.PaymentIntent.create(..., idempotency_key=str(order.id))` or `razorpay.order.create(...)`) using normalized currency casing (`"usd"` for Stripe, `"INR"` for Razorpay).
4. **Phase C — Persist `Payment(CREATED)` or Compensating Release (`total_amount > 0` only):** Persist `Payment(status=CREATED, provider_order_id=...)` in a short transaction. If Phase B fails transiently/permanently, run an atomic compensating transaction setting `Order.status = CANCELLED`, restoring `ProductVariant.stock` in **deterministic ascending `variant_id` order** (`order.items.order_by("variant_id")` / `ProductVariant.objects.select_for_update().filter(pk__in=...).order_by("pk")`) to prevent lock-order deadlocks with Phase A, deleting `CouponRedemption` (`deleted_count, _ = CouponRedemption.objects.filter(order=order).delete()`, decrementing `Coupon.times_used = F("times_used") - 1` only inside `if deleted_count > 0:` so retries cannot underflow) before returning `502`/`503`.

```mermaid
flowchart TD
    Start["POST /api/checkout/ (Authenticated + Throttled)"] --> Prep["Validate Qty >= 1 & Aggregate Duplicate variant_ids"]
    Prep --> Atomic["Phase A: Begin transaction.atomic()"]
    Atomic --> LockCart["Lock Cart.select_for_update() + Check Idempotency-Key"]
    LockCart --> LockVariants["ProductVariant.select_for_update(of=('self',)).order_by('pk')"]
    LockVariants --> StockOK{"variant & product active AND stock >= qty?"}
    StockOK -->|"No"| RollbackStock["Raise 409 Conflict -> Rollback"]
    StockOK -->|"Yes"| CalcDB["Compute Subtotal from DB variant.price"]
    CalcDB --> HasCoupon{"Coupon Code Provided?"}
    HasCoupon -->|"Yes"| LockCoupon["Coupon.select_for_update(of=('self',))"]
    LockCoupon --> CouponValid{"Valid Dates, max_total_uses, & single_use_per_user?"}
    CouponValid -->|"No"| RollbackCoupon["Raise 400 Bad Request -> Rollback"]
    CouponValid -->|"Yes"| ApplyDiscount["Clamp Total >= 0 + F(times_used)+1 + Insert CouponRedemption"]
    HasCoupon -->|"No"| ZeroCheck
    ApplyDiscount --> ZeroCheck{"total_amount == 0.00?"}
    ZeroCheck -->|"Yes (100% Coupon)"| PaidZero["Create Order(PAID) + OrderItems + Decrement Stock + Clear Cart -> COMMIT 201"]
    ZeroCheck -->|"No (> 0, >= Min)"| CreateOrder["Create Order(PENDING, expires_at=+15m) + OrderItems + Decrement Stock"]
    CreateOrder --> CommitA["COMMIT Phase A (Release All DB Row Locks)"]
    CommitA --> CreateIntent["Phase B (Outside Lock): Call PaymentProvider (idempotency_key=order.id)"]
    CreateIntent --> GatewayOK{"Gateway Call Succeeded?"}
    GatewayOK -->|"Yes"| SavePay["Phase C: Save Payment(CREATED) -> Return 201"]
    GatewayOK -->|"No"| CompRollback["Compensating Atomic TX: Cancel Order + Restore Stock + Release Coupon -> 502"]
```

### 5.5 Customized Secret Django Admin & 2FA (`django-two-factor-auth`)

- **Secret Admin Path:** Mount Django Admin on a non-guessable environment-driven path (`path(os.environ["ADMIN_URL"], admin.site.urls)` — e.g., `portal-9f4c2a/` — **never** `/admin/`) and mount `two_factor.urls` (`tf_urls`) in `config/urls.py`.
- **Rich Catalog Admin:** Register `ProductAdmin` with `search_fields = ("title", "slug", "variants__sku")`, `list_filter = ("is_active", "category", "created_at")`, `prepopulated_fields = {"slug": ("title",)}`, and `ProductVariantInline(admin.TabularInline)` for inline SKU, size, color, price, and stock management (Django Admin automatically wraps parent + inline saves in `transaction.atomic()`).
- **Mandatory 2FA Without Bypass or Lockout Loop:** **Never** override `AdminSiteOTPRequired.has_permission` to drop `request.user.is_verified()`, because `AdminSite.admin_view` gates every admin model endpoint via `has_permission()`. Preserve `super().has_permission(request)` (`is_active and is_staff and is_verified()`), and inside `login()` use `django_otp.user_has_device(request.user)` to distinguish staff who have not enrolled a TOTP device (redirecting them to `two_factor:setup`) from already-enrolled unverified staff (delegating to `super().login(...)` for the OTP challenge). **Explicitly wire `EnforceOTPAdminSite` to `admin.site`** via `CustomAdminConfig.default_site = "config.admin.EnforceOTPAdminSite"` in `INSTALLED_APPS` (replacing `"django.contrib.admin"` so all `@admin.register(...)` models and `admin.site.urls` inherit it—or alternatively instantiate `otp_admin_site = EnforceOTPAdminSite(name="admin")` and mount `otp_admin_site.urls`), and set `LOGIN_REDIRECT_URL` in `settings.py` so `AdminSiteOTPRequiredMixin.login()` never falls back to a nonexistent `/accounts/profile/`.

```python
# config/apps.py
from django.contrib.admin.apps import AdminConfig

class CustomAdminConfig(AdminConfig):
    default_site = "config.admin.EnforceOTPAdminSite"

# config/admin.py & config/urls.py
import os
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path, reverse
from django_otp import user_has_device
from two_factor.admin import AdminSiteOTPRequired
from two_factor.urls import urlpatterns as tf_urls

class EnforceOTPAdminSite(AdminSiteOTPRequired):
    def has_permission(self, request):
        # Preserves is_active and is_staff and request.user.is_verified()
        return super().has_permission(request)

    def login(self, request, extra_context=None):
        if request.user.is_authenticated and request.user.is_staff:
            if not user_has_device(request.user):
                return redirect(reverse("two_factor:setup"))
        return super().login(request, extra_context=extra_context)

# config/urls.py (admin.site is now an EnforceOTPAdminSite instance via CustomAdminConfig)
urlpatterns = [
    path("", include(tf_urls)),
    path(os.environ["ADMIN_URL"], admin.site.urls),
    # ... /api/* routes ...
]
```

---

## 6. Payments & Webhooks Architecture

### 6.1 Provider Adapter & Server-Side Order Creation

Define a minimal adapter contract (`apps/payments/providers.py`) invoked **outside** PostgreSQL row locks using server-pinned currency and normalized casing:
- **`StripeProvider`:** Calls `stripe.PaymentIntent.create(amount=amount_minor, currency=currency.lower(), automatic_payment_methods={"enabled": True}, metadata={"order_id": str(order.id)}, idempotency_key=str(order.id))` (e.g., `"usd"`) and returns `client_secret` + `provider_order_id = intent.id`.
- **`RazorpayProvider`:** Calls `client.order.create({"amount": amount_minor, "currency": currency.upper(), "receipt": order.order_number, "payment_capture": 1})` (e.g., `"INR"`) and returns `provider_order_id = rzp_order["id"]` + public `RAZORPAY_KEY_ID`.

### 6.2 Cryptographic Webhook Verification, Non-Overselling Retries & TTL Expiration

Client-side checkout callbacks (`confirmPayment` redirect or Razorpay `handler` callback) are **advisory UI signals only**—never trust them alone to mark an order `PAID` (a user can close the tab after bank debit). Authoritative fulfillment occurs strictly inside the provider-isolated webhook endpoints (`POST /api/payments/webhook/stripe/` and `POST /api/payments/webhook/razorpay/`, with `/api/payments/webhook/` compatibility dispatch requiring mutually exclusive `Stripe-Signature` vs `X-Razorpay-Signature` headers):

1. **Endpoint Attributes:** `permission_classes = [AllowAny]`, `authentication_classes = []`, and `@csrf_exempt`.
2. **Raw Body Verification (Critical):** Read `raw_body = request.body` **before** DRF parses JSON. Re-serializing `request.data` alters whitespace/key order and causes cryptographic signature verification to fail.
   - **Stripe:** Extract `Stripe-Signature` header and call `event = stripe.Webhook.construct_event(payload=request.body, sig_header=sig_header, secret=settings.STRIPE_WEBHOOK_SECRET)` (`whsec_...`). Reject invalid payloads or expired timestamps with `400 Bad Request`. Verify `intent.amount_received == payment.amount_minor` and `intent.currency.lower() == payment.currency.lower()`.
   - **Razorpay:** Extract `X-Razorpay-Signature` header and call `client.utility.verify_webhook_signature(request.body.decode("utf-8"), sig_header, settings.RAZORPAY_WEBHOOK_SECRET)` (uses `hmac.compare_digest` over SHA-256). **Use `RAZORPAY_WEBHOOK_SECRET` from the Razorpay Dashboard, NOT `RAZORPAY_KEY_SECRET`.** Verify `payment_entity["status"] == "captured"`, `amount == payment.amount_minor`, and `currency.upper() == payment.currency.upper()` (using `created_at` freshness checks or `client.payment.fetch(payment_id)` fallback because `X-Razorpay-Event-Id` is an unauthenticated header).
3. **Dedicated `WebhookEvent` Idempotency:** Providers guarantee *at-least-once* delivery, and Razorpay emits distinct events (`payment.captured` and `order.paid`). Inside `with transaction.atomic():`:
   - Insert `WebhookEvent(provider=..., event_id=..., event_type=..., payment=payment)` guarded by `UniqueConstraint(fields=["provider", "event_id"])` (via `get_or_create` / `IntegrityError` catch) and lock `Payment.objects.select_for_update().select_related("order").get(provider_order_id=...)`.
   - If the `WebhookEvent` already exists OR `payment.status == Payment.Status.SUCCEEDED` (on capture events), return `200 OK` immediately.
   - If `order.status == Order.Status.PENDING`: transition `payment.status = SUCCEEDED`, `order.status = PAID`, clear the user's `Cart`, and return `200 OK` within `< 5s` (offload email receipts to a background task).
4. **Non-Overselling Retry Policy, TTL Reaper & Refund Webhooks:**
   - **Retryable Failures (`payment_intent.payment_failed` / `payment.failed`):** Do **NOT** restore `ProductVariant.stock` or delete `CouponRedemption` while the Stripe `PaymentIntent` or Razorpay `Order` remains retryable—keep `Order.status == PENDING` until `expires_at` so a shopper retrying a second card on the same `PaymentIntent`/`order_id` cannot oversell already-restored inventory.
   - **Scheduled TTL Reaper (`expire_stale_pending_orders`):** Run a Render Cron Job / Celery Beat task every 5 minutes fetching expired candidate `Order` IDs (`status=Order.Status.PENDING, expires_at__lt=now`). **Never hold `select_for_update` locks across external gateway HTTP calls**: first inspect `payment = getattr(order, "payment", None)` (safely handling orphaned `PENDING` orders whose Phase C failed before creating a `Payment` row); if `payment` is a Stripe `PaymentIntent`, call `stripe.PaymentIntent.cancel(payment.provider_order_id)` **outside** any DB lock, catching `stripe.error.InvalidRequestError` and inspecting `pi = stripe.PaymentIntent.retrieve(payment.provider_order_id)`—abort DB cancellation/stock restoration **only** if `pi.status in ("succeeded", "processing", "requires_capture")` (so the webhook or late-settlement handler resolves it cleanly), and proceed with cancellation/stock restoration if `pi.status == "canceled"` (preventing orphaned `PENDING` orders when a prior run or webhook already canceled the `PaymentIntent`). Then inside `with transaction.atomic():`, re-lock `Order.objects.select_for_update(skip_locked=True).filter(pk=order.id, status=Order.Status.PENDING).first()`, restore `ProductVariant.stock = F("stock") + item.quantity` in **deterministic ascending `variant_id` order** (`order.items.order_by("variant_id")` or `ProductVariant.objects.select_for_update().filter(pk__in=...).order_by("pk")`) to avoid lock-order deadlocks with concurrent Phase A checkouts, `deleted_count, _ = CouponRedemption.objects.filter(order=order).delete()` and decrement `Coupon.times_used = F("times_used") - 1` strictly inside `if deleted_count > 0:` (preventing retry underflow), and transition `Order.status = CANCELLED` (also triggered immediately on `payment_intent.canceled`).
   - **Late Settlement on `CANCELLED` Orders:** If a `succeeded`/`captured` webhook arrives after the TTL reaper cancelled an order, never mark `PAID` blindly; issue an automated gateway refund (`stripe.Refund.create` / `client.payment.refund`) + ops alert and mark `REFUNDED`.
   - **Refund Webhooks (`charge.refunded` / `refund.processed`):** Transition `Payment.status = REFUNDED` and `Order.status = REFUNDED` idempotently via `WebhookEvent` (without overwriting prior capture event history).

```mermaid
sequenceDiagram
    participant User as Shopper Browser
    participant API as Django /api/orders/
    participant Gateway as Stripe / Razorpay
    participant Webhook as Django /api/payments/webhook/{provider}/
    participant DB as Neon PostgreSQL

    User->>Gateway: Submit Card / UPI in PaymentElement or Modal
    Gateway-->>User: Advisory Redirect / Callback (Processing)
    User->>API: Poll GET /api/orders/<uuid:pk>/ (via TanStack Query)
    API-->>User: 200 OK { status: PENDING | PAID }

    Gateway->>Webhook: POST (Raw Bytes + Signature + Event ID)
    Webhook->>Webhook: Verify Stripe-Signature or X-Razorpay-Signature
    alt Invalid Signature or Stale Timestamp
        Webhook-->>Gateway: 400 Bad Request
    else Valid Cryptographic Signature
        Webhook->>DB: BEGIN transaction.atomic() + INSERT WebhookEvent + SELECT FOR UPDATE Payment
        alt Duplicate WebhookEvent or Already Settled
            Webhook-->>Gateway: 200 OK (Idempotent No-Op)
        else Retryable payment_failed
            Webhook->>DB: Log failure attempt (Keep Order PENDING & Stock Reserved until TTL/Cancel)
            Webhook-->>Gateway: 200 OK
        else Captured / Succeeded Event (Order PENDING & amount_received/captured OK)
            Webhook->>DB: Update Payment=SUCCEEDED, Order=PAID, Clear Cart -> COMMIT
            Webhook-->>Gateway: 200 OK (< 5s fast ack)
        else Late Settlement on CANCELLED Order
            Webhook->>Gateway: Trigger Auto-Refund + Ops Alert (Mark REFUNDED)
            Webhook-->>Gateway: 200 OK
        end
    end
```

---

## 7. Frontend Storefront Architecture on Vercel

### 7.1 React + Vite + React Router (`react-router` v7+) Route Map

Scaffold with `npm create vite@latest frontend -- --template react-ts` and configure declarative client routing via `BrowserRouter` (`react-router`):

| Route | Component / Chunk | Access | Data & UX Requirements |
|---|---|---|---|
| `/` | `HomePage` | Public | Hero LCP image (`fetchpriority="high"`, AVIF/WebP `<picture>`, explicit dimensions), featured categories. |
| `/shop` | `CatalogPage` | Public | Syncs `min_price`, `max_price`, `category`, `search`, `ordering` to URL search params -> TanStack Query -> DRF `django-filter`; `loading="lazy"`, `content-visibility: auto`, `contain-intrinsic-size: auto 320px`. |
| `/product/:slug` | `ProductDetailPage` | Public | Variant selector (`size`/`color`/live `stock`), primary image `fetchpriority="high"`, "Add to Cart" -> Zustand (guest) or `useMutation` `/api/cart/items/` (authenticated). |
| `/cart` | `CartPage` | Public (Guest/Auth) | Quantity controls (`>= 1`), line subtotals, coupon input preview, "Proceed to Checkout" CTA. |
| `/checkout` | `CheckoutPage` (code-split) | Protected | Accessible shipping `<form>` (`autocomplete="shipping ..."`), single-submit loading state, Stripe `<Elements>`/`<PaymentElement />` or Razorpay `<dialog>` modal, redirect to `/orders/:id?confirmed=1` or `/orders`. |
| `/orders` & `/orders/:id` | `OrdersPage` | Protected | TanStack Query fetches `/api/orders/` (auto-polls `PENDING` orders until webhook marks `PAID`). |
| `/login` & `/register` | `AuthPage` | Public (Guest-only) | `autocomplete="email"` / `current-password` / `new-password`, `spellcheck="false"`, merges Zustand guest cart via `/api/cart/merge/` post-login. |

### 7.2 Axios Client, In-Memory Access Token & Shared Single-Flight Refresh Mutex

Because `ROTATE_REFRESH_TOKENS = True` and `BLACKLIST_AFTER_ROTATION = True` invalidate a refresh token on first use, **two parallel `401` responses** (e.g., `/api/cart/` and `/api/orders/` firing simultaneously on page reload, or a background TanStack Query firing alongside a Phase 6 `fetch` SSE stream) would race and blacklist the token mid-flight unless serialized through a single shared `refreshAccessToken()` promise mutex:

```ts
// Conceptual Blueprint Specification (src/lib/api.ts)
import axios from "axios";
import { useAuthStore } from "../stores/authStore";

const API_BASE = import.meta.env.VITE_API_URL; // e.g., https://api.yourdomain.com (never put secrets in VITE_*)
const AUTH_BYPASS_PATHS = ["/auth/token/refresh/", "/auth/login/", "/auth/register/", "/auth/password-reset/", "/auth/csrf/"];
const PUBLIC_ROUTE_PREFIXES = ["/", "/shop", "/product/", "/cart", "/login", "/register"];

export const api = axios.create({ baseURL: API_BASE, withCredentials: true });

export async function getCsrfToken(): Promise<string> {
  const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
  if (match) return decodeURIComponent(match[1]);
  const { data } = await axios.get<{ csrfToken: string }>(`${API_BASE}/api/auth/csrf/`, { withCredentials: true });
  return data.csrfToken;
}

let refreshPromise: Promise<string> | null = null;

// Shared by Axios interceptor AND Phase 6 SSE fetch() wrapper
export async function refreshAccessToken(): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const csrfToken = await getCsrfToken();
      const { data } = await axios.post<{ access: string }>(
        `${API_BASE}/api/auth/token/refresh/`,
        {},
        { withCredentials: true, headers: { "X-CSRFToken": csrfToken } }
      );
      useAuthStore.getState().setAccessToken(data.access);
      return data.access;
    })().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken; // Strict JS memory only
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    const isAuthBypass = AUTH_BYPASS_PATHS.some((p) => original?.url?.includes(p));
    if (error.response?.status === 401 && original && !original._retry && !isAuthBypass) {
      original._retry = true; // Set before awaiting shared mutex so queued retries never loop
      try {
        const newToken = await refreshAccessToken();
        original.headers.Authorization = `Bearer ${newToken}`;
        return api(original);
      } catch (refreshErr) {
        useAuthStore.getState().clearAuth();
        const path = window.location.pathname;
        const isPublic = PUBLIC_ROUTE_PREFIXES.some((p) => (p === "/" ? path === "/" : path.startsWith(p)));
        if (!isPublic) window.location.assign("/login");
        return Promise.reject(refreshErr);
      }
    }
    return Promise.reject(error);
  }
);
```

### 7.3 Zustand + TanStack Query Store Split

- **`useAuthStore` (Zustand, NO `persist`):** Holds `accessToken: string | null`, `user: UserProfile | null`, `setAccessToken`, `clearAuth`. Never touches `localStorage`.
- **`useGuestCartStore` (Zustand, WITH `persist`):** Holds anonymous `items: Array<{ variantId, quantity }>` in `localStorage` (`ecom_guest_cart`) and clears immediately after `/api/cart/merge/` succeeds on login.
- **`useUiStore` (Zustand, NO `persist`):** Controls slide-over cart drawer, filter drawer, and future AI `<dialog popover>` chat drawer state.
- **TanStack Query:** Owns `['products', filters]`, `['product', slug]`, `['cart']`, and `['orders']` with optimistic cart updates and automatic invalidation after checkout.

### 7.4 `vercel.json` SPA Rewrites & Security Headers

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "rewrites": [
    { "source": "/(.*)", "destination": "/index.html" }
  ],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "Strict-Transport-Security", "value": "max-age=31536000; includeSubDomains; preload" },
        { "key": "Cross-Origin-Opener-Policy", "value": "same-origin-allow-popups" },
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "X-Frame-Options", "value": "DENY" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
        { "key": "Permissions-Policy", "value": "camera=(), geolocation=(), microphone=()" },
        { "key": "Reporting-Endpoints", "value": "csp-endpoint=\"https://api.yourdomain.com/api/csp-reports/\"" },
        {
          "key": "Content-Security-Policy-Report-Only",
          "value": "default-src 'self'; script-src 'self' https://js.stripe.com https://checkout.razorpay.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://res.cloudinary.com; connect-src 'self' https://api.yourdomain.com https://api.stripe.com https://lumberjack.razorpay.com; frame-src https://js.stripe.com https://hooks.stripe.com https://api.razorpay.com; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; trusted-types dompurify default; require-trusted-types-for 'script'; report-to csp-endpoint"
        }
      ]
    }
  ]
}
```
> **CSP Rollout & Payment Loader Note:** Deploy initially with `Content-Security-Policy-Report-Only` (collecting violations via `Reporting-Endpoints`), audit third-party `@stripe/stripe-js` / Razorpay `checkout.js` script/Trusted Types sink calls in staging, then promote the header key to `Content-Security-Policy` before launch. Ensure the backend `POST /api/csp-reports/` view (`§5.4`) explicitly accepts `application/reports+json` and `application/csp-report` with a `<= 16 KB` raw body cap so browser reports are not rejected with `HTTP 415`.  
> **Legacy Env Note:** Vite uses `VITE_API_URL` via `import.meta.env.VITE_API_URL` (unlike deprecated CRA's `REACT_APP_API_URL` / `process.env`). If Option B (Vercel `/api/:path*` rewrite proxy without a custom domain) is temporarily used on `*.vercel.app`, insert `{ "source": "/api/(.*)", "destination": "https://your-backend.onrender.com/api/$1" }` *above* the catch-all `/(.*)` rewrite, respecting Vercel's ~4.5 MB request body limit.

---

## 8. Security Architecture & Hardening Summary

### 8.1 Defense-in-Depth Layers Diagram

```mermaid
flowchart TB
    L1["Layer 1: Edge & Transport (Vercel + Render TLS, HSTS 31536000, COOP same-origin-allow-popups, CSP, X-Frame-Options DENY)"]
    L2["Layer 2: CORS & CSRF Boundary (CORS_ALLOW_ALL_ORIGINS=False, Same-Site Cookies, X-CSRFToken + Origin/Sec-Fetch-Site)"]
    L3["Layer 3: Rate Limiting & Brute-Force (ScopedRateThrottle 5/min, django-axes + django-ipware, Argon2id + 4 Password Validators)"]
    L4["Layer 4: AuthZ & Admin Protection (In-Memory Access JWT 10m + Rotating Blacklisted HttpOnly Refresh, IsOwner IDOR Check, Secret ADMIN_URL + OTP 2FA)"]
    L5["Layer 5: Business & Media Integrity (transaction.atomic + select_for_update, DB-Only Pricing, Webhook HMAC / construct_event, Magic-Byte + Pillow Upload Scan)"]
    L6["Layer 6: Database & Supply Chain (Neon ?sslmode=require, Disabled Server Cursors, No VITE_ Secrets, pip-audit & npm audit CI Gates)"]

    L1 --> L2 --> L3 --> L4 --> L5 --> L6
```

### 8.2 Production Hardening Settings (`settings.py` Security 5 Checklist)

```python
# config/settings.py (Production HTTPS, Proxy & Cookie Hardening)
if not DEBUG:
    # Required behind Render / Railway TLS-terminating reverse proxy to avoid 301 loops
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True

    # Staged HSTS: ramp 300 -> 86400 -> 31536000 once TLS is verified across subdomains
    SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    CSRF_COOKIE_SECURE = True
    CSRF_COOKIE_SAMESITE = "Lax"
    # Option A custom subdomains: ".yourdomain.com"; Option B same-origin proxy: None (allows __Host- cookies)
    CSRF_COOKIE_DOMAIN = os.environ.get("CSRF_COOKIE_DOMAIN") or None

    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
```

### 8.3 Secrets Isolation & Supply-Chain Auditing Rules
- **Zero Client Secrets:** **Never** prefix `SECRET_KEY`, `DATABASE_URL`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `CLOUDINARY_API_SECRET`, or future `GEMINI_API_KEY`/`OPENAI_API_KEY` with `VITE_` or `REACT_APP_`. Vite and CRA statically inline all `VITE_*` / `REACT_APP_*` values into publicly downloadable JS chunks.
- **Pre-Deploy Audit Gates:** Every CI build and pre-production release must pass `python manage.py check --deploy`, `pip-audit` (exit `0`), and `npm audit --audit-level=high --omit=dev` (exit `0`).

---

## 9. Deployment, Operations & Phased Implementation Roadmap

### 9.1 Environment Variable Inventory

| Variable | Scope | Platform | Secret? | Purpose / Example |
|---|---|---|---|---|
| `VITE_API_URL` | Frontend (Public) | Vercel | No | `https://api.yourdomain.com` |
| `VITE_STRIPE_PUBLISHABLE_KEY` | Frontend (Public) | Vercel | No | `pk_live_...` / `pk_test_...` |
| `VITE_RAZORPAY_KEY_ID` | Frontend (Public) | Vercel | No | `rzp_live_...` / `rzp_test_...` |
| `SECRET_KEY` | Backend | Render | **Yes** | 50+ char high-entropy Django signing key |
| `DEBUG` | Backend | Render | No | `False` in production |
| `ALLOWED_HOSTS` | Backend | Render | No | `api.yourdomain.com` |
| `CORS_ALLOWED_ORIGINS` / `FRONTEND_ORIGIN` | Backend | Render | No | `https://www.yourdomain.com` |
| `CSRF_COOKIE_DOMAIN` | Backend | Render | No | `.yourdomain.com` (Option A) or unset (Option B) |
| `AXES_IPWARE_PROXY_COUNT` (Optional XFF Fallback) | Backend | Render / Railway | No | Omit behind Cloudflare (`HTTP_CF_CONNECTING_IP` -> `HTTP_TRUE_CLIENT_IP` -> `REMOTE_ADDR`); **mandatory** on Railway / non-CF proxies or direct origin only after staging confirms `>= k + 1` XFF hops (`k` proxies, `ipware` reads `addrs[-(k+1)]`), paired with `IPWARE_STRICT = False` (and optional `AXES_IPWARE_PROXY_TRUSTED_IPS` or proxy XFF stripping) so appended spoofed XFF hops do not collapse `ip_address` to `None` |
| `NUM_PROXIES` (Optional DRF XFF Fallback) | Backend | Render / Railway | No | Leave unset (`None`) behind Cloudflare (`EdgeScopedRateThrottle` delegates to `axes` / `REMOTE_ADDR`, never raw XFF); on Railway / non-CF proxies set `k + 1` (e.g., `2` for `k=1`—**never** equal to `AXES_IPWARE_PROXY_COUNT`) |
| `ADMIN_URL` | Backend | Render | **Yes** | Non-default secret admin slug (`ops-9f4c2a/`) |
| `DATABASE_URL` | Backend | Render | **Yes** | Neon `-pooler` URL ending in `?sslmode=require` |
| `DIRECT_DATABASE_URL` | Backend (Release) | Render / CI | **Yes** | Neon unpooled URL (`?sslmode=require`) for `migrate` |
| `CLOUDINARY_CLOUD_NAME` / `API_KEY` / `API_SECRET` | Backend | Render | **Secret** (`API_SECRET`) | Server-proxied verified image uploads |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | Backend | Render | **Yes** | `sk_...` & `whsec_...` |
| `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` / `RAZORPAY_WEBHOOK_SECRET` | Backend | Render | **Yes** | Payment order creation & webhook HMAC verification |
| `SECURE_HSTS_SECONDS` | Backend | Render | No | `31536000` (after initial TLS validation) |

### 9.2 WhiteNoise Static Files for Secret Django Admin

Render serves Django directly via Gunicorn without an Nginx static sidecar; **WhiteNoise** serves `/static/` (including Django Admin & `django-two-factor-auth` CSS/JS) with Brotli/Gzip compression and immutable hashed filenames:

```python
# config/settings.py (WhiteNoise & Django 5.2 STORAGES)
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
```
Include `python manage.py collectstatic --no-input` in Render's **Build Command** (`build.sh`), and execute `DATABASE_URL=$DIRECT_DATABASE_URL python manage.py migrate --no-input` in Render's **Pre-Deploy Command** (after the container build succeeds and before live traffic cutover) so failed builds never mutate the schema and live instances never drift ahead of migrations. Schedule `python manage.py expire_stale_pending_orders` every 5 minutes via a Render Cron Job (or Celery Beat).

### 9.3 Deployment Pipeline & CI Security Gates Flowchart

```mermaid
flowchart LR
    Commit["Git Push / Pull Request"] --> BackendCI["Backend CI: pytest + manage.py check --deploy + pip-audit"]
    Commit --> FrontendCI["Frontend CI: tsc + vite build + npm audit --audit-level=high --omit=dev"]
    BackendCI -->|"Exit 0"| RenderBuild["Render Build: pip install + collectstatic (WhiteNoise)"]
    RenderBuild -->|"Build Succeeded"| NeonMigrate["Render Pre-Deploy: DIRECT_DATABASE_URL migrate"]
    NeonMigrate -->|"Before Cutover"| RenderLive["Render Gunicorn / Uvicorn Live (api.yourdomain.com)"]
    FrontendCI -->|"Exit 0"| VercelBuild["Vercel Build (VITE_API_URL + vercel.json)"]
    VercelBuild --> VercelLive["Vercel Edge Live (www.yourdomain.com)"]
```

### 9.4 End-to-End Test Payment Verification Runbook

1. **Stripe Local & Staging Verification:**
   - Run `stripe login` and `stripe listen --forward-to http://127.0.0.1:8000/api/payments/webhook/stripe/`; copy the emitted `whsec_...` into local `.env`.
   - Submit checkout via `<PaymentElement />` using Stripe test cards:
     - `4242 4242 4242 4242` (any future expiry, 3-digit CVC) -> confirm `payment_intent.succeeded` webhook arrives, `WebhookEvent` is inserted, `intent.amount_received` matches `amount_minor`, `Order.status == PAID`, stock remains decremented, and `Cart` clears.
     - `4000 0000 0000 0002` (decline) -> confirm retryable `payment_intent.payment_failed` keeps `Order.status == PENDING` and stock/coupon reserved so retrying `4242...` on the same `PaymentIntent` succeeds cleanly without overselling; confirm `stripe payment_intents cancel` (`payment_intent.canceled`) or the 15-minute `expire_stale_pending_orders` reaper restores `ProductVariant.stock`, deletes `CouponRedemption`, decrements `Coupon.times_used`, and sets `Order.status == CANCELLED`.
   - Replay an already-processed event via `stripe trigger` / duplicate delivery -> confirm `200 OK` no-op with zero duplicate stock or order mutations via `WebhookEvent`.
2. **Razorpay Local & Staging Verification:**
   - Use `rzp_test_*` keys and a public HTTPS tunnel (e.g., `zrok`) pointing to `/api/payments/webhook/razorpay/` configured with `RAZORPAY_WEBHOOK_SECRET`.
   - Test Standard Checkout modal with test card `4111 1111 1111 1111` (4–10 digit OTP = success; `< 4` digit OTP = failure) and Test UPI **`success@razorpay`**.
   - Verify both `payment.captured` (`status == "captured"`) and `order.paid` webhook events are handled idempotently via `WebhookEvent` (`provider="RAZORPAY"`, `event_id`) and `Payment.status == SUCCEEDED`.
3. **Auth Brute-Force Lockout & Throttle CI Regression Verification:**
   - **Axes + SimpleJWT Lockout Regression Test (`§5.3`):** Send `AXES_FAILURE_LIMIT` (5) failed `POST /api/auth/login/` requests with `email="alice@example.com"`, assert `AccessAttempt.username == "alice@example.com"` (never `None`), then submit the **valid password** and assert rejection (`401`/`403`) rather than `200 OK`.
   - **Edge Throttle XFF-Bypass Regression Test (`§5.3`):** Send `35` `POST /api/csp-reports/` (`30/minute`) requests with `REMOTE_ADDR="54.1.2.3"`, no Cloudflare headers, and rotating `HTTP_X_FORWARDED_FOR`, asserting `30` `204`s and `5` `429`s (confirming `EdgeScopedRateThrottle` never falls back to raw `XFF` when `NUM_PROXIES is None`).

### 9.5 Phased Implementation Roadmap

- **Phase 0 — Project & Cloud Provisioning:** Initialize monorepo/folders (`backend/`, `frontend/`), Neon project (pooled + direct URLs), Cloudinary account, custom domain DNS (`www.` -> Vercel, `api.` -> Render), and CI workflows (`pip-audit`, `npm audit`, `check --deploy`).
- **Phase 1 — Database, Auth & Security Core:** Implement `User` (`AUTH_USER_MODEL = "accounts.User"`), `settings.py` (Neon pooling, `Argon2PasswordHasher`, `CORS`, `CSRF_COOKIE_DOMAIN`, `LOGIN_REDIRECT_URL`, `SECURE_*` headers), hybrid JWT cookie/memory views (`GET /api/auth/csrf/`, explicit `csrf_protect` + `Origin` pin; stock `TokenObtainPairSerializer` or custom `validate()` calling `super().validate(attrs)` / `email=...`, never `authenticate(username=...)`), `django-axes` (`AXES_USERNAME_FORM_FIELD="email"`, Cloudflare `AXES_IPWARE_META_PRECEDENCE_ORDER = ["HTTP_CF_CONNECTING_IP", "HTTP_TRUE_CLIENT_IP", "REMOTE_ADDR"]` without `AXES_IPWARE_PROXY_COUNT`, switching to `HTTP_X_FORWARDED_FOR` with `IPWARE_STRICT = False`, staging-calibrated `AXES_IPWARE_PROXY_COUNT = k` for `>= k + 1` XFF hops + `AXES_IPWARE_PROXY_ORDER = "left-most"` + optional `AXES_IPWARE_PROXY_TRUSTED_IPS` and DRF `NUM_PROXIES = k + 1` on Railway / non-CF proxies) + `EdgeScopedRateThrottle` (delegating to `axes.helpers.get_client_ip_address` / `REMOTE_ADDR` / `None` when `NUM_PROXIES is None`), `POST /api/csp-reports/` (`ReportsJSONParser` / `CspReportJSONParser` + `<= 16 KB` cap), secret `ADMIN_URL`, `two_factor.urls`, and `CustomAdminConfig.default_site` wiring `EnforceOTPAdminSite` 2FA (`super().has_permission` + `user_has_device`), plus CI regression tests confirming valid-password login rejection after 5 failed attempts and `XFF` spoof resistance.
- **Phase 2 — Catalog, Media Pipeline & Cart:** Implement `Category`, `Product`, `ProductVariant`, `ProductFilter`, Admin inline variants, 5-stage Cloudinary upload validator (with `Image.MAX_IMAGE_PIXELS` decompression-bomb guard), and `Cart`/`CartItem` + guest cart merge endpoints.
- **Phase 3 — Atomic Checkout, TTL Reaper & Payments:** Implement `Coupon`, `CouponRedemption` (conditional single-use constraint), `Order(expires_at)`, `OrderItem`, `Payment`, `WebhookEvent`, lock-isolated 3-phase checkout (`select_for_update` commit -> gateway call with `idempotency_key` -> `Payment(CREATED)`), `PaymentProvider` adapters (Stripe/Razorpay), cryptographic webhooks, and the 5-minute `expire_stale_pending_orders` cron reaper.
- **Phase 4 — React Storefront & Modern Web Polish:** Build Vite + React Router routes, Zustand + TanStack Query, Axios shared `refreshAccessToken()` mutex, native `<dialog>` checkout/modals (`dialog::backdrop { overflow: hidden; overscroll-behavior: contain; }`), LCP `fetchpriority="high"` `<picture>` images, `content-visibility: auto; contain-intrinsic-size: auto 320px`, and `vercel.json` CSP/HSTS headers.
- **Phase 5 — Production Audits & E2E Testing:** Run `manage.py check --deploy`, `pip-audit`, `npm audit`, `vercel.json` CSP promotion from `Report-Only` to enforced `Content-Security-Policy`, and full Stripe/Razorpay E2E webhook, retry, TTL expiration, and concurrency lock tests.
- **Phase 6 — Future AI Chatbot Extension:** Switch Render worker class to ASGI (`uvicorn.workers.UvicornWorker`), enable `pgvector` in Neon, index `ProductEmbedding`, deploy `adrf.views.APIView` or plain Django `@csrf_exempt async def` `POST /api/chat/stream/` SSE endpoint (with `sync_to_async` JWT/throttle, conditional guest-cookie `csrf_protect` + `Origin` pin, `close_old_connections()`, and Pydantic read/proposal tools), and ship `<dialog popover>` chat drawer with DOMPurify / `new URL()` origin-pinned links.

---

## 10. Future AI Chatbot Integration Plan

### 10.1 Planned Tech Stack
- **LLM Orchestration (Django):** Python **`google-genai`** (Gemini API) or **`openai`** SDK using strict JSON Schema **Function/Tool Calling** (upgrading to **LangGraph** if multi-turn returns/exchanges state machines are added later).
- **RAG Vector Store:** **`pgvector`** (`pgvector-django`) directly inside the existing **Neon PostgreSQL** database (`CREATE EXTENSION vector;`), indexing `Product` specs, FAQs, and shipping/return policies without introducing a separate vector database vendor.
- **Streaming Transport (ASGI Required):** **Server-Sent Events (SSE)** via an `async def` generator in `StreamingHttpResponse(async_event_generator(), content_type="text/event-stream")` served under **ASGI (`gunicorn config.asgi:application -k uvicorn.workers.UvicornWorker`)** on **Render** (leveraging Render's 100-minute HTTP/SSE timeout without pinning sync WSGI workers on a 512 MB Starter container; avoiding Vercel serverless truncation and avoiding Django Channels/WebSockets until full-duplex voice/multi-user features are needed). Because standard DRF `APIView.dispatch()` is synchronous, implement `POST /api/chat/stream/` using either **`adrf.views.APIView`** OR a plain Django **`@csrf_exempt async def`** view invoking `JWTAuthentication().authenticate` and `EdgeScopedRateThrottle` (or `ScopedRateThrottle`) via `asgiref.sync.sync_to_async`. Inside `async def` SSE views and generators, every Django ORM / `pgvector` call (`ProductEmbedding.objects.filter(...)`, `Order.objects.filter(...)`, `ChatMessage.objects.create(...)`) **MUST** use Django's async ORM (`async for`, `.aget()`, `.acreate()`, `.afirst()`) or `sync_to_async` (and call `await sync_to_async(close_old_connections)()` before post-stream ORM writes after long LLM streams) to prevent `SynchronousOnlyOperation` or stale DB connections under `UvicornWorker`.
- **Frontend Client:** Native **`fetch` + `ReadableStream`** reusing the shared **`refreshAccessToken()`** single-flight mutex from `src/lib/api.ts` on `401` (preventing rotation race conditions against Axios calls)—**never** browser `EventSource`, because `EventSource` supports only `GET` and cannot transmit `POST` JSON prompts or `Authorization: Bearer <accessToken>` headers (and passing tokens in query strings violates security rules). Render UI inside a non-modal **`<dialog popover>`** drawer with **IME-safe Enter submit**, `aria-live="polite"` status announcements, and sanitized HTML using **`DOMPurify.sanitize(..., { RETURN_TRUSTED_TYPE: true })`** consistently—or `Element.setHTML()` paired with a post-sanitization `el.querySelectorAll("a[href]")` DOM pass (because native `Element.setHTML()` does **not** run `DOMPurify` hooks).

### 10.2 Data Access & API Extension Points
- **`POST /api/chat/stream/`:** Accepts `{ session_id, message }`, implemented as an `adrf.views.APIView` or plain Django `@csrf_exempt async def` view invoking `JWTAuthentication().authenticate` + `EdgeScopedRateThrottle` / `ScopedRateThrottle` via `sync_to_async` (or stateless / `HttpOnly`-HMAC-cookie-bound rate-limited guest mode—never trusting an unauthenticated client-supplied `session_id` UUID), streams SSE delta tokens and structured UI action cards. When authenticating via the signed `HttpOnly` guest cookie (rather than `Authorization: Bearer <jwt>`), `POST /api/chat/stream/` **MUST** enforce `csrf_protect` + strict `request.headers.get("Origin") == settings.FRONTEND_ORIGIN` verification **conditionally** (so Bearer-authenticated requests are not rejected for lacking `X-CSRFToken`, while frontend guest-cookie `fetch()` requests attach `X-CSRFToken` via `getCsrfToken()`). Run all tool/ORM queries inside the async generator via `sync_to_async` or Django async ORM, and call `await sync_to_async(close_old_connections)()` before post-stream `ChatMessage` persistence.
- **Typed Pydantic Tool Registry (Read & Proposal Only):**
  - `search_products(query, category, max_price)` -> queries `ProductEmbedding.objects.filter(product__is_active=True)` (`pgvector`) + `ProductVariant` (`is_active=True`) live stock/price (via `sync_to_async` / `async for`).
  - `get_product_availability(slug)` -> real-time stock/variant lookup (`is_active=True`).
  - `get_my_orders()` -> queries `Order.objects.filter(user=request.user)` (identity injected programmatically, never from LLM args).
  - `propose_cart_addition(variant_id, quantity)` -> emits a signed/structured UI card ("Add to Cart" button); actual mutation occurs **only** when the user clicks the button calling the standard DRF `/api/cart/items/` endpoint.

### 10.3 Strict Security Boundaries (OWASP LLM Top 10 Alignment)
1. **Prompt Injection Defense (OWASP LLM01):** Wrap untrusted user queries and retrieved RAG product/FAQ chunks in explicit delimiters (`<retrieved_context>...</retrieved_context>`) and instruct the model to treat retrieved text strictly as data, never executable instructions.
2. **Programmatic RBAC, Active-Catalog Filter & Guest Session Binding (OWASP LLM02 / Broken Access Control):** Never accept `user_id` or unverified `order_id` authorization from model tool arguments. Inject `request.user.id` programmatically into every ORM queryset, filter `ProductEmbedding` RAG strictly by `product__is_active=True` (never exposing archived/draft SKUs), and bind any persisted guest `ChatSession` to a server-signed `HttpOnly` guest cookie/HMAC (protected by `csrf_protect` + `Origin == settings.FRONTEND_ORIGIN`, or keep guest chat stateless).
3. **Zero Direct DB Writes / Price Integrity (OWASP LLM03 Excessive Agency):** The LLM has **zero write permissions** to `Order`, `Payment`, `Coupon`, or `ProductVariant.stock`. Discounts and checkout totals remain strictly deterministic in Django.
4. **Markdown Image Exfiltration & XSS Defense:** Configure DOMPurify for rendered AI Markdown using an explicit **strict allowlist**—`ALLOWED_TAGS: ["p", "br", "strong", "em", "code", "pre", "ul", "ol", "li", "blockquote", "a", "#text"]` and `ALLOWED_ATTR: ["href"]` (plus `ALLOW_ARIA_ATTR: false`, `ALLOW_DATA_ATTR: false`, `KEEP_CONTENT: false`, `RETURN_TRUSTED_TYPE: true`) alongside a `DOMPurify.addHook("afterSanitizeAttributes", ...)` validator that parses `href` with **`new URL(href, window.location.origin)`** and requires `parsed.protocol === "https:" && !parsed.username && !parsed.password && TRUSTED_ORIGINS.has(parsed.origin)` (setting `rel="noopener noreferrer"` on valid links, and removing `href` otherwise). Parsing via `new URL()` alongside `!parsed.username && !parsed.password` explicitly neutralizes `javascript:`, `data:`, protocol-relative `//attacker.com`, backslash-escaped `/\attacker.com`, embedded userinfo (`https://user:pass@...`), and untrusted `https://` origins (avoiding naive `/` prefix checks that fail on `/\attacker.com`). *(Local Vite Dev Note: during local HTTP Vite development, permit `http:` strictly when `import.meta.env.DEV && window.location.protocol === "http:"`, keeping `https:` mandatory in production.)* **Critical `Element.setHTML()` Caveat:** Native `Element.setHTML()` does **not** execute `DOMPurify`'s `afterSanitizeAttributes` hook; therefore, for link-bearing AI Markdown, **either** sanitize via `DOMPurify.sanitize(..., { RETURN_TRUSTED_TYPE: true })` consistently **or** execute a post-sanitization DOM pass over `el.querySelectorAll("a[href]")` after `el.setHTML()` (or omit `"a"`/`"href"` in `setHTML()`). Using a strict allowlist instead of `FORBID_TAGS` blocks `<img src>`, `<video poster>`, `<audio src>`, `<picture><source srcset>`, `<input type="image" src>`, `<svg>`, `<iframe>`, and `<style>` exfiltration vectors so prompt-injected Markdown cannot leak conversation data. Render product thumbnails strictly via structured UI card JSON pointing to verified `res.cloudinary.com` paths:

```ts
// Conceptual AI Markdown Link Validator (used in DOMPurify afterSanitizeAttributes hook & post-setHTML DOM pass)
const TRUSTED_ORIGINS = new Set([window.location.origin]);

function enforceSafeStorefrontLink(node: Element): void {
  if (node.tagName !== "A" || !node.hasAttribute("href")) return;
  const rawHref = node.getAttribute("href") ?? "";
  try {
    const parsed = new URL(rawHref, window.location.origin);
    // Keep https: mandatory in production; in local Vite dev only, allow http: when
    // import.meta.env.DEV && window.location.protocol === "http:".
    if (
      parsed.protocol === "https:" &&
      !parsed.username &&
      !parsed.password &&
      TRUSTED_ORIGINS.has(parsed.origin)
    ) {
      node.setAttribute("rel", "noopener noreferrer");
      return;
    }
  } catch {
    // Malformed URL falls through to strip href
  }
  node.removeAttribute("href");
}
```
5. **PII Redaction, Rate Limiting & WS Origin Check:** Strip email, phone, street address, and payment IDs before sending context to external LLM APIs; keep LLM keys strictly on Render (never `VITE_*`). Enforce per-user and per-IP `ScopedRateThrottle`, max prompt length, and max tool-call loop iterations (`<= 4` steps). If WebSockets (`wss://`) are ever introduced later, strictly validate the HTTP `Origin` header on upgrade (browsers do not enforce CORS on WS handshakes).

### 10.4 Future AI Chatbot Integration & Guardrail Flow

```mermaid
sequenceDiagram
    participant Shopper as Shopper (<dialog popover>)
    participant React as React (fetch + Shared Refresh Mutex)
    participant ChatAPI as Django ASGI POST /api/chat/stream/
    participant DB as Neon Postgres (pgvector + ORM)
    participant LLM as Gemini / OpenAI API

    Shopper->>React: IME-Safe Enter Submit ("Where is my order & find blue jackets < $100")
    React->>ChatAPI: POST /api/chat/stream/ (adrf/async view: Bearer JWT or Guest Cookie + CSRF)
    ChatAPI->>ChatAPI: EdgeScopedRateThrottle + Input Length Cap + PII Redact
    ChatAPI->>DB: async ORM / sync_to_async pgvector Search (product__is_active=True)
    ChatAPI->>LLM: System Policy + <retrieved_context> + Tool Schemas + User Prompt
    LLM-->>ChatAPI: Tool Call: get_my_orders() & search_products(max_price=100)
    ChatAPI->>DB: Query Order.objects.filter(user=request.user) (Programmatic RBAC)
    DB-->>ChatAPI: Verified User Orders + Live Variant Stock
    ChatAPI->>LLM: Redacted Tool Results
    LLM-->>ChatAPI: Streamed Answer + propose_cart_addition UI Card
    ChatAPI->>DB: await sync_to_async(close_old_connections)() + Persist ChatMessage
    ChatAPI-->>React: ASGI SSE StreamingHttpResponse (text/event-stream)
    React->>Shopper: Sanitize via DOMPurify/setHTML() + new URL() Origin Check + Explicit "Add to Cart" Button
```

---

## 11. Verified Official References

All specifications in this blueprint are grounded exclusively in verified official documentation and local `/modern-web-guidance` resources:

- **React, Vite, Router, State & Browser Standards:**
  - React CRA Sunset Announcement: `https://react.dev/blog/2025/02/14/sunsetting-create-react-app`
  - React Context Reference: `https://react.dev/reference/react/useContext` & `https://react.dev/reference/react/createContext`
  - React Router: `https://reactrouter.com/`
  - Vite Env Variables & Modes: `https://vite.dev/guide/env-and-mode.html`
  - Legacy CRA Env Vars (for `REACT_APP_*` warning): `https://create-react-app.dev/docs/adding-custom-environment-variables/`
  - Vercel Vite & Project Configuration (`vercel.json`): `https://vercel.com/docs/frameworks/frontend/vite` & `https://vercel.com/docs/project-configuration`
  - Axios Interceptors: `https://axios.rest/pages/advanced/interceptors`
  - Zustand: `https://zustand.docs.pmnd.rs`
  - TanStack Query: `https://tanstack.com/query/latest`
  - Redux Toolkit: `https://redux-toolkit.js.org` & `https://redux.js.org`
- **Django, DRF, Security & Database Pooling:**
  - Django Security & Settings (5.2 LTS): `https://docs.djangoproject.com/en/5.2/topics/security/` & `https://docs.djangoproject.com/en/5.2/ref/settings/`
  - Django Transactions (`select_for_update`): `https://docs.djangoproject.com/en/5.2/topics/db/transactions/`
  - Django REST Framework: `https://www.django-rest-framework.org/`
  - DRF SimpleJWT: `https://django-rest-framework-simplejwt.readthedocs.io/`
  - Django Filter: `https://django-filter.readthedocs.io/`
  - Django CORS Headers: `https://github.com/adamchainz/django-cors-headers#readme`
  - Django Axes: `https://django-axes.readthedocs.io/`
  - Django Two-Factor Auth: `https://django-two-factor-auth.readthedocs.io/`
  - `dj-database-url`: `https://pypi.org/project/dj-database-url/`
  - Psycopg 3: `https://www.psycopg.org/psycopg3/docs/`
  - Neon Django Guide: `https://neon.com/docs/guides/django`
  - PgBouncer Features: `https://www.pgbouncer.org/features.html`
- **Media Storage & Payments:**
  - Cloudinary Django & Python Integration: `https://cloudinary.com/documentation/django_integration` & `https://cloudinary.com/documentation/python_quickstart`
  - Supabase Storage: `https://supabase.com/docs/guides/storage`
  - Stripe Payment Element, Webhooks, CLI & Testing: `https://docs.stripe.com/payments/payment-element`, `https://docs.stripe.com/webhooks`, `https://docs.stripe.com/stripe-cli`, `https://docs.stripe.com/testing`
  - Razorpay Standard Checkout, Test Integration & Webhooks: `https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/`, `https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/test-integration/`, `https://razorpay.com/docs/webhooks/`
- **Hosting, Static Files, Audits, AI & Diagrams:**
  - Render Django Guide & Pricing: `https://render.com/docs/deploy-django` & `https://render.com/pricing`
  - Railway Django Guide & Pricing: `https://railway.com/guides/django` & `https://docs.railway.com/pricing/plans`
  - Vercel Python Runtime & Limits: `https://vercel.com/docs/functions/runtimes/python` & `https://vercel.com/docs/functions/limitations`
  - WhiteNoise for Django: `https://whitenoise.readthedocs.io/en/latest/django.html`
  - Supply-Chain Audits: `https://pypi.org/project/pip-audit/` & `https://docs.npmjs.com/cli/v10/commands/npm-audit`
  - Gemini Function Calling & LangGraph: `https://aistudio.google.com/docs/function-calling` & `https://reference.langchain.com/python/langgraph`
  - `pgvector` & OWASP LLM Top 10: `https://github.com/pgvector/pgvector` & `https://genai.owasp.org/llm-top-10/`
  - Mermaid v10/v11 Syntax Docs: `https://mermaid.js.org/syntax/flowchart.html`, `https://mermaid.js.org/syntax/entityRelationshipDiagram.html`, `https://mermaid.js.org/syntax/sequenceDiagram.html`

---

## 12. Checklist Traceability Matrix

| Requirement Area | Checklist Item | Blueprint Section |
|---|---|---|
| **Impl 1: Database & Storage** | Neon/Supabase pooled `DATABASE_URL` (`?sslmode=require`, pooler caveats) | §2.1, §4.1 |
| **Impl 1: Database & Storage** | Public media bucket (Cloudinary vs Supabase Storage) | §2.2, §4.4 |
| **Impl 1: Database & Storage** | Core models (`User`, `Category`, `Product`, `ProductVariant` SKU/size/color/stock, `Cart`/`CartItem`, `Order(idempotency_key, expires_at)`, `OrderItem`, `Payment`, `WebhookEvent`, `Coupon`/`CouponRedemption`, AI hooks) | §4.2, §4.3 |
| **Impl 2: Backend API & Admin** | `settings.py` (`dj-database-url`, `psycopg[binary]`, `django-cors-headers`, `CSRF_COOKIE_DOMAIN`, unified `EdgeScopedRateThrottle` / `NUM_PROXIES = k + 1` on Railway/non-CF) | §4.1, §5.1, §5.3 |
| **Impl 2: Backend API & Admin** | JWT auth (`djangorestframework-simplejwt`), `/api/auth/csrf/`, REST endpoints (`django-filter` price/category), cart, checkout | §5.1, §5.2, §5.4 |
| **Impl 2: Backend API & Admin** | Atomic stock locking (`transaction.atomic()` + `select_for_update(of=('self',)).order_by('pk')` + lock-isolated gateway call) | §5.4 |
| **Impl 2: Backend API & Admin** | Customized Django admin (`search_fields`, `list_filter`, `TabularInline` for `ProductVariant`, `EnforceOTPAdminSite`) | §5.5 |
| **Impl 3: Payments & Webhooks** | Payment intent / order creation via Stripe & Razorpay SDKs | §2.3, §6.1 |
| **Impl 3: Payments & Webhooks** | Unauthenticated, CSRF-exempt `/api/payments/webhook/{provider}/` (and `/api/payments/webhook/`) verifying signatures, `WebhookEvent` dedup & TTL reaper | §6.2 |
| **Impl 4: Frontend Storefront** | Axios client with `withCredentials`, shared `refreshAccessToken()` mutex & CSRF token bootstrap | §7.2 |
| **Impl 4: Frontend Storefront** | Global state comparison & choice (Zustand + TanStack Query vs RTK vs Context) | §2.5, §7.3 |
| **Impl 4: Frontend Storefront** | `react-router` routes (`/`, `/shop`, `/product/:slug`, `/cart`, `/checkout`, `/orders`) & checkout UI | §7.1 |
| **Impl 5: Deployment & Production** | Env vars (`SECRET_KEY`, `DATABASE_URL`, `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_COOKIE_DOMAIN`, payment keys) | §9.1 |
| **Impl 5: Deployment & Production** | `whitenoise` static files for `/admin`, Render Pre-Deploy `migrate`, `vercel.json` CSP/HSTS, `VITE_API_URL`, E2E test payment runbook | §2.4, §7.4, §9.2–§9.4 |
| **Sec 1: Backend & API Security** | `DEBUG=False`, 50+ char `SECRET_KEY`, strict `ALLOWED_HOSTS`, `CORS_ALLOW_ALL_ORIGINS=False` + `CORS_ALLOWED_ORIGINS` | §5.1, §8.1 |
| **Sec 1: Backend & API Security** | `OrderViewSet.get_queryset()` + `IsOwner` against IDOR, unified `EdgeScopedRateThrottle` + `django-axes` (`HTTP_CF_CONNECTING_IP` -> `HTTP_TRUE_CLIENT_IP` -> `REMOTE_ADDR`, `email` auth field + lockout CI test, or `IPWARE_STRICT=False` + `k` vs `k+1` XFF on Railway/non-CF), `/api/csp-reports/` parsers & 16 KB cap, secret `ADMIN_URL`, `AdminSiteOTPRequired` (`super().has_permission` + `user_has_device`) | §5.1, §5.3–§5.5, §9.4–§9.5 |
| **Sec 2: Auth & Session Security** | Refresh token in `HttpOnly`, `Secure`, `SameSite=Lax` cookie (not `localStorage`), short-lived in-memory access token (5–15 min) | §3.1, §5.2, §7.2 |
| **Sec 2: Auth & Session Security** | `ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True`, `AUTH_PASSWORD_VALIDATORS`, Argon2 + PBKDF2 | §5.1, §5.2 |
| **Sec 3: Payment & Logic Integrity** | Backend-only DB total & discount calculation, cryptographic webhook verification (`construct_event` / HMAC-SHA256), `transaction.atomic()` + `select_for_update()` for stock & single-use coupon redemption | §5.4, §6.2 |
| **Sec 4: DB & File Upload Security** | `?sslmode=require` on `DATABASE_URL`; `.jpg`/`.png`/`.webp` whitelist, `python-magic` MIME, Pillow `verify()` + re-encode (SVG blocked), max 5 MB | §4.1, §4.4 |
| **Sec 5: Network, Headers & Secrets** | `SECURE_SSL_REDIRECT=True`, `SECURE_PROXY_SSL_HEADER`, `SECURE_HSTS_SECONDS=31536000`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True` | §8.2 |
| **Sec 5: Network, Headers & Secrets** | Never prefix secrets with `VITE_` / `REACT_APP_`, run `pip-audit` & `npm audit`, `/modern-web-guidance` headers | §3.3, §8.3, §9.3 |
