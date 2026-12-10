from __future__ import annotations

from decimal import Decimal

from django.contrib import admin
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.contrib.filters.admin import RangeDateFilter, RangeNumericFilter
from unfold.decorators import display

from .models import Payment, WebhookEvent


@admin.register(Payment)
class PaymentAdmin(UnfoldModelAdmin):
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True
    list_select_related = ("order",)

    list_display = (
        "provider_order_id",
        "order",
        "provider",
        "amount_inr",
        "currency",
        "status_badge",
        "created_at",
    )
    list_filter = (
        "provider",
        "status",
        "currency",
        ("amount_minor", RangeNumericFilter),
        ("created_at", RangeDateFilter),
    )
    search_fields = (
        "provider_order_id",
        "provider_payment_id",
        "order__order_number",
    )
    readonly_fields = ("id", "created_at", "updated_at")
    raw_id_fields = ("order",)

    @display(
        description="Status",
        ordering="status",
        label={
            Payment.Status.SUCCEEDED: "success",
            Payment.Status.CREATED: "warning",
            Payment.Status.FAILED: "danger",
            Payment.Status.REFUNDED: "info",
        },
    )
    def status_badge(self, obj: Payment) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    @display(description="Amount", ordering="amount_minor")
    def amount_inr(self, obj: Payment) -> str:
        major = Decimal(obj.amount_minor) / Decimal("100")
        if obj.currency == "INR":
            return f"₹{major:,.2f}"
        return f"{obj.currency} {major:,.2f}"


@admin.register(WebhookEvent)
class WebhookEventAdmin(UnfoldModelAdmin):
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True
    list_select_related = ("payment",)

    list_display = (
        "provider",
        "event_type",
        "event_id",
        "payment",
        "processed_at",
    )
    list_filter = (
        "provider",
        "event_type",
        ("processed_at", RangeDateFilter),
    )
    search_fields = ("event_id", "event_type", "payment__provider_order_id")
    readonly_fields = ("id", "processed_at")
    raw_id_fields = ("payment",)
