from __future__ import annotations

from decimal import Decimal

from rest_framework import serializers

from .models import Cart, CartItem

TWO_PLACES = Decimal("0.01")


class CartItemSerializer(serializers.ModelSerializer):
    """Line-item DTO inside CartDTO using live server-authoritative variant price & stock."""

    variant_id = serializers.UUIDField(read_only=True)
    product_title = serializers.CharField(
        source="variant.product.title", read_only=True
    )
    product_slug = serializers.CharField(source="variant.product.slug", read_only=True)
    primary_image_url = serializers.CharField(
        source="variant.product.primary_image_url", read_only=True
    )
    sku = serializers.CharField(source="variant.sku", read_only=True)
    size = serializers.CharField(source="variant.size", read_only=True)
    color = serializers.CharField(source="variant.color", read_only=True)
    unit_price = serializers.DecimalField(
        source="variant.price", max_digits=10, decimal_places=2, read_only=True
    )
    available_stock = serializers.SerializerMethodField()
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = (
            "id",
            "variant_id",
            "product_title",
            "product_slug",
            "primary_image_url",
            "sku",
            "size",
            "color",
            "unit_price",
            "available_stock",
            "quantity",
            "line_total",
        )
        read_only_fields = fields

    def get_available_stock(self, obj: CartItem) -> int:
        variant = obj.variant
        if (
            not variant.is_active
            or not variant.product.is_active
            or not variant.product.category.is_active
        ):
            return 0
        return variant.stock

    def get_line_total(self, obj: CartItem) -> str:
        total = (obj.variant.price * obj.quantity).quantize(TWO_PLACES)
        return f"{total:.2f}"


class CartSerializer(serializers.ModelSerializer):
    """Server-persisted CartDTO (CONTRACTS.md §5.3)."""

    subtotal_amount = serializers.SerializerMethodField()
    items = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ("id", "updated_at", "subtotal_amount", "items")
        read_only_fields = fields

    def _get_ordered_items(self, obj: Cart) -> list[CartItem]:
        prefetched = getattr(obj, "prefetched_items", None)
        if prefetched is not None:
            return list(prefetched)
        return list(
            obj.items.select_related(
                "variant", "variant__product", "variant__product__category"
            ).order_by("variant__product__title", "variant__sku", "id")
        )

    def get_subtotal_amount(self, obj: Cart) -> str:
        items = self._get_ordered_items(obj)
        subtotal = sum(
            (item.variant.price * item.quantity for item in items),
            Decimal("0.00"),
        ).quantize(TWO_PLACES)
        return f"{subtotal:.2f}"

    def get_items(self, obj: Cart) -> list[dict]:
        items = self._get_ordered_items(obj)
        return CartItemSerializer(items, many=True).data


class CartItemAddSerializer(serializers.Serializer):
    """Input payload for POST /api/cart/items/."""

    variant_id = serializers.UUIDField(required=True)
    quantity = serializers.IntegerField(min_value=1, required=True)


class CartItemUpdateSerializer(serializers.Serializer):
    """Input payload for PATCH /api/cart/items/<uuid:item_id>/."""

    quantity = serializers.IntegerField(min_value=1, required=True)


class CartMergeSerializer(serializers.Serializer):
    """Input payload for POST /api/cart/merge/."""

    items = CartItemAddSerializer(many=True, allow_empty=True, max_length=100)
