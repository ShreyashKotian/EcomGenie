from django.contrib import admin

from .models import Payment, WebhookEvent


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "provider_order_id",
        "order",
        "provider",
        "amount_minor",
        "currency",
        "status",
        "created_at",
    )
    list_filter = ("provider", "status", "currency", "created_at")
    search_fields = (
        "provider_order_id",
        "provider_payment_id",
        "order__order_number",
    )
    readonly_fields = ("id", "created_at", "updated_at")
    raw_id_fields = ("order",)


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = (
        "provider",
        "event_type",
        "event_id",
        "payment",
        "processed_at",
    )
    list_filter = ("provider", "event_type", "processed_at")
    search_fields = ("event_id", "event_type", "payment__provider_order_id")
    readonly_fields = ("id", "processed_at")
    raw_id_fields = ("payment",)
