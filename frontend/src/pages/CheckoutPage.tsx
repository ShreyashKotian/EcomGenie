import { Link } from "react-router";
import { useCart } from "../hooks/useCart";
import { extractApiError } from "../lib/api";
import { formatINR } from "../types/api";

export function CheckoutPage() {
  const cartQuery = useCart();

  if (cartQuery.isLoading) {
    return (
      <div className="container">
        <div className="state-panel" role="status" aria-live="polite">
          Preparing your checkout summary...
        </div>
      </div>
    );
  }

  if (cartQuery.isError) {
    return (
      <div className="container">
        <div className="state-panel" role="alert">
          <p style={{ marginTop: 0 }}>
            {extractApiError(cartQuery.error, "Unable to load checkout summary.").message}
          </p>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={() => void cartQuery.refetch()}
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  const items = cartQuery.data?.items ?? [];

  if (items.length === 0) {
    return (
      <div className="container">
        <h1 className="section-title" style={{ fontSize: "1.875rem", marginBottom: "1.25rem" }}>
          Checkout
        </h1>
        <div className="state-panel">
          <p style={{ marginTop: 0 }}>Your cart has no items ready for checkout.</p>
          <Link to="/shop" className="btn btn-primary btn-sm">
            Return to Shop
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container">
      <div className="section-header">
        <h1 className="section-title" style={{ fontSize: "1.875rem" }}>
          Checkout
        </h1>
        <Link to="/cart" className="text-link">
          &larr; Edit Cart
        </Link>
      </div>

      <div className="surface-card">
        <h2 style={{ marginTop: 0, fontSize: "1.2rem" }}>
          Verified Cart Summary ({items.length} line item{items.length === 1 ? "" : "s"})
        </h2>
        <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
          {items.map((item) => (
            <div key={item.id} className="summary-row">
              <span>
                {item.product_title} ({item.size} / {item.color}) &times; {item.quantity}
              </span>
              <strong>{formatINR(item.line_total)}</strong>
            </div>
          ))}
        </div>
        <div className="summary-row total">
          <span>Subtotal</span>
          <span>{formatINR(cartQuery.data?.subtotal_amount ?? "0.00")}</span>
        </div>
        <p style={{ margin: "1rem 0 0", color: "var(--text-secondary)", fontSize: "0.9rem" }}>
          Atomic stock reservation and Razorpay/Stripe payment integration are enabled in Milestone 4.
        </p>
      </div>
    </div>
  );
}

export default CheckoutPage;
