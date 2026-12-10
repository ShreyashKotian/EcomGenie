from __future__ import annotations

import uuid
from collections import OrderedDict
from typing import Any

from django.db import transaction
from django.db.models import Prefetch, QuerySet
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ReadOnlyModelViewSet

from apps.catalog.models import ProductVariant
from apps.core.throttling import EdgeScopedRateThrottle

from .models import Cart, CartItem, Order, OrderItem
from .permissions import IsOwner
from .serializers import (
    CartItemAddSerializer,
    CartItemUpdateSerializer,
    CartMergeSerializer,
    CartSerializer,
    CheckoutRequestSerializer,
    CouponValidateSerializer,
    OrderDetailSerializer,
    OrderSummarySerializer,
)
from .services import execute_checkout, preview_coupon_for_user

MAX_IDEMPOTENCY_KEY_LEN = 64


def _hydrate_cart(cart_id: uuid.UUID) -> Cart:
    items_prefetch = Prefetch(
        "items",
        queryset=CartItem.objects.select_related(
            "variant", "variant__product", "variant__product__category"
        ).order_by("variant__product__title", "variant__sku", "id"),
        to_attr="prefetched_items",
    )
    return Cart.objects.prefetch_related(items_prefetch).get(pk=cart_id)


class _BaseCartAPIView(APIView):
    permission_classes = [IsAuthenticated, IsOwner]
    throttle_classes: list[type] = []

    def _get_or_create_locked_cart(self, request: Request) -> Cart:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        locked_cart = Cart.objects.select_for_update().get(pk=cart.pk)
        self.check_object_permissions(request, locked_cart)
        return locked_cart

    def _cart_response(
        self, cart_id: uuid.UUID, http_status: int = status.HTTP_200_OK
    ) -> Response:
        hydrated = _hydrate_cart(cart_id)
        response = Response(CartSerializer(hydrated).data, status=http_status)
        response["Cache-Control"] = "no-store"
        return response


