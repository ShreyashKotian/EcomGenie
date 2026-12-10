import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.orders.models import Order
from apps.payments.models import Payment, WebhookEvent

User = get_user_model()


@pytest.mark.django_db
class TestPaymentAndWebhookModels:
    """Verify Payment and WebhookEvent UUID PKs, uniqueness, and dedup constraints."""

    def _create_order(self, suffix: str) -> Order:
        user = User.objects.create_user(
            username=f"payuser{suffix}",
            email=f"payuser{suffix}@example.com",
            password="Str0ng!Password#9",
        )
        return Order.objects.create(
            user=user,
            order_number=f"ORD-PAY-{suffix}",
            subtotal_amount=Decimal("1299.00"),
            discount_amount=Decimal("0.00"),
            total_amount=Decimal("1299.00"),
            currency="INR",
            shipping_address={"city": "Bengaluru"},
            expires_at=timezone.now() + timedelta(minutes=15),
        )

    def test_payment_one_to_one_order_and_unique_provider_order_id(self):
        order1 = self._create_order("1")
        order2 = self._create_order("2")

        payment = Payment.objects.create(
            order=order1,
            provider=Payment.Provider.RAZORPAY,
            provider_order_id="order_RZP_001",
            amount_minor=129900,
            currency="INR",
        )
        assert isinstance(payment.id, uuid.UUID)
        assert payment.status == Payment.Status.CREATED
        assert payment.amount_minor == 129900

        # Duplicate order violates 1:1 constraint
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Payment.objects.create(
                    order=order1,
                    provider=Payment.Provider.RAZORPAY,
                    provider_order_id="order_RZP_002",
                    amount_minor=129900,
                    currency="INR",
                )

        # Duplicate provider_order_id violates unique constraint
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Payment.objects.create(
                    order=order2,
                    provider=Payment.Provider.RAZORPAY,
                    provider_order_id="order_RZP_001",
                    amount_minor=129900,
                    currency="INR",
                )

    def test_webhook_event_unique_provider_event_constraint(self):
        order = self._create_order("wh1")
        payment = Payment.objects.create(
            order=order,
            provider=Payment.Provider.RAZORPAY,
            provider_order_id="order_RZP_WH1",
            amount_minor=129900,
            currency="INR",
        )

        ev1 = WebhookEvent.objects.create(
            payment=payment,
            provider=Payment.Provider.RAZORPAY,
            event_id="evt_shared_001",
            event_type="payment.captured",
        )
        assert isinstance(ev1.id, uuid.UUID)

        # Same event_id on a different provider is permitted
        ev2 = WebhookEvent.objects.create(
            payment=None,
            provider=Payment.Provider.STRIPE,
            event_id="evt_shared_001",
            event_type="payment_intent.succeeded",
        )
        assert ev2.pk != ev1.pk

        # Duplicate (provider, event_id) is rejected by uniq_webhook_provider_event
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                WebhookEvent.objects.create(
                    payment=payment,
                    provider=Payment.Provider.RAZORPAY,
                    event_id="evt_shared_001",
                    event_type="payment.captured",
                )
