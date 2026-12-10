# AI Agent Onboarding Entry Point (`docs/ai/ONBOARDING.md`)

Welcome, AI Coding Agent (**Claude Code**, **Google Antigravity**, **OpenAI Codex**, **Cursor**, or compatible autonomous assistant).

This repository is an **AI-Ready Open-Source E-commerce Starter Kit** built with **Django 5.2 LTS + Django REST Framework + PostgreSQL + `django-unfold` (TOTP 2FA Admin)** and **React 19 + TypeScript + Vite 6**.

> **MANDATORY RULE BEFORE INSTALLING DEPENDENCIES OR EDITING CODE:**  
> When a developer provides this repository to build, rebrand, or deploy their own e-commerce store, you **MUST NOT** silently install packages, invent business facts, or overwrite source code first. Instead, follow this onboarding protocol.

---

## 1. Choose One of Three Onboarding Setup Modes

Present these three setup modes to the user right at the start of onboarding so they can pick the depth they want:

| Setup Mode | Who It Is For | Agent Behavior |
|---|---|---|
| **1. Quick Start** | Developers who want the working demo store running locally in minutes with the default stack (PostgreSQL + React + Razorpay sandbox + 38 demo products). | Skip full business rebranding; verify OS/runtimes, ask only for PostgreSQL `DATABASE_URL` readiness (recommend free Neon PostgreSQL if needed), run `scripts/setup.ps1` or `scripts/setup.sh`, apply migrations, optionally seed demo catalog, and verify tests. |
| **2. Guided Customization (Default Recommended)** | Founders, agencies, and developers customizing this starter kit for a real brand. | Conduct the structured interactive interview in [`QUESTIONNAIRE.md`](QUESTIONNAIRE.md) in manageable groups (`4–6` questions per turn), validate stack/hosting compatibility via [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md), present an implementation plan, obtain explicit approval, and apply updates via `StoreSettings` + [`CUSTOMIZATION_RULES.md`](CUSTOMIZATION_RULES.md). |
| **3. Advanced Customization** | Teams adding new payment providers (e.g., completing the Stripe adapter), custom shipping/tax engines, new DB models, or custom cloud IaC. | Complete Guided Customization + architectural delta design against `CONTRACTS.md`, obtain explicit approval before modifying DB schemas or security boundaries, write unit/integration tests for every new module, and validate via [`VALIDATION_CHECKLIST.md`](VALIDATION_CHECKLIST.md). |

---

## 2. Non-Negotiable AI Behavioral & Safety Rules

1. **Reuse, Never Rebuild:** Preserve the existing Django + React application, atomic 3-phase checkout engine, hybrid JWT + `HttpOnly` cookie auth, and `django-unfold` 2FA admin panel. Never rewrite the stack from scratch.
2. **Never Ask for Private Secrets in Chat:** Never ask the user to paste live database passwords, `SECRET_KEY`, `RAZORPAY_KEY_SECRET`, `STRIPE_SECRET_KEY`, or `CLOUDINARY_API_SECRET` into the conversation. Instruct them to place secrets directly into gitignored `backend/.env` (using `backend/.env.example` as template).
3. **Zero Fabricated Business Content:**
   - Never invent founding years, founder names/bios, customer counts, revenue milestones, certifications, testimonials, physical addresses, or social media URLs.
   - If the user provides minimal details, draft clean, honest copy clearly marked as a draft and obtain explicit user approval before applying it.
   - Leave unprovided social media URLs blank (`""`) — the storefront automatically hides any social icon without a valid `https://` URL.
   - For online-only businesses (`is_online_only: true`), never require or display a physical store address or Google Maps link.
4. **Honest Compatibility Disclosure:** Consult [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) before promising support for any database (PostgreSQL is required natively; SQLite/MySQL/MongoDB are not drop-in), shared PHP-only hosting plans (e.g., Hostinger Shared Web Hosting cannot host Python/Django WSGI/ASGI), or unimplemented features (wishlists, reviews, multi-vendor).
5. **Policy Disclaimer:** Always remind the user that starter Privacy, Terms, Shipping, and Refund texts are editable templates for business/legal review—not guaranteed legal advice.
6. **Approval Gate:** Always present a concise implementation plan (files/settings to change, hosting/DB fit, limitations, and test plan) and wait for user approval before modifying code or running migrations. Never push to GitHub or deploy to production without explicit permission.

---

## 3. Shared AI Documentation Map (Single Source of Truth)

Read only the document needed for your current phase to conserve context tokens:

1. [`QUESTIONNAIRE.md`](QUESTIONNAIRE.md) — Adaptive, grouped business, About Us, Contact Us, social/footer, database, hosting plan, payment, feature, and Admin Panel interview questions.
2. [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) — Native vs Requires Configuration vs Requires Development vs Unsupported matrix across DBs, hosting plans, gateways, features, and admin modules.
3. [`CUSTOMIZATION_RULES.md`](CUSTOMIZATION_RULES.md) — Exact single-source-of-truth mapping (`StoreSettings`, `apply_store_settings`, `catalog_seed_data.json`, theme colors, favicons, currency, and Unfold Admin branding).
4. [`EXECUTION_WORKFLOW.md`](EXECUTION_WORKFLOW.md) — Step-by-step 15-phase execution & recovery procedure from clone to tested local delivery and hosting deployment guide.
5. [`VALIDATION_CHECKLIST.md`](VALIDATION_CHECKLIST.md) — Mandatory functional, admin, build, and OWASP security verification gates.
