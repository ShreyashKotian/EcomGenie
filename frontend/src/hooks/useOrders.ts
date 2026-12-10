import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { useAuthStore } from "../stores/authStore";
import type { OrderSummaryDTO, PaginatedResponse } from "../types/api";

export function useOrders(page = 1) {
  const accessToken = useAuthStore((state) => state.accessToken);
  return useQuery({
    queryKey: ["orders", page],
    queryFn: async (): Promise<PaginatedResponse<OrderSummaryDTO>> => {
      const params = page > 1 ? { page } : {};
      const { data } = await api.get<PaginatedResponse<OrderSummaryDTO>>(
        "/api/orders/",
        { params }
      );
      return data;
    },
    enabled: Boolean(accessToken),
  });
}
