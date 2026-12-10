# Admin Panel Troubleshooting (`docs/admin/TROUBLESHOOTING.md`)

## 1. Visiting `/admin/` Shows `404 Not Found`

**Why:** For security, the default `/admin/` path is never mounted.
**Fix:** Open `backend/.env`, read the `ADMIN_URL` variable (e.g., `ADMIN_URL=ops-portal-9f4c2a/`), and navigate to `http://localhost:8000/ops-portal-9f4c2a/`.

---

## 2. Redirect Loop or Unable to Access Admin After Login

- **Non-Staff Account:** Only users with `is_staff=True` can access the admin panel. Verify via shell if needed:
  ```bash
  python backend/manage.py shell -c "from django.contrib.auth import get_user_model; u=get_user_model().objects.get(email='you@example.com'); print(u.is_staff, u.is_active)"
  ```
- **TOTP 2FA Not Yet Completed:** `EnforceOTPAdminSite` blocks access until you finish scanning the TOTP QR code and confirming a 6-digit code at `/account/two_factor/setup/`.
- **Lost Authenticator Device (Local Recovery):** In local development, a console operator can remove a locked TOTP device so the staff user can re-enroll on next login:
  ```bash
  python backend/manage.py shell -c "from django_otp.plugins.otp_totp.models import TOTPDevice; TOTPDevice.objects.filter(user__email='you@example.com').delete()"
  ```

---

## 3. Locked Out After 5 Failed Login Attempts (`django-axes`)

**Why:** `django-axes` enforces a 15-minute lockout after 5 consecutive failed password attempts for a `(username, ip_address)` pair.
**Fix:** Wait 15 minutes, clear the lockout via **Access & Security → Login Lockouts** from another superuser account, or reset lockouts from the CLI:
```bash
python backend/manage.py axes_reset
```

---

## 4. Admin Page Appears Unstyled in `DEBUG=False` Mode

**Why:** WhiteNoise (`CompressedManifestStaticFilesStorage`) serves static files from `backend/staticfiles/` when `DEBUG=False`.
**Fix:** Run `collectstatic` whenever deploying or testing with `DEBUG=False`:
```bash
python backend/manage.py collectstatic --no-input
```

---

## 5. Product Image File Upload Fails in `ProductAdmin`

- **`Image upload service is not configured`:** Set `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` in `backend/.env` (or leave **Upload Product Image** empty and enter a `/products/your-photo.webp` local path in **Primary image url**).
- **`Unsupported image file` / `exceeds 5 MB`:** The 5-stage security validator accepts only `.jpg`, `.jpeg`, `.png`, and `.webp` files up to `5 MB` and `4096 x 4096` pixels (`SVG` uploads are rejected to prevent stored XSS).
