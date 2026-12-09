---
description: "React + Vite + React Router v7, Zustand + TanStack Query, single-flight JWT refresh mutex, CSP/Trusted Types, and Modern Web Guidance UI/CWV rules."
trigger: glob
globs: "**/frontend/**/*.ts, **/frontend/**/*.tsx, **/frontend/**/*.css, **/frontend/vercel.json"
---

# React + Vite Storefront Standards (`/modern-web-guidance` v1.0.4)

1. **Environment & Secret Isolation:**
   - Use `import.meta.env.VITE_API_URL` (origin without `/api` suffix, e.g. `http://localhost:8000` or `https://api.yourdomain.com`, or `""` under same-origin rewrite). Never prefix any secret key with `VITE_` or `REACT_APP_`.

2. **Hybrid Auth Client & State Architecture:**
   - `useAuthStore` (Zustand, non-persisted): holds `accessToken` and `user` in JS memory only (never `localStorage`).
   - `src/lib/api.ts`: `axios.create({ baseURL: API_BASE, withCredentials: true })` using a shared single-flight `refreshAccessToken()` promise mutex (fetching `csrftoken` cookie or `GET /api/auth/csrf/` and sending `X-CSRFToken`) so parallel `401` responses and future SSE `fetch()` streams never race token rotation.
   - `useGuestCartStore` (Zustand `persist`, key `ecom_guest_cart`): stores anonymous `{ variantId, quantity }` items and merges via `POST /api/cart/merge/` on login/register.
   - TanStack Query manages all server state (`products`, `categories`, `cart`, `orders`) with explicit loading, empty, and error UI states.

3. **DOM Security, Native `<dialog>` & Accessibility:**
   - Never use `innerHTML`, `outerHTML`, `eval`, or raw `dangerouslySetInnerHTML`. Sanitize rich HTML/Markdown via code-split `DOMPurify.sanitize(..., { RETURN_TRUSTED_TYPE: true })` with strict tag/attribute allowlists and `new URL(href, window.location.origin)` origin validation.
   - Use native `<dialog>` + `.showModal()` for modals (`dialog:modal { overscroll-behavior: contain; }` and `dialog::backdrop { overflow: hidden; overscroll-behavior: contain; }`) and `<dialog popover>` for non-modal drawers.
   - Forms require `<label htmlFor>` via `useId()`, `autocomplete` tokens, `spellcheck="false"` on email, `type="text" inputmode="numeric"` for OTP/card inputs, format hints above inputs (`aria-describedby`), and IME-safe Enter guards (`!e.nativeEvent.isComposing && e.keyCode !== 229` + `< 50ms` `compositionend` guard).

4. **Core Web Vitals (LCP, CLS, INP):**
   - Set `fetchpriority="high"`, eager loading, explicit `width`/`height`, and `<picture>` (`f_auto,q_auto` Cloudinary URLs) ONLY on the primary hero / PDP image (never combine `fetchpriority="high"` with `loading="lazy"`).
   - Apply `loading="lazy"` plus `content-visibility: auto; contain-intrinsic-size: auto 320px;` on below-the-fold catalog grids. Route-split `/checkout` (and future chat) via `React.lazy` / dynamic `import()`.
