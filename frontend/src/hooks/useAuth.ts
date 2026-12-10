import { useMutation, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { api, getCsrfToken } from "../lib/api";
import { useAuthStore } from "../stores/authStore";
import { useGuestCartStore } from "../stores/guestCartStore";
import type {
  AuthResponseDTO,
  CartDTO,
  LoginRequestDTO,
  RegisterRequestDTO,
} from "../types/api";
import { CART_QUERY_KEY } from "./useCart";

async function syncCartAfterAuth(queryClient: QueryClient): Promise<void> {
  const guestStore = useGuestCartStore.getState();
  if (guestStore.items.length > 0) {
    const mergePayload = guestStore.getMergePayload();
    try {
      const { data: mergedCart } = await api.post<CartDTO>(
        "/api/cart/merge/",
        mergePayload
      );
      useGuestCartStore.getState().clearCart();
      queryClient.setQueryData(CART_QUERY_KEY, mergedCart);
      return;
    } catch {
      await queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
      return;
    }
  }
  await queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
}

export function useLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: LoginRequestDTO): Promise<AuthResponseDTO> => {
      const { data } = await api.post<AuthResponseDTO>("/api/auth/login/", payload);
      useAuthStore.getState().setAuth(data.access, data.user);
      await syncCartAfterAuth(queryClient);
      return data;
    },
  });
}

export function useRegister() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: RegisterRequestDTO): Promise<AuthResponseDTO> => {
      const cleanPayload: RegisterRequestDTO = {
        email: payload.email.trim(),
        username: payload.username.trim(),
        password: payload.password,
        ...(payload.phone?.trim() ? { phone: payload.phone.trim() } : {}),
      };
      const { data } = await api.post<AuthResponseDTO>(
        "/api/auth/register/",
        cleanPayload
      );
      useAuthStore.getState().setAuth(data.access, data.user);
      await syncCartAfterAuth(queryClient);
      return data;
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (): Promise<void> => {
      try {
        const csrfToken = await getCsrfToken();
        await api.post(
          "/api/auth/logout/",
          {},
          {
            withCredentials: true,
            headers: { "X-CSRFToken": csrfToken },
          }
        );
      } finally {
        useAuthStore.getState().clearAuth();
        queryClient.removeQueries({ queryKey: CART_QUERY_KEY });
        queryClient.removeQueries({ queryKey: ["orders"] });
      }
    },
  });
}
