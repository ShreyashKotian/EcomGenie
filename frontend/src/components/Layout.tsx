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
import { SkBrandLogo } from "./SkBrandLogo";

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
          <Link to="/" className="brand-logo" aria-label="SK Home">
            <SkBrandLogo />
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
          <span className="footer-brand-note">
            SK Store &bull; Verified INR Pricing &amp; Atomic Inventory &bull; Secure Checkout
          </span>
          <div className="footer-attribution">
            <span className="footer-credit">
              Powered by{" "}
              <a
                href="https://shreyashkotian.vercel.app"
                target="_blank"
                rel="noopener noreferrer"
                className="footer-credit-link"
              >
                ShreyashK
              </a>
            </span>
            <div className="footer-social-links">
              <a
                href="https://www.linkedin.com/in/shreyashkotian"
                target="_blank"
                rel="noopener noreferrer"
                className="footer-social-link"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  width="15"
                  height="15"
                  fill="currentColor"
                  aria-hidden="true"
                  className="footer-social-icon"
                >
                  <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77Z" />
                </svg>
                <span>LinkedIn</span>
              </a>
              <a
                href="https://www.naukri.com/code360/profile/9a5d3fa0-9066-49ff-bafb-f97b25cacc33"
                target="_blank"
                rel="noopener noreferrer"
                className="footer-social-link footer-code360-badge"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  width="15"
                  height="15"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                  className="footer-social-icon"
                >
                  <polyline points="8 6 2 12 8 18" />
                  <polyline points="16 6 22 12 16 18" />
                  <line x1="14" y1="4" x2="10" y2="20" />
                </svg>
                <span>Code360</span>
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
