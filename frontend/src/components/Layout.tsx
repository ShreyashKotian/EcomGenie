import { useEffect } from "react";
import { Link, NavLink, Outlet } from "react-router";
import { useLogout } from "../hooks/useAuth";
import { useCart } from "../hooks/useCart";
import { useSiteConfig } from "../hooks/useSiteConfig";
import { bootstrapAuthSession } from "../lib/api";
import { DEFAULT_SITE_CONFIG } from "../lib/defaultSiteConfig";
import {
  formatTelHref,
  formatWhatsAppHref,
  isValidHexColor,
  isValidHttpsUrl,
} from "../lib/sanitize";
import { useAuthStore } from "../stores/authStore";
import {
  getGuestCartTotalCount,
  useGuestCartStore,
} from "../stores/guestCartStore";
import { SkBrandLogo } from "./SkBrandLogo";

function formatSocialPlatformLabel(key: string): string {
  const normalized = key.trim().toLowerCase();
  const labels: Record<string, string> = {
    instagram: "Instagram",
    facebook: "Facebook",
    twitter: "X (Twitter)",
    x: "X",
    youtube: "YouTube",
    linkedin: "LinkedIn",
    threads: "Threads",
    pinterest: "Pinterest",
    github: "GitHub",
  };
  if (labels[normalized]) {
    return labels[normalized];
  }
  return key
    .trim()
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function StoreSocialIcon({ platform }: { platform: string }) {
  const key = platform.trim().toLowerCase();
  if (key === "instagram") {
    return (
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
        <rect x="2" y="2" width="20" height="20" rx="5" ry="5" />
        <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
        <line x1="17.5" y1="6.5" x2="17.51" y2="6.5" />
      </svg>
    );
  }
  if (key === "facebook") {
    return (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        width="15"
        height="15"
        fill="currentColor"
        aria-hidden="true"
        className="footer-social-icon"
      >
        <path d="M14 13.5h2.5l1-4H14v-2c0-1.03 0-2 2-2h1.5V2.14c-.326-.043-1.557-.14-2.857-.14C11.928 2 10 3.657 10 6.7v2.8H7v4h3V22h4v-8.5Z" />
      </svg>
    );
  }
  if (key === "youtube") {
    return (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        width="15"
        height="15"
        fill="currentColor"
        aria-hidden="true"
        className="footer-social-icon"
      >
        <path d="M21.58 7.19a2.75 2.75 0 0 0-1.94-1.94C17.93 4.8 12 4.8 12 4.8s-5.93 0-7.64.45A2.75 2.75 0 0 0 2.42 7.19 28.6 28.6 0 0 0 2 12a28.6 28.6 0 0 0 .42 4.81 2.75 2.75 0 0 0 1.94 1.94c1.71.45 7.64.45 7.64.45s5.93 0 7.64-.45a2.75 2.75 0 0 0 1.94-1.94A28.6 28.6 0 0 0 22 12a28.6 28.6 0 0 0-.42-4.81ZM10 15V9l5.2 3-5.2 3Z" />
      </svg>
    );
  }
  if (key === "twitter" || key === "x") {
    return (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        width="15"
        height="15"
        fill="currentColor"
        aria-hidden="true"
        className="footer-social-icon"
      >
        <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
      </svg>
    );
  }
  return (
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
      <circle cx="12" cy="12" r="10" />
      <line x1="2" y1="12" x2="22" y2="12" />
      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
    </svg>
  );
}

export function Layout() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const user = useAuthStore((state) => state.user);
  const isBootstrapped = useAuthStore((state) => state.isBootstrapped);
  const guestItems = useGuestCartStore((state) => state.items);
  const { data: serverCart } = useCart();
  const logoutMutation = useLogout();
  const { config } = useSiteConfig();

  useEffect(() => {
    if (!accessToken && !isBootstrapped) {
      void bootstrapAuthSession();
    }
  }, [accessToken, isBootstrapped]);

  useEffect(() => {
    const nextTitle =
      config.seo_title.trim() ||
      config.brand_name.trim() ||
      DEFAULT_SITE_CONFIG.seo_title;
    document.title = nextTitle;

    const rootStyle = document.documentElement.style;
    rootStyle.setProperty(
      "--brand-primary",
      isValidHexColor(config.primary_color)
        ? config.primary_color.trim()
        : DEFAULT_SITE_CONFIG.primary_color
    );
    rootStyle.setProperty(
      "--brand-accent",
      isValidHexColor(config.accent_color)
        ? config.accent_color.trim()
        : DEFAULT_SITE_CONFIG.accent_color
    );
  }, [
    config.seo_title,
    config.brand_name,
    config.primary_color,
    config.accent_color,
  ]);

  const cartCount = accessToken
    ? (serverCart?.items ?? []).reduce((sum, item) => sum + item.quantity, 0)
    : getGuestCartTotalCount(guestItems);

  const brandName = config.brand_name.trim() || "SK";
  const supportEmail =
    config.support_email.trim() || config.official_email.trim();
  const telHref = formatTelHref(config.support_phone);
  const waHref = formatWhatsAppHref(config.whatsapp_number);

  const validSocialEntries = Object.entries(config.social_links ?? {}).filter(
    ([platform, url]) => Boolean(platform.trim()) && isValidHttpsUrl(url)
  );

  const validAuthorUrl = isValidHttpsUrl(config.author_url)
    ? config.author_url.trim()
    : DEFAULT_SITE_CONFIG.author_url;
  const validLinkedInUrl = isValidHttpsUrl(config.author_linkedin_url)
    ? config.author_linkedin_url.trim()
    : DEFAULT_SITE_CONFIG.author_linkedin_url;
  const validCode360Url = isValidHttpsUrl(config.author_code360_url)
    ? config.author_code360_url.trim()
    : DEFAULT_SITE_CONFIG.author_code360_url;

  const paymentMethods = (config.supported_payment_methods ?? [])
    .map((item) => item.trim())
    .filter(Boolean);

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="site-header">
        <div className="container header-inner">
          <Link
            to="/"
            className="brand-logo"
            aria-label={`${brandName} Home`}
          >
            <SkBrandLogo
              monogram={config.logo_text}
              brandName={brandName}
              logoUrl={config.logo_url}
              primaryColor={config.primary_color}
              accentColor={config.accent_color}
            />
          </Link>

          <nav className="primary-nav" aria-label="Main navigation">
            <NavLink to="/" end className="nav-link">
              Home
            </NavLink>
            <NavLink to="/shop" className="nav-link">
              Shop
            </NavLink>
            <NavLink to="/about" className="nav-link">
              About
            </NavLink>
            <NavLink to="/contact" className="nav-link">
              Contact
            </NavLink>
            {accessToken ? (
              <NavLink to="/orders" className="nav-link">
                Orders
              </NavLink>
            ) : null}
          </nav>

          <div className="header-actions">
            <Link
              to="/cart"
              className="cart-pill"
              aria-label={`Cart (${cartCount} items)`}
            >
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
        <div className="container">
          <div className="footer-grid">
            <div className="footer-col-brand">
              <div className="footer-brand-lockup">
                <SkBrandLogo
                  size={28}
                  monogram={config.logo_text}
                  brandName={brandName}
                  logoUrl={config.logo_url}
                  primaryColor={config.primary_color}
                  accentColor={config.accent_color}
                />
              </div>
              {config.short_description.trim() ? (
                <p className="footer-description">
                  {config.short_description}
                </p>
              ) : null}
              {validSocialEntries.length > 0 ? (
                <div
                  className="footer-store-socials"
                  aria-label="Official store social links"
                >
                  {validSocialEntries.map(([platform, url]) => (
                    <a
                      key={platform}
                      href={url.trim()}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="footer-social-link"
                    >
                      <StoreSocialIcon platform={platform} />
                      <span>{formatSocialPlatformLabel(platform)}</span>
                    </a>
                  ))}
                </div>
              ) : null}
            </div>

            <div className="footer-col">
              <h2 className="footer-heading">Quick Links</h2>
              <ul className="footer-link-list">
                <li>
                  <Link to="/" className="footer-link">
                    Home
                  </Link>
                </li>
                <li>
                  <Link to="/shop" className="footer-link">
                    Shop
                  </Link>
                </li>
                <li>
                  <Link to="/about" className="footer-link">
                    About Us
                  </Link>
                </li>
                <li>
                  <Link to="/contact" className="footer-link">
                    Contact Us
                  </Link>
                </li>
              </ul>
            </div>

            <div className="footer-col">
              <h2 className="footer-heading">Policies</h2>
              <ul className="footer-link-list">
                <li>
                  <Link to="/policies/privacy" className="footer-link">
                    Privacy Policy
                  </Link>
                </li>
                <li>
                  <Link to="/policies/terms" className="footer-link">
                    Terms of Service
                  </Link>
                </li>
                <li>
                  <Link to="/policies/shipping" className="footer-link">
                    Shipping Policy
                  </Link>
                </li>
                <li>
                  <Link to="/policies/refund" className="footer-link">
                    Refund Policy
                  </Link>
                </li>
              </ul>
            </div>

            <div className="footer-col">
              <h2 className="footer-heading">Support</h2>
              <div className="footer-support-list">
                {supportEmail ? (
                  <a href={`mailto:${supportEmail}`} className="footer-link">
                    {supportEmail}
                  </a>
                ) : null}
                {telHref ? (
                  <a href={telHref} className="footer-link">
                    {config.support_phone}
                  </a>
                ) : null}
                {waHref ? (
                  <a
                    href={waHref}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="footer-link"
                  >
                    WhatsApp Support
                  </a>
                ) : null}
                {!config.is_online_only && config.physical_address.trim() ? (
                  <p className="footer-support-text">
                    {config.physical_address}
                  </p>
                ) : null}
                {!config.is_online_only && config.operating_hours.trim() ? (
                  <p className="footer-support-text">
                    {config.operating_hours}
                  </p>
                ) : null}
              </div>

              {config.show_payment_icons && paymentMethods.length > 0 ? (
                <div
                  className="footer-payment-pills"
                  aria-label="Supported payment methods"
                >
                  {paymentMethods.map((method) => (
                    <span key={method} className="footer-payment-pill">
                      {method}
                    </span>
                  ))}
                </div>
              ) : null}
            </div>
          </div>

          <div className="footer-inner footer-bottom">
            <div className="footer-bottom-meta">
              {config.footer_note.trim() ? (
                <span className="footer-brand-note">{config.footer_note}</span>
              ) : null}
              <span className="footer-copyright">
                &copy; {new Date().getFullYear()}{" "}
                {config.footer_copyright_name.trim() || brandName}
              </span>
            </div>

            {config.show_author_credit ? (
              <div className="footer-attribution">
                <span className="footer-credit">
                  Powered by{" "}
                  <a
                    href={validAuthorUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="footer-credit-link"
                  >
                    {config.author_name.trim() || "ShreyashK"}
                  </a>
                </span>
                <div className="footer-social-links">
                  {validLinkedInUrl ? (
                    <a
                      href={validLinkedInUrl}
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
                  ) : null}
                  {validCode360Url ? (
                    <a
                      href={validCode360Url}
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
                  ) : null}
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </footer>
    </div>
  );
}
