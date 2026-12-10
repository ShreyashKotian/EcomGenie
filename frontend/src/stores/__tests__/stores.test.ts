import "../../lib/__tests__/setupStorage";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useAuthStore } from "../authStore";
import {
  GUEST_CART_STORAGE_KEY,
  getGuestCartSubtotal,
  useGuestCartStore,
} from "../guestCartStore";
import { formatINR } from "../../types/api";

describe("Zustand state partitioning & storage security", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    useAuthStore.getState().clearAuth();
    useGuestCartStore.getState().clearCart();
  });

  it("keeps accessToken strictly in JS memory and NEVER writes it to localStorage or sessionStorage", () => {
    const localSetItemSpy = vi.spyOn(localStorage, "setItem");
    const sessionSetItemSpy = vi.spyOn(sessionStorage, "setItem");

    const secretJwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.memory_only_secret";
    useAuthStore.getState().setAuth(secretJwt, {
      id: "22222222-2222-2222-2222-222222222222",
      email: "meera@example.com",
      username: "meera",
      phone: "+919876543210",
      is_staff: false,
    });

    expect(useAuthStore.getState().accessToken).toBe(secretJwt);
    expect(localSetItemSpy).not.toHaveBeenCalled();
    expect(sessionSetItemSpy).not.toHaveBeenCalled();
    expect(localStorage.getItem("auth")).toBeNull();
    expect(localStorage.getItem("accessToken")).toBeNull();

    useAuthStore.getState().clearAuth();
    expect(useAuthStore.getState().accessToken).toBeNull();
    expect(useAuthStore.getState().user).toBeNull();

    localSetItemSpy.mockRestore();
    sessionSetItemSpy.mockRestore();
  });

  it("persists guest cart under ecom_guest_cart, clamps quantities >= 1 & <= stock, and builds merge payload", () => {
    useGuestCartStore.getState().addItem({
      variant_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      quantity: 2,
      product_title: "Indigo Oxford Shirt",
      product_slug: "indigo-oxford-shirt",
      primary_image_url: "https://res.cloudinary.com/demo/image/upload/shirt.jpg",
      sku: "SHIRT-IND-M",
      size: "M",
      color: "Indigo",
      unit_price: "1499.50",
      available_stock: 4,
    });

    const rawPersisted = localStorage.getItem(GUEST_CART_STORAGE_KEY);
    expect(rawPersisted).toBeTruthy();
    expect(rawPersisted).toContain("indigo-oxford-shirt");

    // Clamps above available_stock (4)
    useGuestCartStore
      .getState()
      .updateQuantity("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", 99);
    expect(useGuestCartStore.getState().items[0]?.quantity).toBe(4);

    // Clamps below 1 to 1
    useGuestCartStore
      .getState()
      .updateQuantity("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", 0);
    expect(useGuestCartStore.getState().items[0]?.quantity).toBe(1);

    // Decimal-exact subtotal & INR formatting
    useGuestCartStore
      .getState()
      .updateQuantity("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", 3);
    const subtotal = getGuestCartSubtotal(useGuestCartStore.getState().items);
    expect(subtotal).toBe("4498.50");
    expect(formatINR(subtotal)).toContain("₹");
    expect(formatINR(subtotal)).toContain("4,498.50");

    expect(useGuestCartStore.getState().getMergePayload()).toEqual({
      items: [
        {
          variant_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
          quantity: 3,
        },
      ],
    });
  });
});
