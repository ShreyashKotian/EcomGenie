# Admin Roles, Permissions & 2FA Access Control (`docs/admin/ROLES_AND_PERMISSIONS.md`)

EcomSite uses Django's built-in **Group + Model Permission RBAC** layered underneath **`EnforceOTPAdminSite`**, ensuring every staff member has both mandatory TOTP 2FA and least-privilege model access.

---

## 1. Access Tiers

| Tier | Flags Required | Capabilities |
|---|---|---|
| **Customer** | `is_active=True`, `is_staff=False` | Storefront shopping, cart, checkout, and own orders only. **Zero access** to `/{ADMIN_URL}` (redirected away even if authenticated). |
| **Scoped Staff Operator** | `is_active=True`, `is_staff=True`, enrolled TOTP 2FA (`is_verified()`), assigned to one or more **Groups** | Can access `/{ADMIN_URL}` **only** after TOTP verification, and sees/edits only the Django models granted to their assigned `Group(s)`. |
| **Superuser (Store Owner)** | `is_active=True`, `is_staff=True`, `is_superuser=True`, enrolled TOTP 2FA (`is_verified()`) | Full administrative access across all catalog, order, payment, `StoreSettings`, user, group, and 2FA device tables. |

---

## 2. Recommended Least-Privilege Staff Groups

Create these groups under **Access & Security → Groups** (`/{ADMIN_URL}auth/group/add/`) when onboarding multiple team members:

### A. `Catalog & Content Manager`
- **`catalog | category`:** `view`, `add`, `change`
- **`catalog | product`:** `view`, `add`, `change`
- **`catalog | product variant`:** `view`, `add`, `change`
- **`core | store settings`:** `view`, `change`
- *(Omit `delete` permissions in production if you prefer deactivating products via `is_active=False` to preserve historical order FK references.)*

### B. `Order & Fulfillment Specialist`
- **`orders | order`:** `view`, `change` *(financial totals, line items, and shipping snapshots are `readonly_fields` in `OrderAdmin`, so fulfillment staff can safely update `status` to `SHIPPED` without altering order amounts)*
- **`orders | order item`:** `view`
- **`payments | payment`:** `view`
- **`catalog | product` & `product variant`:** `view` *(or `change` if fulfillment also updates warehouse stock counts)*

### C. `Customer Support & Promotions`
- **`core | contact inquiry`:** `view`, `change` *(customer message fields are read-only; staff update `status` and `staff_notes`)*
- **`orders | order`:** `view`
- **`orders | coupon` & `coupon redemption`:** `view`, `add`, `change`

---

## 3. Onboarding a New Staff Member Safely

1. As a Superuser, open **Access & Security → Users → Add user**.
2. Set their email, username, and a strong temporary password.
3. On the user's edit screen:
   - Check **`Staff status`** (`is_staff=True`).
   - Leave **`Superuser status`** unchecked unless they are a full system owner.
   - Assign them to the appropriate **Group** (`Catalog & Content Manager`, `Order & Fulfillment Specialist`, etc.).
4. Have the staff member visit `https://api.yourdomain.com/<ADMIN_URL>`—`EnforceOTPAdminSite` will automatically force them into `/account/two_factor/setup/` to enroll their personal TOTP authenticator before granting access to a single admin screen.
5. To revoke access immediately when a team member leaves, uncheck **`Active`** (`is_active=False`) or **`Staff status`** on their User record.
