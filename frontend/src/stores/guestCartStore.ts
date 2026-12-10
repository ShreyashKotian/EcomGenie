import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import { multiplyDecimalString, sumDecimalStrings } from "../lib/format";
import { getSafeLocalStorage } from "../lib/storage";
import type { GuestCartMergeItemDTO, MergeCartRequestDTO } from "../types/api";

export const GUEST_CART_STORAGE_KEY = "ecom_guest_cart";

export interface GuestCartItem {
  variant_id: string;
  quantity: number;
  product_title: string;
  product_slug: string;
  primary_image_url: string;
  sku: string;
  size: string;
  color: string;
  unit_price: string;
  available_stock: number;
}

export type AddGuestCartItemInput = Omit<GuestCartItem, "quantity"> & {
  quantity?: number;
};

export interface GuestCartState {
  items: GuestCartItem[];
  addItem: (input: AddGuestCartItemInput) => void;
  updateQuantity: (variantId: string, quantity: number) => void;
  removeItem: (variantId: string) => void;
  clearCart: () => void;
  getMergePayload: () => MergeCartRequestDTO;
}

function clampQuantity(qty: number, availableStock: number): number {
  const safeMin = Math.max(1, Math.trunc(qty));
  if (availableStock > 0) {
    return Math.min(safeMin, availableStock);
  }
  return safeMin;
}

export function getGuestCartItemLineTotal(item: Pick<GuestCartItem, "unit_price" | "quantity">): string {
  return multiplyDecimalString(item.unit_price, item.quantity);
}

export function getGuestCartSubtotal(items: ReadonlyArray<GuestCartItem>): string {
  return sumDecimalStrings(items.map((item) => getGuestCartItemLineTotal(item)));
}

export function getGuestCartTotalCount(items: ReadonlyArray<Pick<GuestCartItem, "quantity">>): number {
  return items.reduce((acc, item) => acc + Math.max(1, item.quantity), 0);
}

export const useGuestCartStore = create<GuestCartState>()(
  persist(
    (set, get) => ({
      items: [],
      addItem: (input) => {
        const addQty = Math.max(1, Math.trunc(input.quantity ?? 1));
        set((state) => {
          const existingIndex = state.items.findIndex(
            (item) => item.variant_id === input.variant_id
          );
          if (existingIndex === -1) {
            const nextQty = clampQuantity(addQty, input.available_stock);
            return {
              items: [
                ...state.items,
                {
                  variant_id: input.variant_id,
                  quantity: nextQty,
                  product_title: input.product_title,
                  product_slug: input.product_slug,
                  primary_image_url: input.primary_image_url,
                  sku: input.sku,
                  size: input.size,
                  color: input.color,
                  unit_price: input.unit_price,
                  available_stock: input.available_stock,
                },
              ],
            };
          }
          const nextItems = state.items.map((item, idx) => {
            if (idx !== existingIndex) return item;
            const latestStock = input.available_stock;
            return {
              ...item,
              product_title: input.product_title,
              product_slug: input.product_slug,
              primary_image_url: input.primary_image_url,
              sku: input.sku,
              size: input.size,
              color: input.color,
              unit_price: input.unit_price,
              available_stock: latestStock,
              quantity: clampQuantity(item.quantity + addQty, latestStock),
            };
          });
          return { items: nextItems };
        });
      },
      updateQuantity: (variantId, quantity) => {
        const nextRaw = Math.max(1, Math.trunc(quantity));
        set((state) => ({
          items: state.items.map((item) =>
            item.variant_id === variantId
              ? { ...item, quantity: clampQuantity(nextRaw, item.available_stock) }
              : item
          ),
        }));
      },
      removeItem: (variantId) =>
        set((state) => ({
          items: state.items.filter((item) => item.variant_id !== variantId),
        })),
      clearCart: () => set({ items: [] }),
      getMergePayload: () => {
        const items: GuestCartMergeItemDTO[] = get().items.map((item) => ({
          variant_id: item.variant_id,
          quantity: Math.max(1, Math.trunc(item.quantity)),
        }));
        return { items };
      },
    }),
    {
      name: GUEST_CART_STORAGE_KEY,
      storage: createJSONStorage(() => getSafeLocalStorage()),
      partialize: (state) => ({ items: state.items }),
    }
  )
);
