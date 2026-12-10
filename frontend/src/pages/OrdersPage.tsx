import { Link, useSearchParams } from "react-router";
import { OrderStatusBadge } from "../components/OrderStatusBadge";
import { useOrders } from "../hooks/useOrders";
import { extractApiError } from "../lib/api";
import { formatINR } from "../types/api";

const PAGE_SIZE = 20;

export function OrdersPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const rawPage = Number.parseInt(searchParams.get("page") ?? "1", 10);
  const currentPage = Number.isFinite(rawPage) && rawPage >= 1 ? rawPage : 1;

  const ordersQuery = useOrders(currentPage);

  const goToPage = (nextPage: number) => {
    const safeNext = Math.max(1, nextPage);
    setSearchParams(
      safeNext > 1 ? { page: String(safeNext) } : {},
      { replace: false }
    );
  };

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
            {
              extractApiError(
                ordersQuery.error,
                "Unable to load your orders."
              ).message
            }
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
  const totalCount = ordersQuery.data?.count ?? 0;
  const totalPages = Math.max(1, Math.ceil(totalCount / PAGE_SIZE));
  const hasPrevious = Boolean(ordersQuery.data?.previous) || currentPage > 1;
  const hasNext = Boolean(ordersQuery.data?.next);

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
          <h2 style={{ marginTop: 0, fontSize: "1.25rem" }}>
            No orders placed yet
          </h2>
          <p style={{ color: "var(--text-secondary)" }}>
            Once you complete a checkout, your order status and receipts will
            appear here.
          </p>
          <Link to="/shop" className="btn btn-primary btn-sm">
            Start Shopping
          </Link>
        </div>
      ) : (
        <>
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
                    <Link
                      to={`/orders/${order.id}`}
                      className="text-link"
                      style={{ fontSize: "1.05rem" }}
                    >
                      Order #{order.order_number}
                    </Link>
                    <p
                      style={{
                        margin: "0.2rem 0 0",
                        fontSize: "0.85rem",
                        color: "var(--text-muted)",
                      }}
                    >
                      Placed{" "}
                      {new Date(order.created_at).toLocaleDateString("en-IN")}
                    </p>
                  </div>

                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: "1rem",
                      flexWrap: "wrap",
                    }}
                  >
                    <OrderStatusBadge status={order.status} />
                    <strong>{formatINR(order.total_amount)}</strong>
                    <Link
                      to={`/orders/${order.id}`}
                      className="btn btn-outline btn-sm"
                    >
                      View Details
                    </Link>
                  </div>
                </div>
              </article>
            ))}
          </div>

          {hasPrevious || hasNext ? (
            <nav className="pagination-bar" aria-label="Orders pagination">
              <button
                type="button"
                className="btn btn-outline btn-sm"
                disabled={!hasPrevious}
                onClick={() => goToPage(currentPage - 1)}
              >
                Previous
              </button>
              <span
                style={{ fontSize: "0.9rem", color: "var(--text-secondary)" }}
              >
                Page {currentPage} of {totalPages}
              </span>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                disabled={!hasNext}
                onClick={() => goToPage(currentPage + 1)}
              >
                Next
              </button>
            </nav>
          ) : null}
        </>
      )}
    </div>
  );
}
