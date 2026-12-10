from __future__ import annotations

import hashlib
import logging
from typing import Any

from django.db import IntegrityError, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import CartItem, Order

from .models import Payment, WebhookEvent
from .providers import (
    PaymentGatewayError,
    RazorpayProvider,
    StripeProvider,
    WebhookVerificationError,
)

logger = logging.getLogger(__name__)

MAX_WEBHOOK_BYTES = 65_536


class _WebhookPayloadMismatch(Exception):
    """Internal rollback signal when capture payload mismatches Payment amount/currency/status."""


def _error_response(code: str, message: str, http_status: int) -> Response:
    return Response(
        {"error": {"code": code, "message": message, "fields": {}}},
        status=http_status,
    )


def _read_bounded_raw_body(request: Request) -> tuple[bytes | None, Response | None]:
    django_request = getattr(request, "_request", request)
    raw_cl = django_request.META.get("CONTENT_LENGTH")
    if raw_cl not in (None, ""):
        try:
            content_length = int(raw_cl)
        except (TypeError, ValueError):
            return None, _error_response(
                "validation_error",
                "Invalid Content-Length header on webhook request.",
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )
        if content_length < 0 or content_length > MAX_WEBHOOK_BYTES:
            return None, _error_response(
                "validation_error",
                "Webhook payload exceeds 64 KB maximum size.",
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )

    if hasattr(django_request, "_body") and django_request._body is not None:
        raw_body = django_request._body
    else:
        raw_body = django_request.read(MAX_WEBHOOK_BYTES + 1)

    if len(raw_body) > MAX_WEBHOOK_BYTES:
        return None, _error_response(
            "validation_error",
            "Webhook payload exceeds 64 KB maximum size.",
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    return bytes(raw_body), None


def _handle_razorpay_webhook(request: Request) -> Response:
    raw_body, size_error = _read_bounded_raw_body(request)
    if size_error is not None:
        return size_error
    assert raw_body is not None

    signature = request.headers.get("X-Razorpay-Signature", "")
    provider = RazorpayProvider()
    try:
        event = provider.verify_webhook(raw_body, signature)
    except WebhookVerificationError as exc:
        return _error_response("validation_error", str(exc), status.HTTP_400_BAD_REQUEST)

    event_id = hashlib.sha256(raw_body).hexdigest()
    event_type = str(event.get("event") or "").strip()
    payload = event.get("payload")
    if not isinstance(payload, dict):
        payload = {}

    payment_entity = (payload.get("payment") or {}).get("entity") or {}
    order_entity = (payload.get("order") or {}).get("entity") or {}
    refund_entity = (payload.get("refund") or {}).get("entity") or {}

    if not isinstance(payment_entity, dict):
        payment_entity = {}
    if not isinstance(order_entity, dict):
        order_entity = {}
    if not isinstance(refund_entity, dict):
        refund_entity = {}

    provider_order_id = str(
        payment_entity.get("order_id") or order_entity.get("id") or ""
    ).strip()
    provider_payment_id = str(
        payment_entity.get("id") or refund_entity.get("payment_id") or ""
    ).strip()

    late_capture_target: tuple[Any, Any, str, str, int] | None = None

    try:
        with transaction.atomic():
            payment: Payment | None = None
            if provider_order_id:
                payment = (
                    Payment.objects.select_for_update()
                    .select_related("order")
                    .filter(
                        provider=Payment.Provider.RAZORPAY,
                        provider_order_id=provider_order_id,
                    )
                    .first()
                )
            elif provider_payment_id:
                payment = (
                    Payment.objects.select_for_update()
                    .select_related("order")
                    .filter(
                        provider=Payment.Provider.RAZORPAY,
                        provider_payment_id=provider_payment_id,
                    )
                    .first()
                )

            try:
                with transaction.atomic():
                    WebhookEvent.objects.create(
                        payment=payment,
                        provider=Payment.Provider.RAZORPAY,
                        event_id=event_id,
                        event_type=event_type[:64],
                    )
            except IntegrityError:
                return Response({"status": "ok"}, status=status.HTTP_200_OK)

            if payment is None:
                logger.warning(
                    "Razorpay webhook %s (%s) could not match any Payment record.",
                    event_type,
                    provider_order_id or provider_payment_id,
                )
                return Response({"status": "ok"}, status=status.HTTP_200_OK)

            order = Order.objects.select_for_update().get(pk=payment.order_id)

            if event_type in ("payment.captured", "order.paid"):
                if payment_entity:
                    entity_status = str(payment_entity.get("status") or "").lower()
                    entity_amount = payment_entity.get("amount")
                    entity_currency = str(payment_entity.get("currency") or "").upper()
                    if entity_status != "captured":
                        raise _WebhookPayloadMismatch(
                            f"Expected payment status 'captured', got '{entity_status}'."
                        )
                    if entity_amount != payment.amount_minor:
                        raise _WebhookPayloadMismatch(
                            "Captured payment amount does not match Payment.amount_minor."
                        )
                    if entity_currency != payment.currency.upper():
                        raise _WebhookPayloadMismatch(
                            "Captured payment currency does not match Payment.currency."
                        )
                elif order_entity:
                    order_status_val = str(order_entity.get("status") or "").lower()
                    order_amount = order_entity.get(
                        "amount_paid", order_entity.get("amount")
                    )
                    order_currency = str(order_entity.get("currency") or "").upper()
                    if order_status_val != "paid":
                        raise _WebhookPayloadMismatch(
                            f"Expected order status 'paid', got '{order_status_val}'."
                        )
                    if order_amount != payment.amount_minor:
                        raise _WebhookPayloadMismatch(
                            "Order paid amount does not match Payment.amount_minor."
                        )
                    if order_currency != payment.currency.upper():
                        raise _WebhookPayloadMismatch(
                            "Order paid currency does not match Payment.currency."
                        )
                else:
                    raise _WebhookPayloadMismatch(
                        "Capture webhook missing payment/order entity."
                    )

                if provider_payment_id and not payment.provider_payment_id:
                    payment.provider_payment_id = provider_payment_id
                    payment.save(update_fields=["provider_payment_id", "updated_at"])

                if order.status == Order.Status.CANCELLED:
                    if payment.status == Payment.Status.REFUNDED:
                        return Response({"status": "ok"}, status=status.HTTP_200_OK)
                    refund_pay_id = provider_payment_id or payment.provider_payment_id
                    late_capture_target = (
                        payment.pk,
                        order.pk,
                        order.order_number,
                        refund_pay_id,
                        payment.amount_minor,
                    )
                elif (
                    payment.status == Payment.Status.SUCCEEDED
                    or order.status == Order.Status.PAID
                ):
                    return Response({"status": "ok"}, status=status.HTTP_200_OK)
                elif order.status == Order.Status.PENDING:
                    payment.status = Payment.Status.SUCCEEDED
                    if provider_payment_id:
                        payment.provider_payment_id = provider_payment_id
                    payment.save(
                        update_fields=["status", "provider_payment_id", "updated_at"]
                    )
                    order.status = Order.Status.PAID
                    order.save(update_fields=["status", "updated_at"])
                    CartItem.objects.filter(cart__user_id=order.user_id).delete()

            elif event_type == "payment.failed":
                if (
                    order.status == Order.Status.PENDING
                    and payment.status == Payment.Status.CREATED
                ):
                    payment.status = Payment.Status.FAILED
                    if provider_payment_id and not payment.provider_payment_id:
                        payment.provider_payment_id = provider_payment_id
                    payment.save(
                        update_fields=["status", "provider_payment_id", "updated_at"]
                    )
                logger.warning(
                    "Razorpay payment.failed for order %s; keeping order PENDING and stock reserved.",
                    order.order_number,
                )

            elif event_type == "refund.processed":
                if payment.status != Payment.Status.REFUNDED:
                    payment.status = Payment.Status.REFUNDED
                    payment.save(update_fields=["status", "updated_at"])
                if order.status != Order.Status.REFUNDED:
                    order.status = Order.Status.REFUNDED
                    order.save(update_fields=["status", "updated_at"])

    except _WebhookPayloadMismatch as exc:
        logger.error("Razorpay webhook payload mismatch: %s", exc)
        return _error_response("validation_error", str(exc), status.HTTP_400_BAD_REQUEST)

    if late_capture_target is not None:
        payment_pk, order_pk, order_number, refund_pay_id, amount_minor = (
            late_capture_target
        )
        logger.critical(
            "Late capture received on CANCELLED order %s (payment %s); initiating automated refund.",
            order_number,
            refund_pay_id,
        )
        try:
            provider.refund_payment(refund_pay_id, amount_minor=amount_minor)
        except PaymentGatewayError as exc:
            logger.critical(
                "Automated refund failed for late capture on order %s: %s",
                order_number,
                exc,
            )
            WebhookEvent.objects.filter(
                provider=Payment.Provider.RAZORPAY, event_id=event_id
            ).delete()
            return _error_response(
                "bad_gateway",
                "Failed to refund late capture on cancelled order.",
                status.HTTP_502_BAD_GATEWAY,
            )

        with transaction.atomic():
            locked_payment = Payment.objects.select_for_update().get(pk=payment_pk)
            locked_order = Order.objects.select_for_update().get(pk=order_pk)
            locked_payment.status = Payment.Status.REFUNDED
            locked_payment.save(update_fields=["status", "updated_at"])
            locked_order.status = Order.Status.REFUNDED
            locked_order.save(update_fields=["status", "updated_at"])

    return Response({"status": "ok"}, status=status.HTTP_200_OK)


def _handle_stripe_webhook(request: Request) -> Response:
    raw_body, size_error = _read_bounded_raw_body(request)
    if size_error is not None:
        return size_error
    assert raw_body is not None

    signature = request.headers.get("Stripe-Signature", "")
    if not signature:
        return _error_response(
            "validation_error",
            "Missing Stripe-Signature header.",
            status.HTTP_400_BAD_REQUEST,
        )

    provider = StripeProvider()
    try:
        provider.verify_webhook(raw_body, signature)
    except NotImplementedError as exc:
        return _error_response("not_implemented", str(exc), status.HTTP_501_NOT_IMPLEMENTED)
    except WebhookVerificationError as exc:
        return _error_response("validation_error", str(exc), status.HTTP_400_BAD_REQUEST)

    return Response({"status": "ok"}, status=status.HTTP_200_OK)


@method_decorator(csrf_exempt, name="dispatch")
class RazorpayWebhookView(APIView):
    """POST /api/payments/webhook/razorpay/ — signature-verified Razorpay webhook receiver."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return _handle_razorpay_webhook(request)


@method_decorator(csrf_exempt, name="dispatch")
class StripeWebhookView(APIView):
    """POST /api/payments/webhook/stripe/ — Stripe webhook endpoint slot."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return _handle_stripe_webhook(request)


@method_decorator(csrf_exempt, name="dispatch")
class WebhookRouterView(APIView):
    """POST /api/payments/webhook/ — XOR compatibility router (Stripe-Signature vs X-Razorpay-Signature)."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        has_stripe = bool((request.headers.get("Stripe-Signature") or "").strip())
        has_razorpay = bool((request.headers.get("X-Razorpay-Signature") or "").strip())

        if has_stripe == has_razorpay:
            return _error_response(
                "validation_error",
                "Provide exactly one of Stripe-Signature or X-Razorpay-Signature.",
                status.HTTP_400_BAD_REQUEST,
            )

        if has_razorpay:
            return _handle_razorpay_webhook(request)
        return _handle_stripe_webhook(request)
