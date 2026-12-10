import { Link, NavLink, useParams } from "react-router";
import { useSiteConfig } from "../hooks/useSiteConfig";
import { DEFAULT_SITE_CONFIG } from "../lib/defaultSiteConfig";
import { sanitizePlainTextParagraphs } from "../lib/sanitize";
import type { PolicySlug } from "../types/api";

const POLICY_META: Record<
  PolicySlug,
  { title: string; navLabel: string; summary: string }
> = {
  privacy: {
    title: "Privacy Policy",
    navLabel: "Privacy",
    summary: "How we collect, use, and protect your personal information.",
  },
  terms: {
    title: "Terms of Service",
    navLabel: "Terms",
    summary: "Terms governing purchases, pricing, and use of this storefront.",
  },
  shipping: {
    title: "Shipping Policy",
    navLabel: "Shipping",
    summary: "Order processing, dispatch timelines, and delivery guidelines.",
  },
  refund: {
    title: "Refund & Return Policy",
    navLabel: "Refunds",
    summary: "Eligibility, return windows, and refund processing timelines.",
  },
};

function isPolicySlug(value: string | undefined): value is PolicySlug {
  return (
    value === "privacy" ||
    value === "terms" ||
    value === "shipping" ||
    value === "refund"
  );
}

export function PolicyPage() {
  const { slug } = useParams<{ slug: string }>();
  const { config } = useSiteConfig();
  const brandName = config.brand_name.trim() || "SK";

  if (!isPolicySlug(slug)) {
    return (
      <div className="container">
        <div className="state-panel">
          <h1 className="section-title" style={{ marginBottom: "0.5rem" }}>
            Policy Not Found
          </h1>
          <p style={{ color: "var(--text-secondary)", marginBottom: "1.25rem" }}>
            The requested policy document could not be found. Choose a policy
            below to view it.
          </p>
          <div className="hero-actions" style={{ justifyContent: "center" }}>
            {(Object.keys(POLICY_META) as PolicySlug[]).map((policyKey) => (
              <Link
                key={policyKey}
                to={`/policies/${policyKey}`}
                className="btn btn-outline btn-sm"
              >
                {POLICY_META[policyKey].title}
              </Link>
            ))}
          </div>
        </div>
      </div>
    );
  }

  const meta = POLICY_META[slug];
  const rawBody =
    config.policies?.[slug]?.trim() || DEFAULT_SITE_CONFIG.policies[slug];
  const paragraphs = sanitizePlainTextParagraphs(rawBody);

  return (
    <div className="container">
      <div className="policy-layout">
        <nav className="policy-nav" aria-label="Store policies">
          {(Object.keys(POLICY_META) as PolicySlug[]).map((policyKey) => (
            <NavLink
              key={policyKey}
              to={`/policies/${policyKey}`}
              className="policy-nav-link"
            >
              {POLICY_META[policyKey].title}
            </NavLink>
          ))}
        </nav>

        <article className="surface-card">
          <div className="policy-meta">
            <span>{brandName} Store Policy</span>
            {config.shipping_notice.trim() && slug === "shipping" ? (
              <span>&bull; {config.shipping_notice}</span>
            ) : null}
          </div>
          <h1 className="hero-title" style={{ fontSize: "clamp(1.6rem, 2.8vw, 2.15rem)" }}>
            {meta.title}
          </h1>
          <p style={{ color: "var(--text-secondary)", marginTop: 0 }}>
            {meta.summary}
          </p>

          <div
            className="alert alert-info"
            role="note"
            style={{ marginBottom: "1.5rem" }}
          >
            <strong>Starter Template Notice:</strong> Starter policy templates
            are provided for business review and should be customized to match
            your legal, tax, and fulfillment requirements.
          </div>

          <div className="policy-body">
            {paragraphs.map((paragraph, index) => (
              <p key={index}>{paragraph}</p>
            ))}
          </div>

          <div
            style={{
              marginTop: "1.75rem",
              paddingTop: "1rem",
              borderTop: "1px solid var(--border-subtle)",
            }}
          >
            <Link to="/contact" className="text-link">
              Questions about this policy? Contact our support team &rarr;
            </Link>
          </div>
        </article>
      </div>
    </div>
  );
}
