import { useEffect } from "react";
import { Link, NavLink, Outlet } from "react-router";
import { useLogout } from "../hooks/useAuth";
import { useCart } from "../hooks/useCart";
import { bootstrapAuthSession } from "../lib/api";
import { useAuthStore } from "../stores/authStore";
import {
  getGuestCartTotalCount,
  useGuestCartStore,
} from "../stores/guestCartStore";

export function Layout() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const user = useAuthStore((state) => state.user);
  const isBootstrapped = useAuthStore((state) => state.isBootstrapped);
  const guestItems = useGuestCartStore((state) => state.items);
  const { data: serverCart } = useCart();
  const logoutMutation = useLogout();

  useEffect(() => {
    if (!accessToken && !isBootstrapped) {
      void bootstrapAuthSession();
    }
  }, [accessToken, isBootstrapped]);

  const cartCount = accessToken
    ? (serverCart?.items ?? []).reduce((sum, item) => sum + item.quantity, 0)
    : getGuestCartTotalCount(guestItems);

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="site-header">
        <div className="container header-inner">
          <Link to="/" className="brand-logo">
            <span className="brand-dot" aria-hidden="true" />
            <span>EcomSite</span>
          </Link>

          <nav className="primary-nav" aria-label="Main navigation">
            <NavLink to="/" end className="nav-link">
              Home
            </NavLink>
            <NavLink to="/shop" className="nav-link">
              Shop
            </NavLink>
            {accessToken ? (
              <NavLink to="/orders" className="nav-link">
                Orders
              </NavLink>
            ) : null}
          </nav>

          <div className="header-actions">
            <Link to="/cart" className="cart-pill" aria-label={`Cart (${cartCount} items)`}>
              <span>Cart</span>
              <span className="cart-badge" data-testid="cart-count-badge">
                {cartCount}
              </span>
            </Link>

            {accessToken ? (
              <>
                {user ? (
                  <span
                    style={{
                      fontSize: "0.875rem",
                      color: "var(--text-secondary)",
                      fontWeight: 500,
                    }}
                  >
                    {user.username || user.email}
                  </span>
                ) : null}
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={() => logoutMutation.mutate()}
                  disabled={logoutMutation.isPending}
                >
                  {logoutMutation.isPending ? "Signing out..." : "Sign Out"}
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn btn-outline btn-sm">
                  Sign In
                </Link>
                <Link to="/register" className="btn btn-primary btn-sm">
                  Register
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main id="main-content" className="main-content">
        <Outlet />
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <span>EcomSite Storefront &bull; Verified INR Pricing &amp; Atomic Inventory</span>
          <span>Secure Checkout</span>
        </div>
      </footer>
    </div>
  );
}
