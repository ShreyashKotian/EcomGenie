import { Link } from "react-router";
import { useOrders } from "../hooks/useOrders";
import { extractApiError } from "../lib/api";
import { formatINR } from "../types/api";

export function OrdersPage() {
  const ordersQuery = useOrders(1);

  if (ordersQuery.isLoading) {
    return (
      <div className="container">
        <div className="state-panel" role="status" aria-live="polite">
          Loading your orders...
        </div>
      </div>
    );
  }

  if (ordersQuery.isError) {
    return (
      <div className="container">
        <div className="state-panel" role="alert">
          <p style={{ marginTop: 0 }}>
            {extractApiError(ordersQuery.error, "Unable to load your orders.").message}
          </p>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={() => void ordersQuery.refetch()}
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  const orders = ordersQuery.data?.results ?? [];

  return (
    <div className="container">
      <div className="section-header">
        <h1 className="section-title" style={{ fontSize: "1.875rem" }}>
          Your Orders
        </h1>
        <Link to="/shop" className="text-link">
          Shop Catalog &rarr;
        </Link>
      </div>

      {orders.length === 0 ? (
        <div className="state-panel">
          <h2 style={{ marginTop: 0, fontSize: "1.25rem" }}>No orders placed yet</h2>
          <p style={{ color: "var(--text-secondary)" }}>
            Once you complete a checkout, your order status and receipts will appear here.
          </p>
          <Link to="/shop" className="btn btn-primary btn-sm">
            Start Shopping
          </Link>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {orders.map((order) => (
            <article key={order.id} className="surface-card">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: "0.75rem",
                }}
              >
                <div>
                  <strong>Order #{order.order_number}</strong>
                  <p style={{ margin: "0.2rem 0 0", fontSize: "0.85rem", color: "var(--text-muted)" }}>
                    Placed {new Date(order.created_at).toLocaleDateString("en-IN")}
                  </p>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
                  <span className="badge badge-in-stock">{order.status}</span>
                  <strong>{formatINR(order.total_amount)}</strong>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
