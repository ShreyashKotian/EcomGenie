import uuid

from django.db import models


class Payment(models.Model):
    """Gateway payment record bound 1:1 to an Order using minor currency units."""

    class Provider(models.TextChoices):
        STRIPE = "STRIPE", "Stripe"
        RAZORPAY = "RAZORPAY", "Razorpay"

    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField(
        "orders.Order", on_delete=models.PROTECT, related_name="payment"
    )
    provider = models.CharField(max_length=16, choices=Provider.choices)
    provider_order_id = models.CharField(max_length=128, unique=True)
    provider_payment_id = models.CharField(max_length=128, blank=True)
    amount_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.CREATED
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.provider}:{self.provider_order_id}"


class WebhookEvent(models.Model):
    """Idempotency ledger deduplicating payment gateway webhook events by provider & ID."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(
        Payment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="webhook_events",
    )
    provider = models.CharField(max_length=16, choices=Payment.Provider.choices)
    event_id = models.CharField(max_length=128)
    event_type = models.CharField(max_length=64)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "event_id"], name="uniq_webhook_provider_event"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.provider}:{self.event_id}"
