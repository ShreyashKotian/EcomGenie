import "../../lib/__tests__/setupStorage";
import "@testing-library/jest-dom/vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  act,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {
  AxiosError,
  AxiosHeaders,
  type AxiosAdapter,
  type AxiosResponse,
} from "axios";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../../App";
import { api, navigation } from "../../lib/api";
import {
  RAZORPAY_CHECKOUT_SCRIPT_URL,
  STRIPE_SCRIPT_URL,
  resetRazorpayLoaderForTests,
  toTrustedScriptUrl,
  type RazorpayOptions,
} from "../../lib/razorpay";
import { useAuthStore } from "../../stores/authStore";
import {
  getGuestCartTotalCount,
  useGuestCartStore,
} from "../../stores/guestCartStore";
import type {
  CartDTO,
  OrderDetailDTO,
  OrderSummaryDTO,
  PaginatedResponse,
  SavedAddressDTO,
} from "../../types/api";

const MOCK_CART: CartDTO = {
  id: "cart-1",
  updated_at: "2026-12-10T10:00:00Z",
  subtotal_amount: "1999.00",
  items: [
    {
      id: "item-1",
      variant_id: "var-m-white",
      product_title: "Linen Kurta Shirt",
      product_slug: "linen-kurta-shirt",
      primary_image_url:
        "https://res.cloudinary.com/demo/image/upload/v1/kurta.jpg",
      sku: "KURTA-WHT-M",
      size: "M",
      color: "White",
      unit_price: "1999.00",
      available_stock: 5,
      quantity: 1,
      line_total: "1999.00",
    },
  ],
};

const MOCK_SHIPPING = {
  full_name: "Meera Nair",
  line1: "42 Marine Drive",
  line2: "Apt 5B",
  city: "Mumbai",
  state: "Maharashtra",
  postal_code: "400001",
  country: "India",
  phone: "+919876543210",
};

function makeOrderDetail(
  overrides: Partial<OrderDetailDTO> = {}
): OrderDetailDTO {
  return {
    id: "ord-1111",
    order_number: "ORD-20261210-ABCD1234",
    status: "PAID",
    subtotal_amount: "1999.00",
    discount_amount: "1999.00",
    total_amount: "0.00",
    currency: "INR",
    coupon_code: "FREE100",
    shipping_address: MOCK_SHIPPING,
    expires_at: "2026-12-10T10:30:00Z",
    created_at: "2026-12-10T10:15:00Z",
    items: [
      {
        id: "oi-1",
        variant_id: "var-m-white",
        sku_snapshot: "KURTA-WHT-M",
        title_snapshot: "Linen Kurta Shirt (M / White)",
        unit_price_snapshot: "1999.00",
        quantity: 1,
      },
    ],
    payment_status: null,
    ...overrides,
  };
}

function makeOk<T>(
  config: Parameters<AxiosAdapter>[0],
  data: T,
  status = 200
): AxiosResponse<T> {
  return {
    data,
    status,
    statusText: "OK",
    headers: {},
    config,
  };
}

function makeHttpError<T>(
  config: Parameters<AxiosAdapter>[0],
  status: number,
  data: T
): AxiosError<T> {
  return new AxiosError(
    `HTTP ${status}`,
    AxiosError.ERR_BAD_REQUEST,
    config,
    {},
    {
      data,
      status,
      statusText: "Error",
      headers: {},
      config,
    }
  );
}

function renderApp(initialEntry: string) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

function setSignedInUser() {
  useAuthStore.setState({
    accessToken: "valid-memory-jwt",
    user: {
      id: "user-1",
      email: "meera@example.com",
      username: "meera",
      phone: "+919876543210",
      is_staff: false,
    },
    isBootstrapped: true,
  });
}

