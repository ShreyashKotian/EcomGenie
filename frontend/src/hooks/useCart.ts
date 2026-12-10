import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";
import { useAuthStore } from "../stores/authStore";
import { useGuestCartStore } from "../stores/guestCartStore";
import type {
  AddCartItemRequestDTO,
  CartDTO,
  CouponPreviewDTO,
  MergeCartRequestDTO,
  ValidateCouponRequestDTO,
} from "../types/api";

export const CART_QUERY_KEY = ["cart"] as const;

export function useCart() {
  const accessToken = useAuthStore((state) => state.accessToken);
  return useQuery({
    queryKey: CART_QUERY_KEY,
    queryFn: async (): Promise<CartDTO> => {
      const { data } = await api.get<CartDTO>("/api/cart/");
      return data;
    },
    enabled: Boolean(accessToken),
  });
}

export function useAddCartItem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: AddCartItemRequestDTO): Promise<CartDTO> => {
      const { data } = await api.post<CartDTO>("/api/cart/items/", {
        variant_id: payload.variant_id,
        quantity: Math.max(1, Math.trunc(payload.quantity)),
      });
      return data;
    },
    onSuccess: (updatedCart) => {
      queryClient.setQueryData(CART_QUERY_KEY, updatedCart);
    },
  });
}

export function useUpdateCartItem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      itemId,
      quantity,
    }: {
      itemId: string;
      quantity: number;
    }): Promise<CartDTO> => {
      const safeItemId = encodeURIComponent(itemId);
      const { data } = await api.patch<CartDTO>(`/api/cart/items/${safeItemId}/`, {
        quantity: Math.max(1, Math.trunc(quantity)),
      });
      return data;
    },
    onSuccess: (updatedCart) => {
      queryClient.setQueryData(CART_QUERY_KEY, updatedCart);
    },
  });
}

export function useRemoveCartItem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (itemId: string): Promise<CartDTO> => {
      const safeItemId = encodeURIComponent(itemId);
      const { data } = await api.delete<CartDTO>(`/api/cart/items/${safeItemId}/`);
      return data;
    },
    onSuccess: (updatedCart) => {
      queryClient.setQueryData(CART_QUERY_KEY, updatedCart);
    },
  });
}

export function useMergeGuestCart() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: MergeCartRequestDTO): Promise<CartDTO> => {
      const { data } = await api.post<CartDTO>("/api/cart/merge/", payload);
      return data;
    },
    onSuccess: (mergedCart) => {
      useGuestCartStore.getState().clearCart();
      queryClient.setQueryData(CART_QUERY_KEY, mergedCart);
    },
  });
}

export function useValidateCoupon() {
  return useMutation({
    mutationFn: async (
      payload: ValidateCouponRequestDTO
    ): Promise<CouponPreviewDTO> => {
      const { data } = await api.post<CouponPreviewDTO>(
        "/api/coupons/validate/",
        payload
      );
      return data;
    },
  });
}
