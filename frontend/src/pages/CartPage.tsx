import { useEffect, useId, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { ResponsiveImage } from "../components/ResponsiveImage";
import {
  useCart,
  useRemoveCartItem,
  useUpdateCartItem,
  useValidateCoupon,
} from "../hooks/useCart";
import { extractApiError } from "../lib/api";
import { useImeSafeEnter } from "../lib/ime";
import { useAuthStore } from "../stores/authStore";
import {
  getGuestCartItemLineTotal,
  getGuestCartSubtotal,
  useGuestCartStore,
} from "../stores/guestCartStore";
import { formatINR, type CouponPreviewDTO } from "../types/api";

interface UnifiedCartRow {
  key: string;
  serverItemId?: string;
  variantId: string;
  productTitle: string;
  productSlug: string;
  primaryImageUrl: string;
  sku: string;
  size: string;
  color: string;
  unitPrice: string;
  availableStock: number;
  quantity: number;
  lineTotal: string;
}

export function CartPage() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const isAuthenticated = Boolean(accessToken);

  const serverCartQuery = useCart();
  const updateServerItem = useUpdateCartItem();
  const removeServerItem = useRemoveCartItem();
  const validateCouponMutation = useValidateCoupon();

  const guestItems = useGuestCartStore((state) => state.items);
  const updateGuestQty = useGuestCartStore((state) => state.updateQuantity);
  const removeGuestItem = useGuestCartStore((state) => state.removeItem);

  const [couponCodeInput, setCouponCodeInput] = useState("");
  const [couponPreview, setCouponPreview] = useState<CouponPreviewDTO | null>(
    null
  );
  const [couponMessage, setCouponMessage] = useState<string | null>(null);
  const [cartMutationError, setCartMutationError] = useState<string | null>(
    null
  );

  const couponInputId = useId();
  const couponHintId = useId();

  const rows: UnifiedCartRow[] = isAuthenticated
    ? (serverCartQuery.data?.items ?? []).map((item) => ({
        key: item.id,
        serverItemId: item.id,
        variantId: item.variant_id,
        productTitle: item.product_title,
        productSlug: item.product_slug,
        primaryImageUrl: item.primary_image_url,
        sku: item.sku,
        size: item.size,
        color: item.color,
        unitPrice: item.unit_price,
        availableStock: item.available_stock,
        quantity: item.quantity,
        lineTotal: item.line_total,
      }))
    : guestItems.map((item) => ({
        key: item.variant_id,
        variantId: item.variant_id,
        productTitle: item.product_title,
        productSlug: item.product_slug,
        primaryImageUrl: item.primary_image_url,
        sku: item.sku,
        size: item.size,
        color: item.color,
        unitPrice: item.unit_price,
        availableStock: item.available_stock,
        quantity: item.quantity,
        lineTotal: getGuestCartItemLineTotal(item),
      }));

  const subtotalAmount = isAuthenticated
    ? (serverCartQuery.data?.subtotal_amount ?? "0.00")
    : getGuestCartSubtotal(guestItems);

  useEffect(() => {
    // Clear read-only coupon preview whenever cart subtotal changes so totals stay accurate
    setCouponPreview(null);
  }, [subtotalAmount]);

  const handleChangeQuantity = async (row: UnifiedCartRow, nextQty: number) => {
    if (nextQty < 1) return;
    setCartMutationError(null);
    if (isAuthenticated && row.serverItemId) {
      try {
        await updateServerItem.mutateAsync({
          itemId: row.serverItemId,
          quantity: nextQty,
        });
      } catch (err) {
        setCartMutationError(
          extractApiError(err, "Failed to update item quantity.").message
        );
      }
    } else {
      updateGuestQty(row.variantId, nextQty);
    }
  };

  const handleRemoveRow = async (row: UnifiedCartRow) => {
    setCartMutationError(null);
    if (isAuthenticated && row.serverItemId) {
      try {
        await removeServerItem.mutateAsync(row.serverItemId);
      } catch (err) {
        setCartMutationError(
          extractApiError(err, "Failed to remove item from cart.").message
        );
      }
    } else {
      removeGuestItem(row.variantId);
    }
  };

  const applyCouponPreview = async () => {
    const normalizedCode = couponCodeInput.trim().toUpperCase();
    if (!normalizedCode) return;

    setCouponMessage(null);
    setCouponPreview(null);

    if (!isAuthenticated) {
      setCouponMessage(
        "Coupons validate at signed-in checkout. Sign in to preview your discount."
      );
      return;
    }

    try {
      const preview = await validateCouponMutation.mutateAsync({
        code: normalizedCode,
      });
      setCouponPreview(preview);
    } catch (err) {
      setCouponMessage(
        extractApiError(err, "Coupon code is invalid or expired.").message
      );
    }
  };

  const handleCouponSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await applyCouponPreview();
  };

  const couponImeHandlers = useImeSafeEnter<HTMLInputElement>((event) => {
    event.preventDefault();
    void applyCouponPreview();
  });

  if (isAuthenticated && serverCartQuery.isLoading) {
    return (
      <div className="container">
        <div className="state-panel" role="status" aria-live="polite">
          Loading your cart...
        </div>
      </div>
    );
  }

  if (isAuthenticated && serverCartQuery.isError) {
    return (
      <div className="container">
        <div className="state-panel" role="alert">
          <p style={{ marginTop: 0 }}>
            {
              extractApiError(
                serverCartQuery.error,
                "Unable to load your shopping cart."
              ).message
            }
          </p>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={() => void serverCartQuery.refetch()}
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (rows.length === 0) {
    return (
      <div className="container">
        <h1 className="section-title" style={{ fontSize: "1.875rem", marginBottom: "1.25rem" }}>
          Shopping Cart
        </h1>
        <div className="state-panel">
          <h2 style={{ marginTop: 0, fontSize: "1.25rem" }}>Your cart is empty</h2>
          <p style={{ color: "var(--text-secondary)" }}>
            Browse our catalog to add apparel, footwear, and daily essentials.
          </p>
          <Link to="/shop" className="btn btn-primary">
            Continue Shopping
          </Link>
        </div>
      </div>
    );
  }

  const estimatedTotal = couponPreview
    ? couponPreview.total_after_discount
    : subtotalAmount;

  const isMutatingCart =
    updateServerItem.isPending || removeServerItem.isPending;

  return (
    <div className="container">
      <div className="section-header">
        <h1 className="section-title" style={{ fontSize: "1.875rem" }}>
          Shopping Cart
        </h1>
        <Link to="/shop" className="text-link">
          &larr; Continue shopping
        </Link>
      </div>

      {!isAuthenticated ? (
        <div className="alert alert-info" style={{ marginBottom: "1.25rem" }}>
          Shopping as guest. Your items are saved on this device and will
          automatically merge into your account when you{" "}
          <Link to="/login?next=%2Fcart" className="text-link">
            sign in
          </Link>
          .
        </div>
      ) : null}

      {cartMutationError ? (
        <div
          className="alert alert-error"
          role="alert"
          style={{ marginBottom: "1.25rem" }}
        >
          {cartMutationError}
        </div>
      ) : null}

      <div className="cart-layout">
        <section className="cart-list" aria-label="Cart items">
          {rows.map((row) => {
            const canDecrement = row.quantity > 1 && !isMutatingCart;
            const canIncrement =
              row.availableStock > 0 &&
              row.quantity < row.availableStock &&
              !isMutatingCart;

            return (
              <article key={row.key} className="cart-item">
                <Link to={`/product/${row.productSlug}`} className="cart-item-thumb">
                  <ResponsiveImage
                    src={row.primaryImageUrl}
                    alt={row.productTitle}
                    width={96}
                    height={96}
                    priority={false}
                  />
                </Link>

                <div>
                  <h2 style={{ margin: "0 0 0.25rem", fontSize: "1.05rem" }}>
                    <Link to={`/product/${row.productSlug}`}>
                      {row.productTitle}
                    </Link>
                  </h2>
                  <p
                    style={{
                      margin: "0 0 0.35rem",
                      fontSize: "0.85rem",
                      color: "var(--text-secondary)",
                    }}
                  >
                    Size: {row.size} &bull; Color: {row.color} &bull; SKU: {row.sku}
                  </p>
                  <p style={{ margin: 0, fontWeight: 600, fontSize: "0.95rem" }}>
                    {formatINR(row.unitPrice)} each
                    {row.availableStock <= 0 ? (
                      <span
                        className="badge badge-out-stock"
                        style={{ marginLeft: "0.5rem" }}
                      >
                        Out of Stock
                      </span>
                    ) : null}
                  </p>
                </div>

                <div
                  className="cart-item-actions"
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "flex-end",
                    gap: "0.6rem",
                  }}
                >
                  <div style={{ fontWeight: 700, fontSize: "1.05rem" }}>
                    {formatINR(row.lineTotal)}
                  </div>

                  <div className="qty-controls">
                    <button
                      type="button"
                      className="qty-btn"
                      aria-label={`Decrease quantity of ${row.productTitle}`}
                      disabled={!canDecrement}
                      onClick={() =>
                        void handleChangeQuantity(row, row.quantity - 1)
                      }
                    >
                      &minus;
                    </button>
                    <span
                      aria-live="polite"
                      style={{
                        minWidth: "28px",
                        textAlign: "center",
                        fontWeight: 700,
                      }}
                    >
                      {row.quantity}
                    </span>
                    <button
                      type="button"
                      className="qty-btn"
                      aria-label={`Increase quantity of ${row.productTitle}`}
                      disabled={!canIncrement}
                      onClick={() =>
                        void handleChangeQuantity(row, row.quantity + 1)
                      }
                    >
                      +
                    </button>
                  </div>

                  <button
                    type="button"
                    className="btn btn-danger-ghost btn-sm"
                    style={{ minHeight: "34px", padding: "0.25rem 0.65rem" }}
                    disabled={isMutatingCart}
                    onClick={() => void handleRemoveRow(row)}
                  >
                    Remove
                  </button>
                </div>
              </article>
            );
          })}
        </section>

        <aside className="cart-summary-card" aria-label="Order summary">
          <h2 style={{ marginTop: 0, fontSize: "1.25rem" }}>Order Summary</h2>

          <form
            onSubmit={(e) => void handleCouponSubmit(e)}
            style={{ marginBottom: "1.25rem" }}
          >
            <div className="field-group">
              <label htmlFor={couponInputId} className="field-label">
                Coupon Code Preview
              </label>
              <p id={couponHintId} className="field-hint">
                {isAuthenticated
                  ? "Read-only discount preview (final check runs at checkout)."
                  : "Coupons validate at signed-in checkout."}
              </p>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <input
                  id={couponInputId}
                  type="text"
                  className="field-input"
                  aria-describedby={couponHintId}
                  spellCheck={false}
                  autoComplete="off"
                  enterKeyHint="done"
                  placeholder="WELCOME10"
                  value={couponCodeInput}
                  onChange={(e) => setCouponCodeInput(e.target.value)}
                  onCompositionEnd={couponImeHandlers.onCompositionEnd}
                  onKeyDown={couponImeHandlers.onKeyDown}
                />
                <button
                  type="submit"
                  className="btn btn-outline btn-sm"
                  style={{ minHeight: "44px" }}
                  disabled={
                    !couponCodeInput.trim() || validateCouponMutation.isPending
                  }
                >
                  {validateCouponMutation.isPending ? "Checking..." : "Preview"}
                </button>
              </div>
            </div>
          </form>

          {couponPreview ? (
            <div
              className="alert alert-success"
              role="status"
              style={{ marginBottom: "1rem" }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <span>
                  Coupon <strong>{couponPreview.code}</strong> applied (
                  {couponPreview.discount_type === "PERCENT"
                    ? `${couponPreview.discount_value}% off`
                    : `${formatINR(couponPreview.discount_value)} off`}
                  )
                </span>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  style={{ minHeight: "30px", padding: "0.15rem 0.5rem" }}
                  onClick={() => {
                    setCouponPreview(null);
                    setCouponCodeInput("");
                  }}
                >
                  Clear
                </button>
              </div>
            </div>
          ) : null}

          {couponMessage ? (
            <div
              className="alert alert-error"
              role="alert"
              style={{ marginBottom: "1rem" }}
            >
              {couponMessage}
            </div>
          ) : null}

          <div className="summary-row">
            <span>Subtotal</span>
            <span>{formatINR(subtotalAmount)}</span>
          </div>

          {couponPreview ? (
            <div className="summary-row" style={{ color: "var(--success-text)" }}>
              <span>Discount Preview ({couponPreview.code})</span>
              <span>&minus;{formatINR(couponPreview.discount_amount)}</span>
            </div>
          ) : null}

          <div className="summary-row total">
            <span>Estimated Total</span>
            <span>{formatINR(estimatedTotal)}</span>
          </div>

          <div style={{ marginTop: "1.25rem" }}>
            <Link
              to={
                isAuthenticated
                  ? couponPreview
                    ? `/checkout?coupon=${encodeURIComponent(couponPreview.code)}`
                    : "/checkout"
                  : "/login?next=%2Fcheckout"
              }
              state={
                isAuthenticated && couponPreview
                  ? { couponPreview }
                  : undefined
              }
              className="btn btn-primary"
              style={{ width: "100%" }}
            >
              Proceed to Checkout
            </Link>
          </div>
        </aside>
      </div>
    </div>
  );
}