async function fillShippingForm(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText(/Full Name/i), MOCK_SHIPPING.full_name);
  await user.type(screen.getByLabelText(/Address Line 1/i), MOCK_SHIPPING.line1);
  await user.type(screen.getByLabelText(/Address Line 2/i), MOCK_SHIPPING.line2);
  await user.type(screen.getByLabelText(/^City$/i), MOCK_SHIPPING.city);
  await user.type(screen.getByLabelText(/^State$/i), MOCK_SHIPPING.state);
  await user.type(screen.getByLabelText(/Postal Code/i), MOCK_SHIPPING.postal_code);
  const countryInput = screen.getByLabelText(/^Country$/i);
  await user.clear(countryInput);
  await user.type(countryInput, MOCK_SHIPPING.country);
  const phoneInput = screen.getByLabelText(/Phone Number/i);
  await user.clear(phoneInput);
  await user.type(phoneInput, MOCK_SHIPPING.phone);
}

describe("Milestone 4 — Checkout, Coupons, Razorpay Trusted Types, Orders & Session Bootstrap", () => {
  const originalAdapter = api.defaults.adapter;
  const originalShowModal = HTMLDialogElement.prototype.showModal;
  const originalClose = HTMLDialogElement.prototype.close;

  beforeEach(() => {
    localStorage.clear();
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isBootstrapped: true,
    });
    useGuestCartStore.getState().clearCart();
    resetRazorpayLoaderForTests();
    delete window.Razorpay;
    delete (window as unknown as { trustedTypes?: unknown }).trustedTypes;

    HTMLDialogElement.prototype.showModal = vi.fn(function (
      this: HTMLDialogElement
    ) {
      this.setAttribute("open", "");
    });
    HTMLDialogElement.prototype.close = vi.fn(function (
      this: HTMLDialogElement
    ) {
      this.removeAttribute("open");
    });
  });

  afterEach(() => {
    api.defaults.adapter = originalAdapter;
    HTMLDialogElement.prototype.showModal = originalShowModal;
    HTMLDialogElement.prototype.close = originalClose;
    delete window.Razorpay;
    delete (window as unknown as { trustedTypes?: unknown }).trustedTypes;
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("validates coupon on CartPage for signed-in users and hands off ?coupon= to /checkout", async () => {
    const user = userEvent.setup();
    setSignedInUser();

    let validatedCodePayload: unknown = null;
    api.defaults.adapter = async (config) => {
      if (config.url === "/api/cart/") {
        return makeOk(config, MOCK_CART);
      }
      if (config.url === "/api/coupons/validate/") {
        validatedCodePayload =
          typeof config.data === "string"
            ? JSON.parse(config.data)
            : config.data;
        return makeOk(config, {
          code: "SAVE10",
          discount_type: "PERCENT",
          discount_value: "10.00",
          discount_amount: "199.90",
          total_after_discount: "1799.10",
        });
      }
      throw makeHttpError(config, 404, {});
    };

    renderApp("/cart");

    const couponInput = await screen.findByLabelText(/Coupon Code Preview/i);
    await user.type(couponInput, "save10");
    await user.click(screen.getByRole("button", { name: /Preview/i }));

    expect(
      await screen.findByText(/Discount Preview \(SAVE10\)/i)
    ).toBeInTheDocument();
    expect(validatedCodePayload).toEqual({ code: "SAVE10" });
    expect(screen.getByText(/10\.00% off/i)).toBeInTheDocument();
    expect(screen.getByText(/1,799\.10/)).toBeInTheDocument();

    const checkoutLink = screen.getByRole("link", {
      name: /Proceed to Checkout/i,
    });
    expect(checkoutLink).toHaveAttribute("href", "/checkout?coupon=SAVE10");
  });

  it("completes $0.00 100%-coupon checkout -> /orders/:id?confirmed=1 and opens native <dialog>", async () => {
    const user = userEvent.setup();
    setSignedInUser();

    const zeroOrder = makeOrderDetail();
    let capturedIdempotencyKey = "";
    let checkoutBody: unknown = null;

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/cart/") {
        return makeOk(config, MOCK_CART);
      }
      if (config.url === "/api/coupons/validate/") {
        return makeOk(config, {
          code: "FREE100",
          discount_type: "PERCENT",
          discount_value: "100.00",
          discount_amount: "1999.00",
          total_after_discount: "0.00",
        });
      }
      if (config.url === "/api/checkout/") {
        const headers = AxiosHeaders.from(config.headers);
        capturedIdempotencyKey =
          headers.get("Idempotency-Key")?.toString() ?? "";
        checkoutBody =
          typeof config.data === "string"
            ? JSON.parse(config.data)
            : config.data;
        return makeOk(
          config,
          {
            order: zeroOrder,
            payment_session: null,
          },
          201
        );
      }
      if (config.url === `/api/orders/${zeroOrder.id}/`) {
        return makeOk(config, zeroOrder);
      }
      throw makeHttpError(config, 404, {});
    };

    renderApp("/checkout?coupon=FREE100");

    expect(
      await screen.findByText(/Coupon/i, { selector: "div.alert-success *" })
    ).toBeInTheDocument();

    // Verify shipping autocomplete & accessibility attributes
    expect(screen.getByLabelText(/Full Name/i)).toHaveAttribute(
      "autocomplete",
      "shipping name"
    );
    expect(screen.getByLabelText(/Address Line 1/i)).toHaveAttribute(
      "autocomplete",
      "shipping address-line1"
    );
    expect(screen.getByLabelText(/Postal Code/i)).toHaveAttribute(
      "autocomplete",
      "shipping postal-code"
    );
    expect(screen.getByLabelText(/Phone Number/i)).toHaveAttribute(
      "autocomplete",
      "shipping tel"
    );

    await fillShippingForm(user);
    await user.click(screen.getByRole("button", { name: /Place Order/i }));

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /Order Confirmed/i })
      ).toBeInTheDocument();
    });

    expect(capturedIdempotencyKey.length).toBeGreaterThan(8);
    expect(checkoutBody).toMatchObject({
      coupon_code: "FREE100",
      shipping_address: MOCK_SHIPPING,
    });
    expect(HTMLDialogElement.prototype.showModal).toHaveBeenCalledTimes(1);
    expect(screen.getByText(/KURTA-WHT-M/i)).toBeInTheDocument();
    expect(screen.getByText(/42 Marine Drive/i)).toBeInTheDocument();
  });

  it("enforces TrustedTypes default policy for Razorpay URL and launches Razorpay modal", async () => {
    const user = userEvent.setup();
    setSignedInUser();

    // 1. Unit check TrustedTypes default policy creation, URL allowlist & HTML sanitizer
    let capturedCreateHTML: ((html: string) => string) | undefined;
    const createPolicyMock = vi.fn(
      (
        _name: string,
        opts: {
          createHTML?: (html: string) => string;
          createScriptURL: (url: string) => string;
        }
      ) => {
        capturedCreateHTML = opts.createHTML;
        return {
          createHTML: (h: string) =>
            opts.createHTML ? opts.createHTML(h) : h,
          createScriptURL: (u: string) => `trusted:${opts.createScriptURL(u)}`,
        };
      }
    );
    (
      window as unknown as {
        trustedTypes: { createPolicy: typeof createPolicyMock };
      }
    ).trustedTypes = {
      createPolicy: createPolicyMock,
    };

    expect(toTrustedScriptUrl(RAZORPAY_CHECKOUT_SCRIPT_URL)).toBe(
      `trusted:${RAZORPAY_CHECKOUT_SCRIPT_URL}`
    );
    expect(
      toTrustedScriptUrl(
        "https://cdn.razorpay.com/static/cx/razorpay-risk-detection/bundle.js"
      )
    ).toBe(
      "trusted:https://cdn.razorpay.com/static/cx/razorpay-risk-detection/bundle.js"
    );
    expect(toTrustedScriptUrl(STRIPE_SCRIPT_URL)).toBe(
      `trusted:${STRIPE_SCRIPT_URL}`
    );
    expect(() => toTrustedScriptUrl("https://evil.example/payload.js")).toThrow(
      TypeError
    );
    expect(createPolicyMock).toHaveBeenCalledWith(
      "default",
      expect.objectContaining({
        createHTML: expect.any(Function),
        createScriptURL: expect.any(Function),
      })
    );
    expect(
      capturedCreateHTML?.("<style>.razorpay-container > iframe{height:100%;}</style><script>alert(1)</script>")
    ).toBe("<style>.razorpay-container > iframe{height:100%;}</style>");

    // 2. Razorpay modal launch from CheckoutPage
    let capturedRzpOptions: RazorpayOptions | null = null;
    const openMock = vi.fn();
    window.Razorpay = vi.fn(function (options: RazorpayOptions) {
      capturedRzpOptions = options;
      return { open: openMock };
    }) as unknown as typeof window.Razorpay;

    const pendingOrder = makeOrderDetail({
      id: "ord-rzp-1",
      order_number: "ORD-20261210-RZP1",
      status: "PENDING",
      discount_amount: "0.00",
      total_amount: "1999.00",
      coupon_code: null,
      payment_status: "CREATED",
    });

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/cart/") {
        return makeOk(config, MOCK_CART);
      }
      if (config.url === "/api/checkout/") {
        return makeOk(
          config,
          {
            order: pendingOrder,
            payment_session: {
              provider: "RAZORPAY",
              provider_order_id: "order_rzp_123",
              amount_minor: 199900,
              currency: "INR",
              razorpay_key_id: "rzp_test_key_123",
            },
          },
          201
        );
      }
      if (config.url === `/api/orders/${pendingOrder.id}/`) {
        return makeOk(config, pendingOrder);
      }
      throw makeHttpError(config, 404, {});
    };

    renderApp("/checkout");
    await screen.findByLabelText(/Full Name/i);
    await fillShippingForm(user);
    await user.click(screen.getByRole("button", { name: /Place Order/i }));

    await waitFor(() => {
      expect(openMock).toHaveBeenCalledTimes(1);
    });

    expect(capturedRzpOptions).not.toBeNull();
    expect(capturedRzpOptions!.key).toBe("rzp_test_key_123");
    expect(capturedRzpOptions!.order_id).toBe("order_rzp_123");
    expect(capturedRzpOptions!.amount).toBe(199900);

    // Triggering Razorpay handler navigates to /orders/:id?confirmed=1
    act(() => {
      capturedRzpOptions!.handler({
        razorpay_payment_id: "pay_1",
        razorpay_order_id: "order_rzp_123",
        razorpay_signature: "sig_1",
      });
    });

    await waitFor(() => {
      expect(
        screen.getByRole("heading", {
          name: /Order Placed — Confirming Payment/i,
        })
      ).toBeInTheDocument();
    });
  });

  it("displays 409 stock conflict and preserves stable Idempotency-Key across identical retries", async () => {
    const user = userEvent.setup();
    setSignedInUser();

    const seenKeys: string[] = [];
    api.defaults.adapter = async (config) => {
      if (config.url === "/api/cart/") {
        return makeOk(config, MOCK_CART);
      }
      if (config.url === "/api/checkout/") {
        const headers = AxiosHeaders.from(config.headers);
        seenKeys.push(headers.get("Idempotency-Key")?.toString() ?? "");
        throw makeHttpError(config, 409, {
          error: {
            code: "conflict",
            message: "Insufficient stock for KURTA-WHT-M. Available: 0.",
            fields: {},
          },
        });
      }
      throw makeHttpError(config, 404, {});
    };

    renderApp("/checkout");
    await screen.findByLabelText(/Full Name/i);
    await fillShippingForm(user);

    const submitBtn = screen.getByRole("button", { name: /Place Order/i });
    await user.click(submitBtn);

    expect(
      await screen.findByText(/Insufficient stock for KURTA-WHT-M/i)
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /Return to Cart/i })
    ).toHaveAttribute("href", "/cart");

    // Retry with identical cart/coupon/address -> reuses same Idempotency-Key
    await user.click(submitBtn);
    await waitFor(() => expect(seenKeys).toHaveLength(2));
    expect(seenKeys[0]).toBe(seenKeys[1]);

    // Modify address -> regenerates Idempotency-Key
    await user.type(screen.getByLabelText(/^City$/i), " Central");
    await user.click(submitBtn);
    await waitFor(() => expect(seenKeys).toHaveLength(3));
    expect(seenKeys[2]).not.toBe(seenKeys[1]);
  });

  it("polls /orders/:id while PENDING every 3s until webhook marks PAID, and renders paginated /orders", async () => {
    setSignedInUser();

    const orderId = "ord-poll-1";
    let pollCalls = 0;

    const pendingOrder = makeOrderDetail({
      id: orderId,
      order_number: "ORD-POLL-001",
      status: "PENDING",
      discount_amount: "0.00",
      total_amount: "1999.00",
      coupon_code: null,
      payment_status: "CREATED",
    });

    const paidOrder = makeOrderDetail({
      id: orderId,
      order_number: "ORD-POLL-001",
      status: "PAID",
      discount_amount: "0.00",
      total_amount: "1999.00",
      coupon_code: null,
      payment_status: "CAPTURED",
    });

    const page1Orders: PaginatedResponse<OrderSummaryDTO> = {
      count: 25,
      next: "http://localhost:8000/api/orders/?page=2",
      previous: null,
      results: [
        {
          id: orderId,
          order_number: "ORD-POLL-001",
          status: "PAID",
          total_amount: "1999.00",
          currency: "INR",
          created_at: "2026-12-10T10:15:00Z",
          expires_at: "2026-12-10T10:30:00Z",
        },
      ],
    };

    api.defaults.adapter = async (config) => {
      if (config.url === `/api/orders/${orderId}/`) {
        pollCalls += 1;
        return makeOk(config, pollCalls >= 2 ? paidOrder : pendingOrder);
      }
      if (config.url === "/api/orders/") {
        return makeOk(config, page1Orders);
      }
      throw makeHttpError(config, 404, {});
    };

    // 1. Test /orders paginated list
    const { unmount } = renderApp("/orders");
    expect(await screen.findByText(/Order #ORD-POLL-001/i)).toBeInTheDocument();
    expect(screen.getByText("Page 1 of 2")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next" })).toBeEnabled();
    unmount();

    // 2. Test /orders/:id PENDING -> PAID 3000ms polling
    vi.useFakeTimers();
    renderApp(`/orders/${orderId}`);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(50);
    });
    expect(screen.getByText("PENDING")).toBeInTheDocument();
    expect(pollCalls).toBe(1);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3100);
    });
    expect(screen.getByText("PAID")).toBeInTheDocument();
    expect(pollCalls).toBe(2);

    // Polling stops once status is PAID
    await act(async () => {
      await vi.advanceTimersByTimeAsync(6500);
    });
    expect(pollCalls).toBe(2);
  });

  it("silently restores auth session in Layout on public-route reload without redirecting on 401, and clamps NaN/zero-stock in guestCartStore", async () => {
    // 1. Guest cart zero-stock / NaN clamping
    useGuestCartStore.getState().addItem({
      variant_id: "v-zero",
      quantity: Number.NaN,
      product_title: "Sold Out Tee",
      product_slug: "sold-out-tee",
      primary_image_url: "https://res.cloudinary.com/demo/image/upload/tee.jpg",
      sku: "TEE-0",
      size: "M",
      color: "Black",
      unit_price: "999.00",
      available_stock: 0,
    });
    expect(useGuestCartStore.getState().items[0]?.quantity).toBe(1);
    useGuestCartStore.getState().updateQuantity("v-zero", 10);
    expect(useGuestCartStore.getState().items[0]?.quantity).toBe(1);
    useGuestCartStore.getState().updateQuantity("v-zero", Number.NaN);
    expect(useGuestCartStore.getState().items[0]?.quantity).toBe(1);
    expect(getGuestCartTotalCount(useGuestCartStore.getState().items)).toBe(1);

    // 2. Silent bootstrap on public route when refresh fails (401) -> no redirect
    const redirectSpy = vi
      .spyOn(navigation, "redirectToLogin")
      .mockImplementation(() => {});
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isBootstrapped: false,
    });

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/auth/csrf/") {
        return makeOk(config, { csrf_token: "csrf-1" });
      }
      if (config.url === "/api/auth/token/refresh/") {
        throw makeHttpError(config, 401, {
          error: { code: "authentication_failed", message: "No cookie", fields: {} },
        });
      }
      if (config.url === "/api/categories/") {
        return makeOk(config, []);
      }
      if (config.url === "/api/products/") {
        return makeOk(config, { count: 0, next: null, previous: null, results: [] });
      }
      throw makeHttpError(config, 404, {});
    };

    const { unmount } = renderApp("/");
    await waitFor(() => {
      expect(useAuthStore.getState().isBootstrapped).toBe(true);
    });
    expect(useAuthStore.getState().accessToken).toBeNull();
    expect(redirectSpy).not.toHaveBeenCalled();
    unmount();

    // 3. Silent bootstrap succeeds on public route when refresh cookie exists
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isBootstrapped: false,
    });
    api.defaults.adapter = async (config) => {
      if (config.url === "/api/auth/csrf/") {
        return makeOk(config, { csrf_token: "csrf-2" });
      }
      if (config.url === "/api/auth/token/refresh/") {
        return makeOk(config, { access: "restored-jwt" });
      }
      if (config.url === "/api/auth/me/") {
        return makeOk(config, {
          id: "u-1",
          email: "meera@example.com",
          username: "meera",
          phone: "",
          is_staff: false,
        });
      }
      if (config.url === "/api/cart/") {
        return makeOk(config, MOCK_CART);
      }
      if (config.url === "/api/categories/") {
        return makeOk(config, []);
      }
      if (config.url === "/api/products/") {
        return makeOk(config, { count: 0, next: null, previous: null, results: [] });
      }
      throw makeHttpError(config, 404, {});
    };

    renderApp("/");
    expect(await screen.findByText("meera")).toBeInTheDocument();
    expect(useAuthStore.getState().accessToken).toBe("restored-jwt");
  });

  it("auto-prefills default saved address, sets default via PATCH, deletes via DELETE, and saves new address via POST during checkout", async () => {
    const user = userEvent.setup();
    setSignedInUser();

    let savedAddresses: SavedAddressDTO[] = [
      {
        id: "addr-work",
        label: "Work",
        full_name: "Meera Nair",
        line1: "99 Nariman Point",
        line2: "Suite 12",
        city: "Mumbai",
        state: "Maharashtra",
        postal_code: "400021",
        country: "India",
        phone: "+919876543211",
        is_default: false,
        created_at: "2026-12-09T10:00:00Z",
        updated_at: "2026-12-09T10:00:00Z",
      },
      {
        id: "addr-home",
        label: "Home",
        full_name: "Meera Nair",
        line1: "42 Marine Drive",
        line2: "Apt 5B",
        city: "Mumbai",
        state: "Maharashtra",
        postal_code: "400001",
        country: "India",
        phone: "+919876543210",
        is_default: true,
        created_at: "2026-12-10T09:00:00Z",
        updated_at: "2026-12-10T09:00:00Z",
      },
    ];

    const createdPayloads: unknown[] = [];
    const patchedCalls: Array<{ url: string; body: unknown }> = [];
    const deletedUrls: string[] = [];
    const orderResult = makeOrderDetail({
      id: "ord-addr-1",
      order_number: "ORD-ADDR-001",
    });

    api.defaults.adapter = async (config) => {
      if (config.url === "/api/cart/") {
        return makeOk(config, MOCK_CART);
      }
      if (config.url === "/api/auth/addresses/" && config.method === "get") {
        return makeOk(config, savedAddresses);
      }
      if (config.url === "/api/auth/addresses/" && config.method === "post") {
        const body =
          typeof config.data === "string"
            ? JSON.parse(config.data)
            : config.data;
        createdPayloads.push(body);
        const created: SavedAddressDTO = {
          id: "addr-new-1",
          label: body.label ?? "Home",
          full_name: body.full_name,
          line1: body.line1,
          line2: body.line2 ?? "",
          city: body.city,
          state: body.state,
          postal_code: body.postal_code,
          country: body.country,
          phone: body.phone,
          is_default: Boolean(body.is_default),
          created_at: "2026-12-10T11:00:00Z",
          updated_at: "2026-12-10T11:00:00Z",
        };
        savedAddresses = [created, ...savedAddresses];
        return makeOk(config, created, 201);
      }
      if (
        config.url?.startsWith("/api/auth/addresses/") &&
        config.method === "patch"
      ) {
        const body =
          typeof config.data === "string"
            ? JSON.parse(config.data)
            : config.data;
        patchedCalls.push({ url: config.url, body });
        const targetId = config.url
          .replace("/api/auth/addresses/", "")
          .replace(/\/$/, "");
        savedAddresses = savedAddresses.map((addr) =>
          addr.id === targetId
            ? { ...addr, ...body, is_default: Boolean(body.is_default) }
            : body.is_default
              ? { ...addr, is_default: false }
              : addr
        );
        const updated = savedAddresses.find((addr) => addr.id === targetId)!;
        return makeOk(config, updated);
      }
      if (
        config.url?.startsWith("/api/auth/addresses/") &&
        config.method === "delete"
      ) {
        deletedUrls.push(config.url);
        const targetId = config.url
          .replace("/api/auth/addresses/", "")
          .replace(/\/$/, "");
        savedAddresses = savedAddresses.filter((addr) => addr.id !== targetId);
        return makeOk(config, null, 204);
      }
      if (config.url === "/api/coupons/validate/") {
        return makeOk(config, {
          code: "FREE100",
          discount_type: "PERCENT",
          discount_value: "100.00",
          discount_amount: "1999.00",
          total_after_discount: "0.00",
        });
      }
      if (config.url === "/api/checkout/") {
        return makeOk(
          config,
          { order: orderResult, payment_session: null },
          201
        );
      }
      if (config.url === `/api/orders/${orderResult.id}/`) {
        return makeOk(config, orderResult);
      }
      throw makeHttpError(config, 404, {});
    };

    renderApp("/checkout?coupon=FREE100");

    // 1. Auto-prefills shipping fields from the default saved address (Home)
    await waitFor(() => {
      expect(screen.getByLabelText(/Address Line 1/i)).toHaveValue(
        "42 Marine Drive"
      );
    });
    expect(screen.getByLabelText(/Full Name/i)).toHaveValue("Meera Nair");
    expect(screen.getByLabelText(/Postal Code/i)).toHaveValue("400001");

    const savedSection = screen.getByLabelText(/Saved addresses/i);
    const workCard = within(savedSection)
      .getByText("Work")
      .closest(".saved-address-card") as HTMLElement;
    const homeCard = within(savedSection)
      .getByText("Home")
      .closest(".saved-address-card") as HTMLElement;

    expect(within(homeCard).getByText("Default")).toBeInTheDocument();
    expect(
      within(workCard).getByRole("button", { name: /Set Default/i })
    ).toBeInTheDocument();

    // 2. Set Work as Default via PATCH
    await user.click(
      within(workCard).getByRole("button", { name: /Set Default/i })
    );
    await waitFor(() => {
      expect(patchedCalls).toEqual([
        {
          url: "/api/auth/addresses/addr-work/",
          body: { is_default: true },
        },
      ]);
    });
    await waitFor(() => {
      expect(within(workCard).getByText("Default")).toBeInTheDocument();
    });

    // 3. Delete Home address via DELETE
    await user.click(within(homeCard).getByRole("button", { name: /Delete/i }));
    await waitFor(() => {
      expect(deletedUrls).toEqual(["/api/auth/addresses/addr-home/"]);
    });
    await waitFor(() => {
      expect(within(savedSection).queryByText("Home")).not.toBeInTheDocument();
    });

    // 4. Switch to "+ Use a New Address", verify checkbox checked by default, and submit order -> POSTs new address
    await user.click(
      screen.getByRole("button", { name: /\+ Use a New Address/i })
    );
    expect(screen.getByLabelText(/Address Line 1/i)).toHaveValue("");
    const saveCheckbox = screen.getByLabelText(
      /Save this shipping address for future orders/i
    ) as HTMLInputElement;
    expect(saveCheckbox).toBeChecked();

    const labelInput = screen.getByLabelText(/Address Label/i);
    await user.clear(labelInput);
    await user.type(labelInput, "Studio");
    await user.type(screen.getByLabelText(/Full Name/i), "Meera Nair");
    await user.type(screen.getByLabelText(/Address Line 1/i), "18 Kala Ghoda");
    await user.type(screen.getByLabelText(/^City$/i), "Mumbai");
    await user.type(screen.getByLabelText(/^State$/i), "Maharashtra");
    await user.type(screen.getByLabelText(/Postal Code/i), "400001");
    const phoneInput = screen.getByLabelText(/Phone Number/i);
    await user.clear(phoneInput);
    await user.type(phoneInput, "+919876543210");

    await user.click(screen.getByRole("button", { name: /Place Order/i }));

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /Order Confirmed/i })
      ).toBeInTheDocument();
    });

    expect(createdPayloads).toEqual([
      {
        label: "Studio",
        full_name: "Meera Nair",
        line1: "18 Kala Ghoda",
        city: "Mumbai",
        state: "Maharashtra",
        postal_code: "400001",
        country: "India",
        phone: "+919876543210",
        is_default: false,
      },
    ]);
    const addressKeys = Object.keys(localStorage).filter((k) =>
      k.toLowerCase().includes("addr")
    );
    expect(addressKeys).toEqual([]);
    expect(JSON.stringify(localStorage)).not.toContain("18 Kala Ghoda");
  });

  it("saves a new address immediately when clicking Save Address Now", async () => {
    const user = userEvent.setup();
    setSignedInUser();

    let savedAddresses: SavedAddressDTO[] = [];
    api.defaults.adapter = async (config) => {
      if (config.url === "/api/cart/") {
        return makeOk(config, MOCK_CART);
      }
      if (config.url === "/api/auth/addresses/" && config.method === "get") {
        return makeOk(config, savedAddresses);
      }
      if (config.url === "/api/auth/addresses/" && config.method === "post") {
        const body =
          typeof config.data === "string"
            ? JSON.parse(config.data)
            : config.data;
        const created: SavedAddressDTO = {
          id: "addr-saved-now",
          label: body.label ?? "Home",
          full_name: body.full_name,
          line1: body.line1,
          line2: body.line2 ?? "",
          city: body.city,
          state: body.state,
          postal_code: body.postal_code,
          country: body.country,
          phone: body.phone,
          is_default: Boolean(body.is_default),
          created_at: "2026-12-10T12:00:00Z",
          updated_at: "2026-12-10T12:00:00Z",
        };
        savedAddresses = [created];
        return makeOk(config, created, 201);
      }
      throw makeHttpError(config, 404, {});
    };

    renderApp("/checkout");
    await screen.findByLabelText(/Full Name/i);
    await fillShippingForm(user);

    await user.click(screen.getByRole("button", { name: /Save Address Now/i }));

    expect(
      await screen.findByText(/Shipping address saved to your address book/i)
    ).toBeInTheDocument();
    expect(
      await screen.findByLabelText(/Saved addresses/i)
    ).toBeInTheDocument();
    expect(screen.getByText("Default")).toBeInTheDocument();
  });
});
