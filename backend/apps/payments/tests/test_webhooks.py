from __future__ import annotations

import hashlib
import hmac
import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Cart, CartItem, Order, OrderItem
from apps.payments.models import Payment, WebhookEvent
from apps.payments.providers import (
    RazorpayProvider,
    StripeProvider,
    WebhookVerificationError,
)

User = get_user_model()

TEST_WEBHOOK_SECRET = "whsec_test_razorpay_secret_123456"


def _sign_razorpay(raw_bytes: bytes, secret: str = TEST_WEBHOOK_SECRET) -> str:
    return hmac.new(
        key=secret.encode("utf-8"),
        msg=raw_bytes,
        digestmod=hashlib.sha256,
    ).hexdigest()


def _setup_pending_order(
    suffix: str,
    *,
    order_status: str = Order.Status.PENDING,
    payment_status: str = Payment.Status.CREATED,
    stock: int = 3,
):
    user = User.objects.create_user(
        username=f"wh_{suffix}",
        email=f"wh_{suffix}@example.com",
        password="Str0ng!WebhookPassword1",
    )
    cat = Category.objects.create(name=f"WHCat-{suffix}", slug=f"wh-cat-{suffix}")
    prod = Product.objects.create(
        category=cat,
        title=f"WHProd-{suffix}",
        slug=f"wh-prod-{suffix}",
        base_price=Decimal("1299.00"),
    )
    variant = ProductVariant.objects.create(
        product=prod,
        sku=f"WH-SKU-{suffix}",
        size="L",
        color="Navy",
        price=Decimal("1299.00"),
        stock=stock,
    )
    cart = Cart.objects.create(user=user)
    CartItem.objects.create(cart=cart, variant=variant, quantity=1)

    order = Order.objects.create(
        user=user,
        order_number=f"ORD-WH-{suffix}",
        status=order_status,
        subtotal_amount=Decimal("1299.00"),
        discount_amount=Decimal("0.00"),
        total_amount=Decimal("1299.00"),
        currency="INR",
        shipping_address={"city": "Bengaluru"},
        expires_at=timezone.now() + timedelta(minutes=15),
    )
    OrderItem.objects.create(
        order=order,
        variant=variant,
        sku_snapshot=variant.sku,
        title_snapshot=prod.title,
        unit_price_snapshot=variant.price,
        quantity=1,
    )
    payment = Payment.objects.create(
        order=order,
        provider=Payment.Provider.RAZORPAY,
        provider_order_id=f"order_rzp_{suffix}",
        provider_payment_id="pay_rzp_init" if order_status == Order.Status.CANCELLED else "",
        amount_minor=129900,
        currency="INR",
        status=payment_status,
    )
    return user, variant, cart, order, payment


