import type { OrderStatus } from "../types/api";

const STATUS_BADGE_CLASS: Record<OrderStatus, string> = {
  PAID: "badge badge-in-stock",
  SHIPPED: "badge badge-in-stock",
  PENDING: "badge badge-warning",
  FAILED: "badge badge-out-stock",
  CANCELLED: "badge badge-out-stock",
  REFUNDED: "badge badge-neutral",
};

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  return (
    <span className={STATUS_BADGE_CLASS[status] ?? "badge badge-neutral"}>
      {status}
    </span>
  );
}