class CartDetailView(_BaseCartAPIView):
    """GET /api/cart/ — returns authenticated user's server-persisted CartDTO."""

    def get_queryset(self) -> QuerySet[Cart]:
        return Cart.objects.filter(user=self.request.user)

    def get(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        self.check_object_permissions(request, cart)
        return self._cart_response(cart.id, status.HTTP_200_OK)


class CartItemCreateView(_BaseCartAPIView):
    """POST /api/cart/items/ — upserts/increments an active variant capped by live stock."""

    def get_queryset(self) -> QuerySet[CartItem]:
        return CartItem.objects.filter(cart__user=self.request.user)

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = CartItemAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        variant_id: uuid.UUID = serializer.validated_data["variant_id"]
        requested_qty: int = serializer.validated_data["quantity"]

        with transaction.atomic():
            cart = self._get_or_create_locked_cart(request)
            variant = (
                ProductVariant.objects.select_related("product", "product__category")
                .filter(
                    pk=variant_id,
                    is_active=True,
                    product__is_active=True,
                    product__category__is_active=True,
                )
                .first()
            )
            if variant is None:
                raise ValidationError(
                    {"variant_id": ["Product variant is unavailable or inactive."]}
                )
            if variant.stock < 1:
                raise ValidationError(
                    {"quantity": ["Selected variant is currently out of stock."]}
                )

            existing = (
                CartItem.objects.select_related("cart", "cart__user")
                .filter(cart=cart, variant=variant)
                .first()
            )
            if existing is None:
                capped_qty = min(requested_qty, variant.stock)
                CartItem.objects.create(cart=cart, variant=variant, quantity=capped_qty)
                resp_status = status.HTTP_201_CREATED
            else:
                self.check_object_permissions(request, existing)
                capped_qty = min(existing.quantity + requested_qty, variant.stock)
                if existing.quantity != capped_qty:
                    existing.quantity = capped_qty
                    existing.save(update_fields=["quantity"])
                resp_status = status.HTTP_200_OK

            cart.save(update_fields=["updated_at"])

        return self._cart_response(cart.id, resp_status)


class CartItemDetailView(_BaseCartAPIView):
    """
    PATCH /api/cart/items/<uuid:item_id>/ — updates quantity validating 1 <= qty <= variant.stock.
    DELETE /api/cart/items/<uuid:item_id>/ — removes item from request.user's cart.
    """

    def get_queryset(self) -> QuerySet[CartItem]:
        return CartItem.objects.filter(cart__user=self.request.user).select_related(
            "cart",
            "cart__user",
            "variant",
            "variant__product",
            "variant__product__category",
        )

    def _get_owned_item(self, request: Request, item_id: uuid.UUID) -> CartItem:
        item = self.get_queryset().filter(pk=item_id).first()
        if item is None:
            raise NotFound("Cart item not found.")
        self.check_object_permissions(request, item)
        return item

    def patch(
        self, request: Request, item_id: uuid.UUID, *args: Any, **kwargs: Any
    ) -> Response:
        serializer = CartItemUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_qty: int = serializer.validated_data["quantity"]

        with transaction.atomic():
            item = self._get_owned_item(request, item_id)
            cart = Cart.objects.select_for_update().get(pk=item.cart_id)
            self.check_object_permissions(request, cart)

            variant = ProductVariant.objects.select_related(
                "product", "product__category"
            ).get(pk=item.variant_id)
            if (
                not variant.is_active
                or not variant.product.is_active
                or not variant.product.category.is_active
            ):
                raise ValidationError(
                    {"variant_id": ["Product variant is no longer active."]}
                )
            if variant.stock < 1:
                raise ValidationError(
                    {"quantity": ["Selected variant is currently out of stock."]}
                )
            if new_qty > variant.stock:
                raise ValidationError(
                    {
                        "quantity": [
                            f"Requested quantity exceeds available stock ({variant.stock})."
                        ]
                    }
                )

            if item.quantity != new_qty:
                item.quantity = new_qty
                item.save(update_fields=["quantity"])
            cart.save(update_fields=["updated_at"])

        return self._cart_response(cart.id, status.HTTP_200_OK)

    def delete(
        self, request: Request, item_id: uuid.UUID, *args: Any, **kwargs: Any
    ) -> Response:
        with transaction.atomic():
            item = self._get_owned_item(request, item_id)
            cart = Cart.objects.select_for_update().get(pk=item.cart_id)
            self.check_object_permissions(request, cart)
            item.delete()
            cart.save(update_fields=["updated_at"])

        return self._cart_response(cart.id, status.HTTP_200_OK)


class CartMergeView(_BaseCartAPIView):
    """
    POST /api/cart/merge/ — merges guest localStorage items into request.user's cart on login,
    skipping inactive/out-of-stock variants and clamping quantities to 1 <= qty <= variant.stock.
    """

    def get_queryset(self) -> QuerySet[Cart]:
        return Cart.objects.filter(user=self.request.user)

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = CartMergeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        incoming_items: list[dict[str, Any]] = serializer.validated_data["items"]

        aggregated: OrderedDict[uuid.UUID, int] = OrderedDict()
        for entry in incoming_items:
            vid: uuid.UUID = entry["variant_id"]
            aggregated[vid] = aggregated.get(vid, 0) + int(entry["quantity"])

        with transaction.atomic():
            cart = self._get_or_create_locked_cart(request)
            if aggregated:
                active_variants = {
                    v.id: v
                    for v in ProductVariant.objects.select_related(
                        "product", "product__category"
                    ).filter(
                        pk__in=list(aggregated.keys()),
                        is_active=True,
                        product__is_active=True,
                        product__category__is_active=True,
                        stock__gt=0,
                    )
                }
                existing_items = {
                    ci.variant_id: ci
                    for ci in CartItem.objects.select_related("cart", "cart__user").filter(
                        cart=cart, variant_id__in=list(active_variants.keys())
                    )
                }

                mutated = False
                for vid, guest_qty in aggregated.items():
                    variant = active_variants.get(vid)
                    if variant is None:
                        continue
                    existing = existing_items.get(vid)
                    if existing is None:
                        clamped_qty = min(guest_qty, variant.stock)
                        CartItem.objects.create(
                            cart=cart, variant=variant, quantity=clamped_qty
                        )
                        mutated = True
                    else:
                        self.check_object_permissions(request, existing)
                        clamped_qty = min(existing.quantity + guest_qty, variant.stock)
                        if existing.quantity != clamped_qty:
                            existing.quantity = clamped_qty
                            existing.save(update_fields=["quantity"])
                            mutated = True

                if mutated:
                    cart.save(update_fields=["updated_at"])

        return self._cart_response(cart.id, status.HTTP_200_OK)


class CouponValidateView(APIView):
    """
    POST /api/coupons/validate/ — read-only coupon preview against the authenticated
    user's live server cart subtotal (zero DB locks or redemptions).
    """

    permission_classes = [IsAuthenticated]
    throttle_classes: list[type] = []

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = CouponValidateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        preview = preview_coupon_for_user(
            user=request.user,
            code=serializer.validated_data["code"],
        )
        response = Response(preview, status=status.HTTP_200_OK)
        response["Cache-Control"] = "no-store"
        return response


class CheckoutView(APIView):
    """
    POST /api/checkout/ — throttled (10/min), lock-isolated atomic checkout.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [EdgeScopedRateThrottle]
    throttle_scope = "checkout"

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        raw_idem = request.headers.get("Idempotency-Key")
        idempotency_key = (raw_idem or "").strip() or None
        if idempotency_key is not None and len(idempotency_key) > MAX_IDEMPOTENCY_KEY_LEN:
            raise ValidationError(
                {
                    "idempotency_key": [
                        f"Idempotency-Key header must not exceed {MAX_IDEMPOTENCY_KEY_LEN} characters."
                    ]
                }
            )

        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order, payment_session = execute_checkout(
            user=request.user,
            shipping_address=serializer.validated_data["shipping_address"],
            coupon_code=serializer.validated_data.get("coupon_code") or "",
            raw_items=serializer.validated_data.get("items"),
            idempotency_key=idempotency_key,
        )
        response = Response(
            {
                "order": OrderDetailSerializer(order).data,
                "payment_session": payment_session,
            },
            status=status.HTTP_201_CREATED,
        )
        response["Cache-Control"] = "no-store"
        return response


class OrderViewSet(ReadOnlyModelViewSet):
    """
    GET /api/orders/ & GET /api/orders/<uuid:pk>/ — read-only user-scoped order history.
    """

    permission_classes = [IsAuthenticated, IsOwner]
    throttle_classes: list[type] = []

    def get_queryset(self) -> QuerySet[Order]:
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("payment", "coupon")
            .prefetch_related(
                Prefetch(
                    "items",
                    queryset=OrderItem.objects.order_by("sku_snapshot", "id"),
                )
            )
            .order_by("-created_at", "id")
        )

    def get_object(self) -> Order:
        try:
            return super().get_object()
        except Http404 as exc:
            raise NotFound("Order not found.") from exc

    def get_serializer_class(self):
        if self.action == "list":
            return OrderSummarySerializer
        return OrderDetailSerializer

    def finalize_response(
        self, request: Request, response: Response, *args: Any, **kwargs: Any
    ) -> Response:
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        return response
