# Troubleshooting Guide (`docs/TROUBLESHOOTING.md`)

## 1. Windows Smart App Control / Application Control Blocks `.exe` or `.node`

**Symptom:** Running `.venv\Scripts\pip.exe`, `.venv\Scripts\pytest.exe`, or `@rollup/rollup-win32-x64-msvc` fails with *"An Application Control policy has blocked this file"*.

**Solution:**
- **Python CLI tools:** Always invoke modules through the signed `python.exe` binary inside `.venv`:
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
  .\.venv\Scripts\python.exe -m pytest
  .\.venv\Scripts\python.exe backend\manage.py runserver localhost:8000
  ```
- **PostgreSQL driver & Rollup:** Already solved in the repo—`backend/requirements.txt` automatically installs signed `psycopg2-binary` on `win32` (and `psycopg[binary]` v3 on Linux/macOS), and `frontend/package.json` pins `"rollup": "npm:@rollup/wasm-node@^4.35.0"`.

---

## 2. `ImproperlyConfigured` on Django Startup

- **`SECRET_KEY environment variable is required` / `< 50 characters`:** Ensure `backend/.env` exists (`scripts/setup.ps1` or `scripts/setup.sh` generates a compliant 50+ char key automatically). When `DEBUG=False`, `SECRET_KEY` must be at least 50 random characters and cannot start with `django-insecure-` or `replace-with-`.
- **`ADMIN_URL must be set to a non-default secret slug`:** `ADMIN_URL` cannot be empty or `admin/`. Use a unique path like `ops-portal-9f4c2a/`.
- **`Only PostgreSQL is supported; SQLite fallback is disabled`:** Set a valid `postgresql://...` `DATABASE_URL` in `backend/.env`.

---

## 3. `"Payment gateway failed to create payment session."` During Checkout

**Cause:** `PAYMENT_PROVIDER=RAZORPAY` is active, the order total is greater than `0.00`, and `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` in `backend/.env` are still blank or invalid.

**Solutions:**
- Add valid Razorpay Test Mode keys (`rzp_test_...`) in `backend/.env` and `VITE_RAZORPAY_KEY_ID=rzp_test_...` in `frontend/.env`, then restart Django and Vite; **or**
- Test full end-to-end checkout without gateway keys using a 100%-discount coupon (e.g., `FREE100`), which settles `₹0.00` orders directly in Phase A.

---

## 4. `403 Forbidden` on Silent Token Refresh or Logout

**Cause:** `/api/auth/token/refresh/` and `/api/auth/logout/` require both a valid `X-CSRFToken` header and an exact `Origin == FRONTEND_ORIGIN` match.

**Solution:** Ensure `FRONTEND_ORIGIN` and `CORS_ALLOWED_ORIGINS` in `backend/.env` match the exact browser URL you opened (e.g., `http://localhost:5173` — do not mix `http://127.0.0.1:5173` with `http://localhost:5173`).

---

## 5. Visiting `/admin/` Returns `404 Not Found`

**Expected Behavior:** Default `/admin/` is intentionally disabled for security. Check `ADMIN_URL` in `backend/.env` and visit `http://localhost:8000/<ADMIN_URL>` instead. For admin-specific login/2FA questions, see [`docs/admin/TROUBLESHOOTING.md`](admin/TROUBLESHOOTING.md).
