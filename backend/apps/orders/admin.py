from django.contrib import admin

from .models import Coupon, CouponRedemption, Order, OrderItem


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "discount_type",
        "discount_value",
        "min_order_amount",
        "times_used",
        "max_total_uses",
        "single_use_per_user",
        "is_active",
        "valid_until",
    )
    list_filter = ("discount_type", "is_active", "single_use_per_user")
    search_fields = ("code",)
    readonly_fields = ("id", "times_used")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "id",
        "variant",
        "sku_snapshot",
        "title_snapshot",
        "unit_price_snapshot",
        "quantity",
    )
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [OrderItemInline]
    list_display = (
        "order_number",
        "user",
        "status",
        "total_amount",
        "currency",
        "expires_at",
        "created_at",
    )
    list_filter = ("status", "currency", "created_at")
    search_fields = ("order_number", "user__email", "idempotency_key")
    readonly_fields = (
        "id",
        "order_number",
        "user",
        "coupon",
        "subtotal_amount",
        "discount_amount",
        "total_amount",
        "currency",
        "shipping_address",
        "idempotency_key",
        "expires_at",
        "created_at",
        "updated_at",
    )


@admin.register(CouponRedemption)
class CouponRedemptionAdmin(admin.ModelAdmin):
    list_display = (
        "coupon",
        "user",
        "order",
        "is_single_use_coupon",
        "redeemed_at",
    )
    list_filter = ("is_single_use_coupon", "redeemed_at")
    search_fields = ("coupon__code", "user__email", "order__order_number")
    readonly_fields = ("id", "redeemed_at")
    raw_id_fields = ("coupon", "user", "order")
