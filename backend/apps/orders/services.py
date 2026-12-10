from __future__ import annotations

import logging
import secrets
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError

from apps.catalog.models import ProductVariant
from apps.payments.models import Payment
from apps.payments.providers import (
    PaymentGatewayError,
    get_payment_provider,
    to_minor_units,
)

from .models import Cart, CartItem, Coupon, CouponRedemption, Order, OrderItem

logger = logging.getLogger(__name__)

TWO_PLACES = Decimal("0.01")
MIN_GATEWAY_MINOR_UNITS = 100  # Minimum 100 paise / cents (>= 1.00 major unit)
RESERVATION_TTL_MINUTES = 15


class ConflictError(APIException):
    """HTTP 409 Conflict normalized via apps.core.exceptions.custom_exception_handler."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Insufficient stock for one or more requested items."
    default_code = "conflict"


class BadGatewayError(APIException):
    """HTTP 502 Bad Gateway normalized via apps.core.exceptions.custom_exception_handler."""

    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "Upstream payment gateway error."
    default_code = "bad_gateway"


def _generate_order_number(now: datetime) -> str:
    return f"ORD-{now.strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"


def calculate_coupon_discount(
    coupon: Coupon, subtotal: Decimal
) -> tuple[Decimal, Decimal]:
    """Compute server-authoritative discount and clamped total from DB Coupon + subtotal."""
    subtotal = subtotal.quantize(TWO_PLACES)
    if coupon.discount_type == Coupon.DiscountType.PERCENT:
        raw_discount = (subtotal * coupon.discount_value / Decimal("100")).quantize(
            TWO_PLACES, rounding=ROUND_HALF_UP
        )
    else:
        raw_discount = coupon.discount_value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    discount_amount = min(subtotal, max(Decimal("0.00"), raw_discount)).quantize(
        TWO_PLACES
    )
    total_after_discount = max(
        Decimal("0.00"), (subtotal - discount_amount).quantize(TWO_PLACES)
    )
    return discount_amount, total_after_discount


def _validate_coupon_rules(
    coupon: Coupon | None,
    *,
    user: Any,
    subtotal: Decimal,
    now: datetime,
    field_name: str,
) -> Coupon:
    if coupon is None:
        raise ValidationError({field_name: ["Invalid or inactive coupon code."]})
    if not (coupon.valid_from <= now <= coupon.valid_until):
        raise ValidationError(
            {field_name: ["This coupon is expired or not yet active."]}
        )
    if subtotal < coupon.min_order_amount:
        raise ValidationError(
            {
                field_name: [
                    f"Order subtotal must be at least {coupon.min_order_amount:.2f} to use this coupon."
                ]
            }
        )
    if (
        coupon.max_total_uses is not None
        and coupon.times_used >= coupon.max_total_uses
    ):
        raise ValidationError(
            {field_name: ["This coupon has reached its maximum usage limit."]}
        )
    if coupon.single_use_per_user and CouponRedemption.objects.filter(
        coupon=coupon, user=user
    ).exists():
        raise ValidationError(
            {field_name: ["You have already redeemed this coupon."]}
        )
    return coupon


def preview_coupon_for_user(user: Any, code: str) -> dict[str, str]:
    """
    Read-only coupon preview computed against the user's live server cart subtotal.
    Acquires zero DB locks and creates zero redemptions.
    """
    normalized_code = code.strip()
    now = timezone.now()

    cart = Cart.objects.filter(user=user).first()
    if cart is None:
        subtotal = Decimal("0.00")
    else:
        cart_items = CartItem.objects.filter(cart=cart).select_related("variant")
        subtotal = sum(
            (item.variant.price * item.quantity for item in cart_items),
            Decimal("0.00"),
        ).quantize(TWO_PLACES)

    coupon = (
        Coupon.objects.filter(code__iexact=normalized_code, is_active=True)
        .order_by("pk")
        .first()
    )
    coupon = _validate_coupon_rules(
        coupon,
        user=user,
        subtotal=subtotal,
        now=now,
        field_name="code",
    )
    discount_amount, total_after_discount = calculate_coupon_discount(coupon, subtotal)
    return {
        "code": coupon.code,
        "discount_type": coupon.discount_type,
        "discount_value": f"{coupon.discount_value:.2f}",
        "discount_amount": f"{discount_amount:.2f}",
        "total_after_discount": f"{total_after_discount:.2f}",
    }


def _build_payment_session_dict(order: Order) -> dict[str, Any] | None:
    if order.total_amount == Decimal("0.00") and order.status == Order.Status.PAID:
        return None
    try:
        payment = order.payment
    except ObjectDoesNotExist:
        return None

    session: dict[str, Any] = {
        "provider": payment.provider,
        "provider_order_id": payment.provider_order_id,
        "amount_minor": payment.amount_minor,
        "currency": payment.currency,
    }
    if payment.provider == Payment.Provider.RAZORPAY:
        session["razorpay_key_id"] = settings.RAZORPAY_KEY_ID
    return session


def release_pending_order_atomic(
    order_id: uuid.UUID,
    *,
    clear_idempotency_key: bool = False,
    require_expired_before: datetime | None = None,
) -> bool:
    """
    Atomically cancel a PENDING order, restore ProductVariant stock in deterministic
    ascending variant_id order, and safely release any CouponRedemption without underflow.
    Returns True if the order transitioned from PENDING -> CANCELLED, False otherwise.
    """
    with transaction.atomic():
        filters: dict[str, Any] = {
            "pk": order_id,
            "status": Order.Status.PENDING,
        }
        if require_expired_before is not None:
            filters["expires_at__lt"] = require_expired_before

        locked_order = (
            Order.objects.select_for_update(skip_locked=True)
            .filter(**filters)
            .first()
        )
        if locked_order is None:
            return False

        items = list(locked_order.items.order_by("variant_id"))
        variant_ids = sorted({item.variant_id for item in items})
        if variant_ids:
            locked_variants = {
                v.pk: v
                for v in ProductVariant.objects.select_for_update(of=("self",))
                .filter(pk__in=variant_ids)
                .order_by("pk")
            }
            for item in items:
                if item.variant_id in locked_variants:
                    ProductVariant.objects.filter(pk=item.variant_id).update(
                        stock=F("stock") + item.quantity
                    )

        deleted_count, _ = CouponRedemption.objects.filter(
            order=locked_order
        ).delete()
        if deleted_count > 0 and locked_order.coupon_id is not None:
            Coupon.objects.filter(
                pk=locked_order.coupon_id, times_used__gte=1
            ).update(times_used=F("times_used") - 1)

        locked_order.status = Order.Status.CANCELLED
        update_fields = ["status", "updated_at"]
        if clear_idempotency_key:
            locked_order.idempotency_key = None
            update_fields.append("idempotency_key")
        locked_order.save(update_fields=update_fields)
        return True


def _load_order_for_response(order_id: uuid.UUID) -> Order:
    return (
        Order.objects.select_related("payment", "coupon")
        .prefetch_related("items")
        .get(pk=order_id)
    )


def execute_checkout(
    *,
    user: Any,
    shipping_address: dict[str, Any],
    coupon_code: str = "",
    raw_items: list[dict[str, Any]] | None = None,
    idempotency_key: str | None = None,
) -> tuple[Order, dict[str, Any] | None]:
    """
    3-Phase Lock-Isolated Atomic Checkout:
    Phase A: Fast atomic DB reservation (Cart -> sorted ProductVariants -> Coupon -> Order).
    Phase B: External PaymentProvider call strictly outside DB row locks.
    Phase C: Persist Payment(CREATED) or run deterministic compensating rollback -> 502.
    """
    normalized_coupon_code = (coupon_code or "").strip()
    requested_from_payload: OrderedDict[uuid.UUID, int] | None = None
    if raw_items is not None:
        requested_from_payload = OrderedDict()
        for entry in raw_items:
            vid = entry["variant_id"]
            requested_from_payload[vid] = requested_from_payload.get(vid, 0) + int(
                entry["quantity"]
            )

    order: Order | None = None
    is_replay = False
    is_zero_total = False

    # Ensure Cart row exists before acquiring FOR UPDATE lock
    Cart.objects.get_or_create(user=user)

    # ── Phase A: Atomic Reservation (zero external HTTP) ──────────────────────
    with transaction.atomic():
        cart = Cart.objects.select_for_update().get(user=user)

        if idempotency_key is not None:
            existing_order = (
                Order.objects.select_related("payment", "coupon")
                .prefetch_related("items")
                .filter(user=user, idempotency_key=idempotency_key)
                .first()
            )
            if existing_order is not None:
                if (
                    existing_order.status == Order.Status.PENDING
                    and existing_order.total_amount > Decimal("0.00")
                    and _build_payment_session_dict(existing_order) is None
                ):
                    raise ConflictError(
                        "Order with this Idempotency-Key is currently being initialized."
                    )
                order = existing_order
                is_replay = True

        if not is_replay:
            if requested_from_payload is not None:
                requested_map = requested_from_payload
            else:
                cart_items = list(
                    CartItem.objects.filter(cart=cart).order_by("variant_id")
                )
                if not cart_items:
                    raise ValidationError({"items": ["Your cart is empty."]})
                requested_map = OrderedDict(
                    (ci.variant_id, ci.quantity) for ci in cart_items
                )

            if not requested_map:
                raise ValidationError({"items": ["At least one item is required."]})

            sorted_variant_ids = sorted(requested_map.keys())
            locked_variants = list(
                ProductVariant.objects.select_for_update(of=("self",))
                .select_related("product", "product__category")
                .filter(pk__in=sorted_variant_ids)
                .order_by("pk")
            )
            variants_by_id = {v.pk: v for v in locked_variants}

            if len(variants_by_id) != len(sorted_variant_ids):
                raise ValidationError(
                    {"items": ["One or more requested product variants do not exist."]}
                )

            for vid in sorted_variant_ids:
                variant = variants_by_id[vid]
                qty = requested_map[vid]
                if (
                    not variant.is_active
                    or not variant.product.is_active
                    or not variant.product.category.is_active
                ):
                    raise ValidationError(
                        {"items": [f"Variant {variant.sku} is no longer available."]}
                    )
                if variant.stock < qty:
                    raise ConflictError(
                        f"Insufficient stock for {variant.sku}. Available: {variant.stock}."
                    )

            subtotal_amount = sum(
                (variants_by_id[vid].price * requested_map[vid] for vid in sorted_variant_ids),
                Decimal("0.00"),
            ).quantize(TWO_PLACES)

            for vid in sorted_variant_ids:
                ProductVariant.objects.filter(pk=vid).update(
                    stock=F("stock") - requested_map[vid]
                )

            now = timezone.now()
            coupon: Coupon | None = None
            discount_amount = Decimal("0.00")
            total_amount = subtotal_amount

            if normalized_coupon_code:
                coupon = (
                    Coupon.objects.select_for_update(of=("self",))
                    .filter(code__iexact=normalized_coupon_code, is_active=True)
                    .order_by("pk")
                    .first()
                )
                coupon = _validate_coupon_rules(
                    coupon,
                    user=user,
                    subtotal=subtotal_amount,
                    now=now,
                    field_name="coupon_code",
                )
                discount_amount, total_amount = calculate_coupon_discount(
                    coupon, subtotal_amount
                )
                Coupon.objects.filter(pk=coupon.pk).update(
                    times_used=F("times_used") + 1
                )

            is_zero_total = total_amount == Decimal("0.00")
            if not is_zero_total:
                amount_minor = to_minor_units(total_amount)
                if amount_minor < MIN_GATEWAY_MINOR_UNITS:
                    raise ValidationError(
                        {
                            "coupon_code": [
                                "Payable order total must be at least 1.00 (100 minor units) or 0.00."
                            ]
                        }
                    )

            order_status = Order.Status.PAID if is_zero_total else Order.Status.PENDING
            expires_at = (
                now
                if is_zero_total
                else now + timedelta(minutes=RESERVATION_TTL_MINUTES)
            )

            order = Order.objects.create(
                user=user,
                order_number=_generate_order_number(now),
                status=order_status,
                coupon=coupon,
                subtotal_amount=subtotal_amount,
                discount_amount=discount_amount,
                total_amount=total_amount,
                currency=settings.STORE_CURRENCY.upper(),
                shipping_address=dict(shipping_address),
                idempotency_key=idempotency_key,
                expires_at=expires_at,
            )

            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        variant=variants_by_id[vid],
                        sku_snapshot=variants_by_id[vid].sku,
                        title_snapshot=variants_by_id[vid].product.title,
                        unit_price_snapshot=variants_by_id[vid].price,
                        quantity=requested_map[vid],
                    )
                    for vid in sorted_variant_ids
                ]
            )

            if coupon is not None:
                try:
                    with transaction.atomic():
                        CouponRedemption.objects.create(
                            coupon=coupon,
                            user=user,
                            order=order,
                            is_single_use_coupon=coupon.single_use_per_user,
                        )
                except IntegrityError as exc:
                    raise ValidationError(
                        {"coupon_code": ["You have already redeemed this coupon."]}
                    ) from exc

            if is_zero_total:
                CartItem.objects.filter(cart=cart).delete()

    assert order is not None

    if is_replay:
        return order, _build_payment_session_dict(order)

    if is_zero_total:
        return _load_order_for_response(order.pk), None

    # ── Phase B: External Gateway Call (Strictly Outside DB Row Locks) ────────
    try:
        provider = get_payment_provider()
        session = provider.create_payment_session(order)
    except (PaymentGatewayError, Exception) as exc:
        logger.error(
            "Phase B payment session creation failed for order %s: %s",
            order.order_number,
            exc,
        )
        release_pending_order_atomic(order.pk, clear_idempotency_key=True)
        raise BadGatewayError("Payment gateway failed to create payment session.") from exc

    # ── Phase C: Persist Payment(CREATED) ─────────────────────────────────────
    try:
        with transaction.atomic():
            Payment.objects.create(
                order=order,
                provider=session.provider,
                provider_order_id=session.provider_order_id,
                amount_minor=session.amount_minor,
                currency=session.currency,
                status=Payment.Status.CREATED,
            )
    except Exception as exc:
        logger.error(
            "Phase C payment persistence failed for order %s: %s",
            order.order_number,
            exc,
        )
        release_pending_order_atomic(order.pk, clear_idempotency_key=True)
        raise BadGatewayError("Failed to record payment session.") from exc

    return _load_order_for_response(order.pk), session.to_dict()
