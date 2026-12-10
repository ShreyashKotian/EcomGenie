import { useQueryClient } from "@tanstack/react-query";
import {
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router";
import { SkBrandLogo } from "../components/SkBrandLogo";
import { CART_QUERY_KEY, useCart, useValidateCoupon } from "../hooks/useCart";
import { useCheckout } from "../hooks/useCheckout";
import { ORDERS_QUERY_KEY, orderDetailQueryKey } from "../hooks/useOrders";
import { useSiteConfig } from "../hooks/useSiteConfig";
import { extractApiError } from "../lib/api";
import { useImeSafeEnter } from "../lib/ime";
import { loadRazorpayScript } from "../lib/razorpay";
import { useAuthStore } from "../stores/authStore";
import {
  formatINR,
  type CouponPreviewDTO,
  type OrderDetailDTO,
  type ShippingAddressDTO,
} from "../types/api";

interface CheckoutLocationState {
  couponPreview?: CouponPreviewDTO;
}

function generateIdempotencyUuid(): string {
  if (
    typeof globalThis.crypto !== "undefined" &&
    typeof globalThis.crypto.randomUUID === "function"
  ) {
    return globalThis.crypto.randomUUID();
  }
  return `idem-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
}

export function CheckoutPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const user = useAuthStore((state) => state.user);
  const { config } = useSiteConfig();
  const brandName = config.brand_name.trim() || "SK";
  const cartQuery = useCart();
  const validateCouponMutation = useValidateCoupon();
  const checkoutMutation = useCheckout();

  const locationState = (location.state as CheckoutLocationState | null) ?? null;
  const initialCouponParam = (searchParams.get("coupon") ?? "").trim().toUpperCase();
  const initialStatePreview = locationState?.couponPreview ?? null;

  const [shipping, setShipping] = useState<ShippingAddressDTO>(() => ({
    full_name: "",
    line1: "",
    line2: "",
    city: "",
    state: "",
    postal_code: "",
    country: "India",
    phone: user?.phone ?? "",
  }));

  const [couponInput, setCouponInput] = useState<string>(
    () => initialStatePreview?.code ?? initialCouponParam
  );
  const [couponPreview, setCouponPreview] = useState<CouponPreviewDTO | null>(
    () => initialStatePreview
  );
  const [couponError, setCouponError] = useState<string | null>(null);

  const [checkoutError, setCheckoutError] = useState<string | null>(null);
  const [conflictError, setConflictError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});
  const [isLaunchingGateway, setIsLaunchingGateway] = useState(false);
  const [activeOrder, setActiveOrder] = useState<OrderDetailDTO | null>(null);

  const isSubmittingRef = useRef(false);
  const idempotencyRef = useRef<{ fingerprint: string; key: string } | null>(
    null
  );
  const autoValidatedCouponRef = useRef(false);

  const fullNameId = useId();
  const line1Id = useId();
  const line1HintId = useId();
  const line2Id = useId();
  const cityId = useId();
  const stateId = useId();
  const postalCodeId = useId();
  const postalCodeHintId = useId();
  const countryId = useId();
  const phoneId = useId();
  const phoneHintId = useId();
  const couponFieldId = useId();
  const couponHintId = useId();

  const items = cartQuery.data?.items ?? [];
  const subtotalAmount = cartQuery.data?.subtotal_amount ?? "0.00";
  const appliedCouponCode = couponPreview?.code ?? "";

  useEffect(() => {
    if (
      autoValidatedCouponRef.current ||
      !initialCouponParam ||
      initialStatePreview ||
      items.length === 0
    ) {
      return;
    }
    autoValidatedCouponRef.current = true;
    void validateCouponMutation
      .mutateAsync({ code: initialCouponParam })
      .then((preview) => {
        setCouponPreview(preview);
        setCouponInput(preview.code);
        setCouponError(null);
      })
      .catch((err) => {
        setCouponPreview(null);
        setCouponError(
          extractApiError(err, "Unable to apply coupon code.").message
        );
      });
  }, [initialCouponParam, initialStatePreview, items.length, validateCouponMutation]);

  const normalizedShipping: ShippingAddressDTO = useMemo(
    () => ({
      full_name: shipping.full_name.trim(),
      line1: shipping.line1.trim(),
      line2: (shipping.line2 ?? "").trim(),
      city: shipping.city.trim(),
      state: shipping.state.trim(),
      postal_code: shipping.postal_code.trim(),
      country: shipping.country.trim(),
      phone: shipping.phone.trim(),
    }),
    [shipping]
  );

  const checkoutFingerprint = useMemo(() => {
    const cartSig = items
      .map((item) => `${item.variant_id}:${item.quantity}`)
      .join(",");
    return JSON.stringify({
      cartSig,
      subtotalAmount,
      appliedCouponCode,
      normalizedShipping,
    });
  }, [items, subtotalAmount, appliedCouponCode, normalizedShipping]);

  const getStableIdempotencyKey = (): string => {
    if (idempotencyRef.current?.fingerprint === checkoutFingerprint) {
      return idempotencyRef.current.key;
    }
    const nextKey = generateIdempotencyUuid();
    idempotencyRef.current = {
      fingerprint: checkoutFingerprint,
      key: nextKey,
    };
    return nextKey;
  };

  const updateField = (key: keyof ShippingAddressDTO, value: string) => {
    setShipping((prev) => ({ ...prev, [key]: value }));
    setFieldErrors((prev) => {
      const nestedKey = `shipping_address.${key}`;
      if (!prev[nestedKey] && !prev[key]) return prev;
      const next = { ...prev };
      delete next[nestedKey];
      delete next[key];
      return next;
    });
  };

  const getFieldError = (key: keyof ShippingAddressDTO): string[] | undefined =>
    fieldErrors[`shipping_address.${key}`] ?? fieldErrors[key];

  const handleApplyCoupon = async () => {
    const code = couponInput.trim().toUpperCase();
    if (!code) return;
    setCouponError(null);
    try {
      const preview = await validateCouponMutation.mutateAsync({ code });
      setCouponPreview(preview);
      setCouponInput(preview.code);
      setSearchParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          next.set("coupon", preview.code);
          return next;
        },
        { replace: true }
      );
    } catch (err) {
      setCouponPreview(null);
      setCouponError(
        extractApiError(err, "Coupon code is invalid or expired.").message
      );
    }
  };

  const handleCouponFormSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void handleApplyCoupon();
  };

  const handleRemoveCoupon = () => {
    setCouponPreview(null);
    setCouponInput("");
    setCouponError(null);
    setSearchParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        next.delete("coupon");
        return next;
      },
      { replace: true }
    );
  };

  const couponImeHandlers = useImeSafeEnter<HTMLInputElement>((event) => {
    event.preventDefault();
    void handleApplyCoupon();
  });

  const validateClientShipping = (): Record<string, string[]> => {
    const errors: Record<string, string[]> = {};
    const requiredLabels: Array<[keyof ShippingAddressDTO, string]> = [
      ["full_name", "Full name is required."],
      ["line1", "Address line 1 is required."],
      ["city", "City is required."],
      ["state", "State is required."],
      ["postal_code", "Postal code is required."],
      ["country", "Country is required."],
      ["phone", "Phone number is required."],
    ];
    for (const [key, msg] of requiredLabels) {
      if (!normalizedShipping[key]) {
        errors[`shipping_address.${key}`] = [msg];
      }
    }
    return errors;
  };

  const handleCheckoutSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (isSubmittingRef.current || checkoutMutation.isPending || isLaunchingGateway) {
      return;
    }

    setCheckoutError(null);
    setConflictError(null);
    setFieldErrors({});

    const clientErrors = validateClientShipping();
    if (Object.keys(clientErrors).length > 0) {
      setFieldErrors(clientErrors);
      setCheckoutError("Please complete all required shipping address fields.");
      return;
    }

    isSubmittingRef.current = true;
    const idempotencyKey = getStableIdempotencyKey();

    try {
      const response = await checkoutMutation.mutateAsync({
        idempotencyKey,
        payload: {
          shipping_address: {
            ...normalizedShipping,
            ...(normalizedShipping.line2
              ? { line2: normalizedShipping.line2 }
              : {}),
          },
          ...(appliedCouponCode ? { coupon_code: appliedCouponCode } : {}),
        },
      });

      const { order, payment_session: paymentSession } = response;
      queryClient.setQueryData(orderDetailQueryKey(order.id), order);

      if (paymentSession === null) {
        await queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
        await queryClient.invalidateQueries({ queryKey: ORDERS_QUERY_KEY });
        void navigate(`/orders/${order.id}?confirmed=1`, { replace: true });
        return;
      }

      if (paymentSession.provider === "RAZORPAY") {
        setActiveOrder(order);
        setIsLaunchingGateway(true);
        try {
          const RazorpayCtor = await loadRazorpayScript();
          const razorpayKeyId =
            paymentSession.razorpay_key_id ||
            import.meta.env.VITE_RAZORPAY_KEY_ID ||
            "";
          if (!razorpayKeyId) {
            throw new Error("Razorpay checkout key is not configured.");
          }

          const finishOrderRedirect = (confirmed: boolean) => {
            void queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
            void queryClient.invalidateQueries({ queryKey: ORDERS_QUERY_KEY });
            const suffix = confirmed ? "?confirmed=1" : "";
            void navigate(`/orders/${order.id}${suffix}`, { replace: true });
          };

          const rzp = new RazorpayCtor({
            key: razorpayKeyId,
            amount: paymentSession.amount_minor,
            currency: paymentSession.currency,
            name: "SK",
            description: `Order #${order.order_number}`,
            order_id: paymentSession.provider_order_id,
            prefill: {
              name: normalizedShipping.full_name,
              email: user?.email,
              contact: normalizedShipping.phone,
            },
            notes: {
              order_id: order.id,
              order_number: order.order_number,
            },
            handler: () => {
              finishOrderRedirect(true);
            },
            modal: {
              ondismiss: () => {
                finishOrderRedirect(false);
              },
            },
          });
          rzp.open();
        } catch (gatewayErr) {
          void queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
          void queryClient.invalidateQueries({ queryKey: ORDERS_QUERY_KEY });
          setCheckoutError(
            gatewayErr instanceof Error
              ? gatewayErr.message
              : "Unable to open Razorpay payment modal."
          );
          setIsLaunchingGateway(false);
          isSubmittingRef.current = false;
        }
        return;
      }

      // Unsupported/future provider fallback: view pending order safely
      await queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
      await queryClient.invalidateQueries({ queryKey: ORDERS_QUERY_KEY });
      void navigate(`/orders/${order.id}`, { replace: true });
    } catch (err) {
      const normalized = extractApiError(
        err,
        "Unable to complete checkout. Please try again."
      );
      if (normalized.status === 409 || normalized.code === "conflict") {
        setConflictError(normalized.message);
        void queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
      } else {
        setCheckoutError(normalized.message);
        setFieldErrors(normalized.fields);
      }
      isSubmittingRef.current = false;
    }
  };

  if (cartQuery.isLoading && !activeOrder) {
    return (
      <div className="container">
        <div className="state-panel" role="status" aria-live="polite">
          Preparing your checkout summary...
        </div>
      </div>
    );
  }

  if (cartQuery.isError && !activeOrder) {
    return (
      <div className="container">
        <div className="state-panel" role="alert">
          <p style={{ marginTop: 0 }}>
            {
              extractApiError(
                cartQuery.error,
                "Unable to load checkout summary."
              ).message
            }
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

  if (items.length === 0 && !activeOrder) {
    return (
      <div className="container">
        <h1
          className="section-title"
          style={{ fontSize: "1.875rem", marginBottom: "1.25rem" }}
        >
          Checkout
        </h1>
        <div className="state-panel">
          <p style={{ marginTop: 0 }}>
            Your cart has no items ready for checkout.
          </p>
          <Link to="/shop" className="btn btn-primary btn-sm">
            Return to Shop
          </Link>
        </div>
      </div>
    );
  }

  const finalTotal = couponPreview
    ? couponPreview.total_after_discount
    : subtotalAmount;
  const isBusy = checkoutMutation.isPending || isLaunchingGateway;

  return (
    <div className="container">
      <div className="section-header">
        <div className="checkout-header-brand">
          <Link
            to="/"
            className="checkout-brand-link"
            aria-label={`${brandName} Home`}
          >
            <SkBrandLogo
              size={30}
              monogram={config.logo_text}
              brandName={brandName}
              logoUrl={config.logo_url}
              primaryColor={config.primary_color}
              accentColor={config.accent_color}
            />
          </Link>
          <h1 className="section-title" style={{ fontSize: "1.875rem" }}>
            Checkout
          </h1>
        </div>
        <Link to="/cart" className="text-link">
          &larr; Edit Cart
        </Link>
      </div>

      {conflictError ? (
        <div
          className="alert alert-error"
          role="alert"
          style={{ marginBottom: "1.25rem" }}
        >
          <strong>Stock Conflict:</strong> {conflictError}{" "}
          <Link to="/cart" className="text-link">
            Return to Cart
          </Link>
        </div>
      ) : null}

      {checkoutError ? (
        <div
          className="alert alert-error"
          role="alert"
          style={{ marginBottom: "1.25rem" }}
        >
          {checkoutError}
          {activeOrder ? (
            <>
              {" "}
              <Link to={`/orders/${activeOrder.id}`} className="text-link">
                View Order #{activeOrder.order_number}
              </Link>
            </>
          ) : null}
        </div>
      ) : null}

      {activeOrder && isLaunchingGateway ? (
        <div
          className="alert alert-info"
          role="status"
          aria-live="polite"
          style={{ marginBottom: "1.25rem" }}
        >
          Order #{activeOrder.order_number} reserved. Opening secure Razorpay
          payment modal...
        </div>
      ) : null}

      <div className="cart-layout">
        <section className="surface-card" aria-label="Shipping address">
          <h2 style={{ marginTop: 0, fontSize: "1.25rem" }}>
            Shipping Address
          </h2>

          <form
            onSubmit={(e) => void handleCheckoutSubmit(e)}
            noValidate
            className="checkout-form-grid"
          >
            <div className="field-group checkout-field-span">
              <label htmlFor={fullNameId} className="field-label">
                Full Name
              </label>
              <input
                id={fullNameId}
                name="full_name"
                type="text"
                className="field-input"
                autoComplete="shipping name"
                enterKeyHint="next"
                required
                aria-invalid={Boolean(getFieldError("full_name"))}
                value={shipping.full_name}
                onChange={(e) => updateField("full_name", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("full_name") ? (
                <p className="field-error">
                  {getFieldError("full_name")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="field-group checkout-field-span">
              <label htmlFor={line1Id} className="field-label">
                Address Line 1
              </label>
              <p id={line1HintId} className="field-hint">
                House or flat number, building, and street name.
              </p>
              <input
                id={line1Id}
                name="line1"
                type="text"
                className="field-input"
                autoComplete="shipping address-line1"
                aria-describedby={line1HintId}
                enterKeyHint="next"
                required
                aria-invalid={Boolean(getFieldError("line1"))}
                value={shipping.line1}
                onChange={(e) => updateField("line1", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("line1") ? (
                <p className="field-error">
                  {getFieldError("line1")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="field-group checkout-field-span">
              <label htmlFor={line2Id} className="field-label">
                Address Line 2 (Optional)
              </label>
              <input
                id={line2Id}
                name="line2"
                type="text"
                className="field-input"
                autoComplete="shipping address-line2"
                enterKeyHint="next"
                aria-invalid={Boolean(getFieldError("line2"))}
                value={shipping.line2 ?? ""}
                onChange={(e) => updateField("line2", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("line2") ? (
                <p className="field-error">
                  {getFieldError("line2")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="field-group">
              <label htmlFor={cityId} className="field-label">
                City
              </label>
              <input
                id={cityId}
                name="city"
                type="text"
                className="field-input"
                autoComplete="shipping address-level2"
                enterKeyHint="next"
                required
                aria-invalid={Boolean(getFieldError("city"))}
                value={shipping.city}
                onChange={(e) => updateField("city", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("city") ? (
                <p className="field-error">
                  {getFieldError("city")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="field-group">
              <label htmlFor={stateId} className="field-label">
                State
              </label>
              <input
                id={stateId}
                name="state"
                type="text"
                className="field-input"
                autoComplete="shipping address-level1"
                enterKeyHint="next"
                required
                aria-invalid={Boolean(getFieldError("state"))}
                value={shipping.state}
                onChange={(e) => updateField("state", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("state") ? (
                <p className="field-error">
                  {getFieldError("state")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="field-group">
              <label htmlFor={postalCodeId} className="field-label">
                Postal Code
              </label>
              <p id={postalCodeHintId} className="field-hint">
                6-digit PIN code (e.g., 400001).
              </p>
              <input
                id={postalCodeId}
                name="postal_code"
                type="text"
                inputMode="numeric"
                className="field-input"
                autoComplete="shipping postal-code"
                aria-describedby={postalCodeHintId}
                enterKeyHint="next"
                required
                aria-invalid={Boolean(getFieldError("postal_code"))}
                value={shipping.postal_code}
                onChange={(e) => updateField("postal_code", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("postal_code") ? (
                <p className="field-error">
                  {getFieldError("postal_code")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="field-group">
              <label htmlFor={countryId} className="field-label">
                Country
              </label>
              <input
                id={countryId}
                name="country"
                type="text"
                className="field-input"
                autoComplete="shipping country-name"
                enterKeyHint="next"
                required
                aria-invalid={Boolean(getFieldError("country"))}
                value={shipping.country}
                onChange={(e) => updateField("country", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("country") ? (
                <p className="field-error">
                  {getFieldError("country")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="field-group checkout-field-span">
              <label htmlFor={phoneId} className="field-label">
                Phone Number
              </label>
              <p id={phoneHintId} className="field-hint">
                10-digit mobile number or +91 format for delivery updates.
              </p>
              <input
                id={phoneId}
                name="phone"
                type="tel"
                inputMode="tel"
                className="field-input"
                autoComplete="shipping tel"
                aria-describedby={phoneHintId}
                enterKeyHint="done"
                required
                aria-invalid={Boolean(getFieldError("phone"))}
                value={shipping.phone}
                onChange={(e) => updateField("phone", e.target.value)}
                disabled={isBusy}
              />
              {getFieldError("phone") ? (
                <p className="field-error">
                  {getFieldError("phone")?.join(" ")}
                </p>
              ) : null}
            </div>

            <div className="checkout-field-span" style={{ marginTop: "0.5rem" }}>
              <button
                type="submit"
                className="btn btn-primary"
                style={{ width: "100%" }}
                disabled={isBusy}
              >
                {isLaunchingGateway
                  ? "Opening Payment Modal..."
                  : checkoutMutation.isPending
                    ? "Placing Order..."
                    : `Place Order (${formatINR(finalTotal)})`}
              </button>
            </div>
          </form>
        </section>

        <aside className="cart-summary-card" aria-label="Order summary">
          <h2 style={{ marginTop: 0, fontSize: "1.25rem" }}>Order Summary</h2>

          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "0.5rem",
              marginBottom: "1rem",
            }}
          >
            {items.map((item) => (
              <div key={item.id} className="summary-row">
                <span>
                  {item.product_title} ({item.size} / {item.color}) &times;{" "}
                  {item.quantity}
                </span>
                <strong>{formatINR(item.line_total)}</strong>
              </div>
            ))}
          </div>

          <form
            onSubmit={handleCouponFormSubmit}
            style={{ marginBottom: "1rem" }}
          >
            <div className="field-group">
              <label htmlFor={couponFieldId} className="field-label">
                Coupon Code
              </label>
              <p id={couponHintId} className="field-hint">
                Apply a promo code to recalculate your order total.
              </p>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <input
                  id={couponFieldId}
                  type="text"
                  className="field-input"
                  aria-describedby={couponHintId}
                  spellCheck={false}
                  autoComplete="off"
                  enterKeyHint="done"
                  placeholder="WELCOME10"
                  value={couponInput}
                  onChange={(e) => setCouponInput(e.target.value)}
                  onCompositionEnd={couponImeHandlers.onCompositionEnd}
                  onKeyDown={couponImeHandlers.onKeyDown}
                  disabled={isBusy}
                />
                <button
                  type="submit"
                  className="btn btn-outline btn-sm"
                  style={{ minHeight: "44px" }}
                  disabled={
                    !couponInput.trim() ||
                    validateCouponMutation.isPending ||
                    isBusy
                  }
                >
                  {validateCouponMutation.isPending ? "Applying..." : "Apply"}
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
                  gap: "0.5rem",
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
                  onClick={handleRemoveCoupon}
                  disabled={isBusy}
                >
                  Remove
                </button>
              </div>
            </div>
          ) : null}

          {couponError ? (
            <div
              className="alert alert-error"
              role="alert"
              style={{ marginBottom: "1rem" }}
            >
              {couponError}
            </div>
          ) : null}

          <div className="summary-row">
            <span>Subtotal</span>
            <span>{formatINR(subtotalAmount)}</span>
          </div>

          {couponPreview ? (
            <div
              className="summary-row"
              style={{ color: "var(--success-text)" }}
            >
              <span>Discount ({couponPreview.code})</span>
              <span>&minus;{formatINR(couponPreview.discount_amount)}</span>
            </div>
          ) : null}

          <div className="summary-row total">
            <span>Total</span>
            <span>{formatINR(finalTotal)}</span>
          </div>
        </aside>
      </div>
    </div>
  );
}

export default CheckoutPage;
