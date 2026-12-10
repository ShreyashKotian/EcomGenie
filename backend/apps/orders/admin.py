from __future__ import annotations

from django.contrib import admin
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.admin import TabularInline as UnfoldTabularInline
from unfold.contrib.filters.admin import RangeDateFilter, RangeNumericFilter
from unfold.decorators import display

from .models import Coupon, CouponRedemption, Order, OrderItem


@admin.register(Coupon)
class CouponAdmin(UnfoldModelAdmin):
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True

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
    list_filter = (
        "discount_type",
        "is_active",
        "single_use_per_user",
        ("discount_value", RangeNumericFilter),
        ("valid_until", RangeDateFilter),
    )
    search_fields = ("code",)
    readonly_fields = ("id", "times_used")


class OrderItemInline(UnfoldTabularInline):
    model = OrderItem
    extra = 0
    tab = True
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
class OrderAdmin(UnfoldModelAdmin):
    inlines = [OrderItemInline]
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True
    list_select_related = ("user", "coupon")

    list_display = (
        "order_number",
        "user",
        "status_badge",
        "total_inr",
        "currency",
        "expires_at",
        "created_at",
    )
    list_filter = (
        "status",
        "currency",
        ("total_amount", RangeNumericFilter),
        ("created_at", RangeDateFilter),
    )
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

    @display(
        description="Status",
        ordering="status",
        label={
            Order.Status.PAID: "success",
            Order.Status.PENDING: "warning",
            Order.Status.FAILED: "danger",
            Order.Status.CANCELLED: "danger",
            Order.Status.SHIPPED: "info",
            Order.Status.REFUNDED: "info",
        },
    )
    def status_badge(self, obj: Order) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    @display(description="Total (INR)", ordering="total_amount")
    def total_inr(self, obj: Order) -> str:
        return f"₹{obj.total_amount:,.2f}"


@admin.register(CouponRedemption)
class CouponRedemptionAdmin(UnfoldModelAdmin):
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True
    list_select_related = ("coupon", "user", "order")

    list_display = (
        "coupon",
        "user",
        "order",
        "is_single_use_coupon",
        "redeemed_at",
    )
    list_filter = (
        "is_single_use_coupon",
        ("redeemed_at", RangeDateFilter),
    )
    search_fields = ("coupon__code", "user__email", "order__order_number")
    readonly_fields = ("id", "redeemed_at")
    raw_id_fields = ("coupon", "user", "order")
