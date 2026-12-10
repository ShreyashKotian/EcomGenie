import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { useAuthStore } from "../stores/authStore";
import type {
  OrderDetailDTO,
  OrderSummaryDTO,
  PaginatedResponse,
} from "../types/api";

export const ORDERS_QUERY_KEY = ["orders"] as const;

export function orderDetailQueryKey(orderId: string | undefined) {
  return ["orders", "detail", orderId] as const;
}

export function useOrders(page = 1) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const safePage = Math.max(1, Math.trunc(page));
  return useQuery({
    queryKey: ["orders", safePage],
    queryFn: async (): Promise<PaginatedResponse<OrderSummaryDTO>> => {
      const params = safePage > 1 ? { page: safePage } : {};
      const { data } = await api.get<PaginatedResponse<OrderSummaryDTO>>(
        "/api/orders/",
        { params }
      );
      return data;
    },
    enabled: Boolean(accessToken),
  });
}

export function useOrderDetail(orderId: string | undefined) {
  const accessToken = useAuthStore((state) => state.accessToken);
  return useQuery({
    queryKey: orderDetailQueryKey(orderId),
    queryFn: async (): Promise<OrderDetailDTO> => {
      const safeOrderId = encodeURIComponent(orderId ?? "");
      const { data } = await api.get<OrderDetailDTO>(
        `/api/orders/${safeOrderId}/`
      );
      return data;
    },
    enabled: Boolean(accessToken && orderId),
    refetchInterval: (q) => (q.state.data?.status === "PENDING" ? 3000 : false),
  });
}
