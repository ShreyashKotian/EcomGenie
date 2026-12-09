# EcomSite Multi-Agent Engineering Rules

## 1. Source of Truth
- **Architecture & Scope:** `./ECOMMERCE_ENGINEERING_BLUEPRINT.md` is authoritative. Ask user approval before any major architectural deviation.
- **Shared Contracts:** `./CONTRACTS.md` defines API routes, payloads, error envelopes, DB conventions, auth/RBAC, and `.env.example` keys.
- **Execution State:** `./STATUS.md` tracks milestone acceptance criteria, dependencies, blockers, and the last verified Git commit hash.
- **Stack Rules:** Auto-loaded via `.agents/rules/django_backend.md`, `.agents/rules/react_frontend.md`, and `.agents/rules/security_audit.md`.

## 2. Single-Owner Write Boundaries
Every writable path has exactly **one** owner per milestone:
- **Senior Fullstack Manager (Primary Session Only):** Owns `CONTRACTS.md`, `STATUS.md`, `AGENTS.md`, `.agents/**`, `package.json`, lockfiles, `requirements*.txt`, `.env.example`, `backend/config/settings.py`, `frontend/vite.config.ts`, `frontend/vercel.json`, CI/DevOps configs, Git worktrees/merges, and direct 1–2 file glue fixes.
- **`team-db`:** `backend/apps/*/models.py`, `migrations/*.py`, `selectors.py`, `seed_*.py`, `test_models.py`.
- **`team-backend`:** `backend/apps/*/{urls,views,serializers,filters,services,providers,validators,permissions,throttling,authentication,admin,forms}.py`, `backend/config/{urls,admin,apps}.py`, non-seed management commands, API/unit tests.
- **`team-frontend`:** `frontend/src/**/*.{ts,tsx,css}` (pages, components, Zustand stores, TanStack Query hooks, `lib/api.ts`, Vitest tests).
- **`team-security`:** **Strictly read-only** (`read_file` only). Outputs solely `file:line — severity — exact fix` (or `PASS`).

## 3. Core Project Invariants & Anti-Stubbing
- **Zero Fake Implementations:** Never ship placeholder logic, hardcoded API payloads, dummy auth bypasses, `TODO` stubs, or duplicate services.
- **Honest Verification:** Never disable tests, weaken assertions, suppress compiler/lint errors, or report unexecuted checks as passed.
- **Financial & Stock Integrity:** Money uses `DecimalField(max_digits=10, decimal_places=2)` (and `BigIntegerField` minor units on `Payment`); never `FloatField`. Server calculates all totals from DB `ProductVariant.price` inside `transaction.atomic()` + sorted `select_for_update(of=('self',))`; external payment HTTP calls run strictly outside DB row locks.
- **Auth & Secrets:** Access JWTs (10m) live strictly in JS memory; refresh tokens (7d) use rotating blacklisted `HttpOnly; SameSite=Lax` cookies with `csrf_protect` + exact `Origin` check. Never expose secrets in `VITE_*` or commit `.env`.

## 4. Token Discipline, Concurrency & Recovery Guardrails
- **No Subagent Nesting:** Subagents (`team-*`) must never invoke child agents or workflows.
- **Contract-First:** Manager updates `CONTRACTS.md` *before* spawning builders and notifies dependent teams immediately on any contract delta.
- **Worktree Concurrency (Max 2):** Run `team-db`/contracts first when dependent, then at most **2** non-overlapping builders concurrently in isolated Git worktrees (`.worktrees/<milestone>-<team>`).
- **Model Tiering (`invoke_subagent`):** Use `flash` for routine schema/CRUD/UI work and `inherit` / `pro` for complex concurrency locks, payment cryptography, and `team-security` audits.
- **Reuse Idle Subagents:** Keep active milestone subagents alive (`Idle`) and re-message them via `send_message` for same-milestone fixes; clean up worktrees after milestone merge.
- **Scoped Handoffs (< 15 Lines):** Prompts include only milestone goal, target paths, and relevant `CONTRACTS.md` excerpts (never full chat history). Subagent replies must stay under **15 lines** (`Changed`, `Contracts`, `Checks`, `Blockers`) with zero raw passing logs.
- **3-Attempt Retry Cap:** Stop immediately after 3 consecutive build/test/fix failures, record the exact error in `STATUS.md`, and ask the user.
- **Session Recovery:** On resume, check `git status`, `STATUS.md`, and `CONTRACTS.md` first and continue from the last verified Git checkpoint.