@pytest.mark.django_db
class TestPaymentProvidersAndWebhooks:
    def test_provider_interface_razorpay_hmac_and_stripe_slot(self):
        raw = json.dumps({"event": "payment.captured"}).encode("utf-8")
        sig = _sign_razorpay(raw)

        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            parsed = RazorpayProvider().verify_webhook(raw, sig)
            assert parsed["event"] == "payment.captured"

            with pytest.raises(WebhookVerificationError):
                RazorpayProvider().verify_webhook(raw, "0" * 64)

        stripe = StripeProvider()
        with pytest.raises(NotImplementedError):
            stripe.verify_webhook(raw, "t=1,v1=abc")

    def test_valid_hmac_captured_marks_order_paid_and_clears_cart(self):
        _, _, cart, order, payment = _setup_pending_order("cap1")
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_rzp_cap1",
                        "order_id": payment.provider_order_id,
                        "amount": 129900,
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
        raw_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        sig = _sign_razorpay(raw_bytes)

        client = APIClient()
        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            resp = client.post(
                "/api/payments/webhook/razorpay/",
                data=raw_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
            )

        assert resp.status_code == status.HTTP_200_OK
        assert resp.json() == {"status": "ok"}

        order.refresh_from_db()
        payment.refresh_from_db()
        assert order.status == Order.Status.PAID
        assert payment.status == Payment.Status.SUCCEEDED
        assert payment.provider_payment_id == "pay_rzp_cap1"
        assert CartItem.objects.filter(cart=cart).count() == 0
        assert WebhookEvent.objects.filter(
            provider=Payment.Provider.RAZORPAY, payment=payment
        ).count() == 1

    def test_tampered_payload_or_ambiguous_xor_headers_rejected(self):
        _, _, _, order, payment = _setup_pending_order("tamper1")
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_rzp_t1",
                        "order_id": payment.provider_order_id,
                        "amount": 129900,
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
        raw_bytes = json.dumps(payload).encode("utf-8")
        sig = _sign_razorpay(raw_bytes)
        tampered_bytes = raw_bytes.replace(b"129900", b"100")

        client = APIClient()
        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            bad_sig = client.post(
                "/api/payments/webhook/razorpay/",
                data=tampered_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
            )
            assert bad_sig.status_code == status.HTTP_400_BAD_REQUEST

            # XOR router: both headers -> 400; neither header -> 400
            both = client.post(
                "/api/payments/webhook/",
                data=raw_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
                HTTP_STRIPE_SIGNATURE="t=1,v1=xyz",
            )
            assert both.status_code == status.HTTP_400_BAD_REQUEST

            neither = client.post(
                "/api/payments/webhook/",
                data=raw_bytes,
                content_type="application/json",
            )
            assert neither.status_code == status.HTTP_400_BAD_REQUEST

            # Valid XOR router dispatch via X-Razorpay-Signature
            valid_xor = client.post(
                "/api/payments/webhook/",
                data=raw_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
            )
            assert valid_xor.status_code == status.HTTP_200_OK

        order.refresh_from_db()
        assert order.status == Order.Status.PAID

    def test_oversized_webhook_payload_rejected_before_json_parse(self):
        client = APIClient()
        oversized = b"{" + (b"A" * 65_536)
        resp = client.post(
            "/api/payments/webhook/razorpay/",
            data=oversized,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE="abc",
        )
        assert resp.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE

    def test_duplicate_webhook_delivery_is_idempotent(self):
        _, _, _, order, payment = _setup_pending_order("dup1")
        payload = {
            "event": "order.paid",
            "payload": {
                "order": {
                    "entity": {
                        "id": payment.provider_order_id,
                        "amount": 129900,
                        "amount_paid": 129900,
                        "currency": "INR",
                        "status": "paid",
                    }
                },
                "payment": {
                    "entity": {
                        "id": "pay_rzp_dup1",
                        "order_id": payment.provider_order_id,
                        "amount": 129900,
                        "currency": "INR",
                        "status": "captured",
                    }
                },
            },
        }
        raw_bytes = json.dumps(payload).encode("utf-8")
        sig = _sign_razorpay(raw_bytes)

        client = APIClient()
        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            r1 = client.post(
                "/api/payments/webhook/razorpay/",
                data=raw_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
                HTTP_X_RAZORPAY_EVENT_ID="unauth_evt_1",
            )
            # Even with a different unauthenticated X-Razorpay-Event-Id header,
            # body-bound event_id deduplicates cleanly.
            r2 = client.post(
                "/api/payments/webhook/razorpay/",
                data=raw_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
                HTTP_X_RAZORPAY_EVENT_ID="spoofed_evt_2",
            )

        assert r1.status_code == status.HTTP_200_OK
        assert r2.status_code == status.HTTP_200_OK
        assert WebhookEvent.objects.filter(payment=payment).count() == 1
        order.refresh_from_db()
        assert order.status == Order.Status.PAID

    def test_amount_or_currency_mismatch_rejected(self):
        _, _, _, order, payment = _setup_pending_order("mismatch1")
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_rzp_badamt",
                        "order_id": payment.provider_order_id,
                        "amount": 100,
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
        raw_bytes = json.dumps(payload).encode("utf-8")
        sig = _sign_razorpay(raw_bytes)

        client = APIClient()
        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            resp = client.post(
                "/api/payments/webhook/razorpay/",
                data=raw_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
            )

        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        order.refresh_from_db()
        payment.refresh_from_db()
        assert order.status == Order.Status.PENDING
        assert payment.status == Payment.Status.CREATED

    def test_payment_failed_keeps_order_pending_and_stock_reserved_until_retry_succeeds(self):
        _, variant, cart, order, payment = _setup_pending_order("retry1", stock=2)
        failed_payload = {
            "event": "payment.failed",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_rzp_fail1",
                        "order_id": payment.provider_order_id,
                        "amount": 129900,
                        "currency": "INR",
                        "status": "failed",
                    }
                }
            },
        }
        failed_bytes = json.dumps(failed_payload).encode("utf-8")
        failed_sig = _sign_razorpay(failed_bytes)

        client = APIClient()
        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            fail_resp = client.post(
                "/api/payments/webhook/razorpay/",
                data=failed_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=failed_sig,
            )
            assert fail_resp.status_code == status.HTTP_200_OK

            order.refresh_from_db()
            payment.refresh_from_db()
            variant.refresh_from_db()
            assert order.status == Order.Status.PENDING
            assert payment.status == Payment.Status.FAILED
            assert variant.stock == 2
            assert CartItem.objects.filter(cart=cart).count() == 1

            captured_payload = {
                "event": "payment.captured",
                "payload": {
                    "payment": {
                        "entity": {
                            "id": "pay_rzp_retry_ok",
                            "order_id": payment.provider_order_id,
                            "amount": 129900,
                            "currency": "INR",
                            "status": "captured",
                        }
                    }
                },
            }
            cap_bytes = json.dumps(captured_payload).encode("utf-8")
            cap_sig = _sign_razorpay(cap_bytes)
            ok_resp = client.post(
                "/api/payments/webhook/razorpay/",
                data=cap_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=cap_sig,
            )
            assert ok_resp.status_code == status.HTTP_200_OK

        order.refresh_from_db()
        payment.refresh_from_db()
        assert order.status == Order.Status.PAID
        assert payment.status == Payment.Status.SUCCEEDED
        assert payment.provider_payment_id == "pay_rzp_retry_ok"
        assert CartItem.objects.filter(cart=cart).count() == 0

    def test_refund_processed_marks_payment_and_order_refunded(self):
        _, _, _, order, payment = _setup_pending_order(
            "ref1",
            order_status=Order.Status.PAID,
            payment_status=Payment.Status.SUCCEEDED,
        )
        payment.provider_payment_id = "pay_rzp_ref1"
        payment.save(update_fields=["provider_payment_id"])

        payload = {
            "event": "refund.processed",
            "payload": {
                "refund": {
                    "entity": {
                        "id": "rfnd_001",
                        "payment_id": "pay_rzp_ref1",
                        "amount": 129900,
                        "currency": "INR",
                        "status": "processed",
                    }
                }
            },
        }
        raw_bytes = json.dumps(payload).encode("utf-8")
        sig = _sign_razorpay(raw_bytes)

        client = APIClient()
        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            resp = client.post(
                "/api/payments/webhook/razorpay/",
                data=raw_bytes,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=sig,
            )

        assert resp.status_code == status.HTTP_200_OK
        order.refresh_from_db()
        payment.refresh_from_db()
        assert order.status == Order.Status.REFUNDED
        assert payment.status == Payment.Status.REFUNDED

    def test_late_capture_on_cancelled_order_triggers_refund_and_critical_log(self, caplog):
        _, _, _, order, payment = _setup_pending_order(
            "late1",
            order_status=Order.Status.CANCELLED,
            payment_status=Payment.Status.CREATED,
        )
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_rzp_late1",
                        "order_id": payment.provider_order_id,
                        "amount": 129900,
                        "currency": "INR",
                        "status": "captured",
                    }
                }
            },
        }
        raw_bytes = json.dumps(payload).encode("utf-8")
        sig = _sign_razorpay(raw_bytes)

        client = APIClient()
        with override_settings(RAZORPAY_WEBHOOK_SECRET=TEST_WEBHOOK_SECRET):
            with patch.object(
                RazorpayProvider,
                "refund_payment",
                return_value={"id": "rfnd_late1", "status": "processed"},
            ) as mock_refund:
                with caplog.at_level("CRITICAL"):
                    resp = client.post(
                        "/api/payments/webhook/razorpay/",
                        data=raw_bytes,
                        content_type="application/json",
                        HTTP_X_RAZORPAY_SIGNATURE=sig,
                    )

        assert resp.status_code == status.HTTP_200_OK
        mock_refund.assert_called_once_with("pay_rzp_late1", amount_minor=129900)
        order.refresh_from_db()
        payment.refresh_from_db()
        assert order.status == Order.Status.REFUNDED
        assert payment.status == Payment.Status.REFUNDED
        assert any("Late capture received on CANCELLED order" in r.message for r in caplog.records)
