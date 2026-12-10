from __future__ import annotations

import logging

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.orders.models import Order
from apps.orders.services import release_pending_order_atomic
from apps.payments.models import Payment
from apps.payments.providers import PaymentGatewayError, get_payment_provider

logger = logging.getLogger(__name__)


def _is_gateway_order_settled(provider_payload: dict) -> bool:
    order_data = provider_payload.get("order") or {}
    if str(order_data.get("status") or "").lower() == "paid":
        return True
    payments_data = provider_payload.get("payments") or {}
    items = payments_data.get("items") or []
    for item in items:
        if isinstance(item, dict) and str(item.get("status") or "").lower() == "captured":
            return True
    return False


class Command(BaseCommand):
    help = (
        "Expire stale PENDING orders past expires_at, releasing reserved stock "
        "in deterministic ascending variant_id order and reverting coupon redemptions."
    )

    def handle(self, *args, **options):
        now = timezone.now()
        candidate_ids = list(
            Order.objects.filter(
                status=Order.Status.PENDING,
                expires_at__lt=now,
            )
            .order_by("expires_at", "id")
            .values_list("id", flat=True)
        )

        cancelled_count = 0
        skipped_count = 0

        for order_id in candidate_ids:
            # Inspect payment outside any DB row locks
            order = (
                Order.objects.select_related("payment")
                .filter(pk=order_id, status=Order.Status.PENDING, expires_at__lt=now)
                .first()
            )
            if order is None:
                continue

            payment = getattr(order, "payment", None)
            if payment is not None and payment.provider == Payment.Provider.RAZORPAY:
                try:
                    provider = get_payment_provider(payment.provider)
                    gateway_state = provider.fetch_order_or_payments(
                        payment.provider_order_id
                    )
                except (PaymentGatewayError, NotImplementedError, Exception) as exc:
                    logger.warning(
                        "Skipping TTL expiration for order %s due to gateway status check failure: %s",
                        order.order_number,
                        exc,
                    )
                    skipped_count += 1
                    continue

                if _is_gateway_order_settled(gateway_state):
                    logger.info(
                        "Skipping TTL expiration for order %s; gateway reports payment captured/paid.",
                        order.order_number,
                    )
                    skipped_count += 1
                    continue

            if release_pending_order_atomic(order.pk, require_expired_before=now):
                cancelled_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Expired {cancelled_count} stale pending order(s); skipped {skipped_count}."
            )
        )
