import { useEffect, useId, useRef } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { OrderStatusBadge } from "../components/OrderStatusBadge";
import { useOrderDetail } from "../hooks/useOrders";
import { extractApiError } from "../lib/api";
import { formatINR, multiplyDecimalString } from "../types/api";

export function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const isConfirmed = searchParams.get("confirmed") === "1";

  const orderQuery = useOrderDetail(id);
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const dialogTitleId = useId();

  const order = orderQuery.data;
  const shouldOpenModal = Boolean(isConfirmed && order);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || !shouldOpenModal) {
      return;
    }
    if (!dialog.open) {
      if (typeof dialog.showModal === "function") {
        try {
          dialog.showModal();
        } catch {
          dialog.setAttribute("open", "");
        }
      } else {
        dialog.setAttribute("open", "");
      }
    }
  }, [shouldOpenModal]);

  const handleCloseModal = () => {
    const dialog = dialogRef.current;
    if (dialog) {
      if (typeof dialog.close === "function" && dialog.open) {
        try {
          dialog.close();
        } catch {
          dialog.removeAttribute("open");
        }
      } else {
        dialog.removeAttribute("open");
      }
    }
    if (isConfirmed) {
      setSearchParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          next.delete("confirmed");
          return next;
        },
        { replace: true }
      );
    }
  };

  if (orderQuery.isLoading) {
    return (
      <div className="container">
        <div className="state-panel" role="status" aria-live="polite">
          Loading order details...
        </div>
      </div>
    );
  }

  if (orderQuery.isError) {
    return (
      <div className="container">
        <div className="state-panel" role="alert">
          <p style={{ marginTop: 0 }}>
            {
              extractApiError(
                orderQuery.error,
                "Unable to load order details."
              ).message
            }
          </p>
          <div
            style={{
              display: "flex",
              gap: "0.75rem",
              justifyContent: "center",
              flexWrap: "wrap",
            }}
          >
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => void orderQuery.refetch()}
            >
              Retry
            </button>
            <Link to="/orders" className="btn btn-primary btn-sm">
              Back to Orders
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!order) {
    return (
      <div className="container">
        <div className="state-panel">
          <h1 style={{ marginTop: 0, fontSize: "1.4rem" }}>Order not found</h1>
          <Link to="/orders" className="btn btn-primary btn-sm">
            Back to Orders
          </Link>
        </div>
      </div>
    );
  }

  const addr = order.shipping_address;

  return (
    <div className="container">
      <div className="section-header">
        <div>
          <h1 className="section-title" style={{ fontSize: "1.875rem" }}>
            Order #{order.order_number}
          </h1>
          <p
            style={{
              margin: "0.25rem 0 0",
              color: "var(--text-muted)",
              fontSize: "0.9rem",
            }}
          >
            Placed on {new Date(order.created_at).toLocaleString("en-IN")}
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          <OrderStatusBadge status={order.status} />
          <Link to="/orders" className="text-link">
            &larr; All Orders
          </Link>
        </div>
      </div>

      {order.status === "PENDING" ? (
        <div
          className="alert alert-warning"
          role="status"
          aria-live="polite"
          style={{ marginBottom: "1.25rem" }}
        >
          Payment verification in progress. Checking status automatically every
          3 seconds until payment confirmation completes.
        </div>
      ) : null}

      {order.status === "PAID" ? (
        <div
          className="alert alert-success"
          role="status"
          style={{ marginBottom: "1.25rem" }}
        >
          Payment confirmed! Your order is marked as PAID and queued for
          dispatch.
        </div>
      ) : null}

      <div className="order-detail-grid">
        <section className="surface-card" aria-label="Order line items">
          <h2 style={{ marginTop: 0, fontSize: "1.2rem" }}>
            Items ({order.items.length})
          </h2>

          <div>
            {order.items.map((item) => {
              const lineTotal = multiplyDecimalString(
                item.unit_price_snapshot,
                item.quantity
              );
              return (
                <div key={item.id} className="order-item-row">
                  <div>
                    <div style={{ fontWeight: 600 }}>{item.title_snapshot}</div>
                    <div
                      style={{
                        fontSize: "0.85rem",
                        color: "var(--text-secondary)",
                      }}
                    >
                      SKU: {item.sku_snapshot} &bull; Qty: {item.quantity}{" "}
                      &bull; {formatINR(item.unit_price_snapshot)} each
                    </div>
                  </div>
                  <strong>{formatINR(lineTotal)}</strong>
                </div>
              );
            })}
          </div>
        </section>

        <aside
          style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}
        >
          <section className="surface-card" aria-label="Order totals">
            <h2 style={{ marginTop: 0, fontSize: "1.2rem" }}>Payment Summary</h2>

            <div className="summary-row">
              <span>Subtotal</span>
              <span>{formatINR(order.subtotal_amount)}</span>
            </div>

            {order.coupon_code || Number.parseFloat(order.discount_amount) > 0 ? (
              <div
                className="summary-row"
                style={{ color: "var(--success-text)" }}
              >
                <span>
                  Discount{order.coupon_code ? ` (${order.coupon_code})` : ""}
                </span>
                <span>&minus;{formatINR(order.discount_amount)}</span>
              </div>
            ) : null}

            <div className="summary-row total">
              <span>Total ({order.currency})</span>
              <span>{formatINR(order.total_amount)}</span>
            </div>

            {order.payment_status ? (
              <p
                style={{
                  margin: "0.75rem 0 0",
                  fontSize: "0.85rem",
                  color: "var(--text-muted)",
                }}
              >
                Gateway Status: <strong>{order.payment_status}</strong>
              </p>
            ) : null}
          </section>

          <section className="surface-card" aria-label="Shipping summary">
            <h2 style={{ marginTop: 0, fontSize: "1.2rem" }}>
              Shipping Summary
            </h2>
            <address
              style={{
                fontStyle: "normal",
                color: "var(--text-secondary)",
                lineHeight: 1.6,
              }}
            >
              <strong style={{ color: "var(--text-primary)" }}>
                {addr.full_name}
              </strong>
              <br />
              {addr.line1}
              {addr.line2 ? (
                <>
                  <br />
                  {addr.line2}
                </>
              ) : null}
              <br />
              {addr.city}, {addr.state} {addr.postal_code}
              <br />
              {addr.country}
              <br />
              Phone: {addr.phone}
            </address>
          </section>
        </aside>
      </div>

      <dialog
        ref={dialogRef}
        aria-labelledby={dialogTitleId}
        onCancel={(event) => {
          event.preventDefault();
          handleCloseModal();
        }}
      >
        <h2 id={dialogTitleId} style={{ marginTop: 0, fontSize: "1.35rem" }}>
          {order.status === "PAID"
            ? "Order Confirmed"
            : "Order Placed — Confirming Payment"}
        </h2>
        <p style={{ color: "var(--text-secondary)" }}>
          Order <strong>#{order.order_number}</strong> for{" "}
          <strong>{formatINR(order.total_amount)}</strong> has been recorded.
          {order.status === "PENDING"
            ? " We are verifying your payment confirmation automatically."
            : " Your receipt and order summary are ready below."}
        </p>
        <div className="dialog-actions">
          <Link to="/shop" className="btn btn-outline btn-sm">
            Continue Shopping
          </Link>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={handleCloseModal}
          >
            View Order Receipt
          </button>
        </div>
      </dialog>
    </div>
  );
}
