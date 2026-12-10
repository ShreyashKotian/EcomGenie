from __future__ import annotations

import threading
import uuid
from datetime import timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.db import connections
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Cart, CartItem, Coupon, CouponRedemption, Order
from apps.payments.models import Payment
from apps.payments.providers import PaymentGatewayError, RazorpayProvider

User = get_user_model()

VALID_SHIPPING_ADDRESS = {
    "full_name": "Test Shopper",
    "line1": "221B MG Road",
    "line2": "Suite 4",
    "city": "Bengaluru",
    "state": "KA",
    "postal_code": "560001",
    "country": "IN",
    "phone": "+919876543210",
}


@pytest.fixture(autouse=True)
def clear_cache_between_tests():
    cache.clear()
    yield
    cache.clear()


def _create_catalog_item(suffix: str, *, price: Decimal = Decimal("999.00"), stock: int = 5):
    cat = Category.objects.create(name=f"Cat-{suffix}", slug=f"chk-cat-{suffix}")
    prod = Product.objects.create(
        category=cat,
        title=f"Product-{suffix}",
        slug=f"chk-prod-{suffix}",
        base_price=price,
        is_active=True,
    )
    variant = ProductVariant.objects.create(
        product=prod,
        sku=f"CHK-SKU-{suffix}",
        size="M",
        color="Black",
        price=price,
        stock=stock,
        is_active=True,
    )
    return cat, prod, variant


def _make_razorpay_client_mock():
    mock_client = MagicMock()
    mock_client.order.create.side_effect = lambda payload: {
        "id": f"order_rzp_{uuid.uuid4().hex[:14]}",
        "amount": payload["amount"],
        "currency": payload["currency"],
        "receipt": payload["receipt"],
        "status": "created",
    }
    return mock_client


@pytest.mark.django_db(transaction=True)
class TestCheckoutConcurrencyAndRaces:
    """Multi-threaded Neon PostgreSQL row-lock race tests."""

    def test_concurrent_last_item_race_returns_201_and_409(self):
        alice = User.objects.create_user(
            username="race_alice",
            email="race_alice@example.com",
            password="Str0ng!RacePassword1",
        )
        bob = User.objects.create_user(
            username="race_bob",
            email="race_bob@example.com",
            password="Str0ng!RacePassword2",
        )
        _, _, variant = _create_catalog_item("last1", stock=1)

        cart_a = Cart.objects.create(user=alice)
        CartItem.objects.create(cart=cart_a, variant=variant, quantity=1)
        cart_b = Cart.objects.create(user=bob)
        CartItem.objects.create(cart=cart_b, variant=variant, quantity=1)

        barrier = threading.Barrier(2)
        results: list[int] = []
        lock = threading.Lock()

        def worker(user):
            try:
                client = APIClient()
                client.force_authenticate(user=user)
                barrier.wait(timeout=10)
                resp = client.post(
                    "/api/checkout/",
                    {"shipping_address": VALID_SHIPPING_ADDRESS},
                    format="json",
                )
                with lock:
                    results.append(resp.status_code)
            finally:
                connections.close_all()

        with patch("apps.payments.providers.razorpay.Client", return_value=_make_razorpay_client_mock()):
            t1 = threading.Thread(target=worker, args=(alice,))
            t2 = threading.Thread(target=worker, args=(bob,))
            t1.start()
            t2.start()
            t1.join(timeout=30)
            t2.join(timeout=30)

        assert sorted(results) == [status.HTTP_201_CREATED, status.HTTP_409_CONFLICT]
        variant.refresh_from_db()
        assert variant.stock == 0
        assert Order.objects.count() == 1
        assert Payment.objects.count() == 1

    def test_concurrent_single_use_coupon_same_user_returns_201_and_400(self):
        alice = User.objects.create_user(
            username="cpn_race_alice",
            email="cpn_race_alice@example.com",
            password="Str0ng!RacePassword3",
        )
        _, _, variant = _create_catalog_item("cpnrace1", stock=5)
        now = timezone.now()
        coupon = Coupon.objects.create(
            code="ONCE20",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("20.00"),
            single_use_per_user=True,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=5),
            is_active=True,
        )

        barrier = threading.Barrier(2)
        results: list[int] = []
        lock = threading.Lock()

        def worker(idem_key: str):
            try:
                client = APIClient()
                client.force_authenticate(user=alice)
                barrier.wait(timeout=10)
                resp = client.post(
                    "/api/checkout/",
                    {
                        "shipping_address": VALID_SHIPPING_ADDRESS,
                        "coupon_code": "ONCE20",
                        "items": [{"variant_id": str(variant.id), "quantity": 1}],
                    },
                    format="json",
                    HTTP_IDEMPOTENCY_KEY=idem_key,
                )
                with lock:
                    results.append(resp.status_code)
            finally:
                connections.close_all()

        with patch("apps.payments.providers.razorpay.Client", return_value=_make_razorpay_client_mock()):
            t1 = threading.Thread(target=worker, args=("race-key-1",))
            t2 = threading.Thread(target=worker, args=("race-key-2",))
            t1.start()
            t2.start()
            t1.join(timeout=30)
            t2.join(timeout=30)

        assert sorted(results) == [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST]
        coupon.refresh_from_db()
        variant.refresh_from_db()
        assert coupon.times_used == 1
        assert CouponRedemption.objects.filter(coupon=coupon, user=alice).count() == 1
        assert variant.stock == 4

    def test_concurrent_max_total_uses_coupon_across_users_returns_201_and_400(self):
        alice = User.objects.create_user(
            username="max_alice",
            email="max_alice@example.com",
            password="Str0ng!RacePassword4",
        )
        bob = User.objects.create_user(
            username="max_bob",
            email="max_bob@example.com",
            password="Str0ng!RacePassword5",
        )
        _, _, variant = _create_catalog_item("maxuse1", stock=5)
        now = timezone.now()
        coupon = Coupon.objects.create(
            code="FIRST1ONLY",
            discount_type=Coupon.DiscountType.FIXED,
            discount_value=Decimal("100.00"),
            max_total_uses=1,
            single_use_per_user=False,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=5),
            is_active=True,
        )

        barrier = threading.Barrier(2)
        results: list[int] = []
        lock = threading.Lock()

        def worker(user):
            try:
                client = APIClient()
                client.force_authenticate(user=user)
                barrier.wait(timeout=10)
                resp = client.post(
                    "/api/checkout/",
                    {
                        "shipping_address": VALID_SHIPPING_ADDRESS,
                        "coupon_code": "FIRST1ONLY",
                        "items": [{"variant_id": str(variant.id), "quantity": 1}],
                    },
                    format="json",
                )
                with lock:
                    results.append(resp.status_code)
            finally:
                connections.close_all()

        with patch("apps.payments.providers.razorpay.Client", return_value=_make_razorpay_client_mock()):
            t1 = threading.Thread(target=worker, args=(alice,))
            t2 = threading.Thread(target=worker, args=(bob,))
            t1.start()
            t2.start()
            t1.join(timeout=30)
            t2.join(timeout=30)

        assert sorted(results) == [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST]
        coupon.refresh_from_db()
        variant.refresh_from_db()
        assert coupon.times_used == 1
        assert variant.stock == 4


@pytest.mark.django_db
class TestCheckoutAndOrdersLifecycle:
    def test_100_percent_coupon_zero_total_skips_gateway_marks_paid_and_clears_cart(self):
        alice = User.objects.create_user(
            username="free_alice",
            email="free_alice@example.com",
            password="Str0ng!OrderPassword1",
        )
        _, _, variant = _create_catalog_item("free1", price=Decimal("500.00"), stock=3)
        cart = Cart.objects.create(user=alice)
        CartItem.objects.create(cart=cart, variant=variant, quantity=2)

        now = timezone.now()
        coupon = Coupon.objects.create(
            code="FREE100",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("100.00"),
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=5),
            is_active=True,
        )

        client = APIClient()
        client.force_authenticate(user=alice)

        with patch.object(
            RazorpayProvider,
            "create_payment_session",
            side_effect=AssertionError("Gateway must NOT be called on 0.00 total"),
        ):
            resp = client.post(
                "/api/checkout/",
                {
                    "shipping_address": VALID_SHIPPING_ADDRESS,
                    "coupon_code": "FREE100",
                },
                format="json",
            )

        assert resp.status_code == status.HTTP_201_CREATED
        data = resp.json()
        assert data["payment_session"] is None
        assert data["order"]["status"] == Order.Status.PAID
        assert data["order"]["subtotal_amount"] == "1000.00"
        assert data["order"]["discount_amount"] == "1000.00"
        assert data["order"]["total_amount"] == "0.00"
        assert data["order"]["payment_status"] is None

        variant.refresh_from_db()
        coupon.refresh_from_db()
        assert variant.stock == 1
        assert coupon.times_used == 1
        assert CartItem.objects.filter(cart=cart).count() == 0
        assert Payment.objects.count() == 0

    def test_sub_minimum_payable_amount_rejected_and_rolled_back(self):
        alice = User.objects.create_user(
            username="min_alice",
            email="min_alice@example.com",
            password="Str0ng!OrderPassword2",
        )
        _, _, variant = _create_catalog_item("min1", price=Decimal("10.50"), stock=3)
        now = timezone.now()
        coupon = Coupon.objects.create(
            code="DROP10",
            discount_type=Coupon.DiscountType.FIXED,
            discount_value=Decimal("10.00"),
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=5),
            is_active=True,
        )

        client = APIClient()
        client.force_authenticate(user=alice)
        resp = client.post(
            "/api/checkout/",
            {
                "shipping_address": VALID_SHIPPING_ADDRESS,
                "coupon_code": "DROP10",
                "items": [{"variant_id": str(variant.id), "quantity": 1}],
            },
            format="json",
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        variant.refresh_from_db()
        coupon.refresh_from_db()
        assert variant.stock == 3
        assert coupon.times_used == 0
        assert Order.objects.count() == 0

    def test_phase_b_gateway_failure_rolls_back_stock_and_coupon_returns_502(self):
        alice = User.objects.create_user(
            username="fail_alice",
            email="fail_alice@example.com",
            password="Str0ng!OrderPassword3",
        )
        _, _, v1 = _create_catalog_item("rb1", price=Decimal("400.00"), stock=4)
        _, _, v2 = _create_catalog_item("rb2", price=Decimal("600.00"), stock=2)
        now = timezone.now()
        coupon = Coupon.objects.create(
            code="SAVE50",
            discount_type=Coupon.DiscountType.FIXED,
            discount_value=Decimal("50.00"),
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=5),
            is_active=True,
        )

        client = APIClient()
        client.force_authenticate(user=alice)

        with patch.object(
            RazorpayProvider,
            "create_payment_session",
            side_effect=PaymentGatewayError("Razorpay timeout"),
        ):
            resp = client.post(
                "/api/checkout/",
                {
                    "shipping_address": VALID_SHIPPING_ADDRESS,
                    "coupon_code": "SAVE50",
                    "items": [
                        {"variant_id": str(v1.id), "quantity": 2},
                        {"variant_id": str(v2.id), "quantity": 1},
                    ],
                    "total_amount": "1.00",
                    "currency": "USD",
                },
                format="json",
                HTTP_IDEMPOTENCY_KEY="retry-after-502-key",
            )

        assert resp.status_code == status.HTTP_502_BAD_GATEWAY
        assert resp.json()["error"]["code"] == "bad_gateway"

        v1.refresh_from_db()
        v2.refresh_from_db()
        coupon.refresh_from_db()
        assert v1.stock == 4
        assert v2.stock == 2
        assert coupon.times_used == 0
        assert CouponRedemption.objects.count() == 0
        assert Payment.objects.count() == 0
        cancelled_order = Order.objects.get(user=alice)
        assert cancelled_order.status == Order.Status.CANCELLED
        assert cancelled_order.idempotency_key is None

        # Retrying with the same Idempotency-Key after gateway recovers succeeds cleanly
        with patch("apps.payments.providers.razorpay.Client", return_value=_make_razorpay_client_mock()):
            retry_resp = client.post(
                "/api/checkout/",
                {
                    "shipping_address": VALID_SHIPPING_ADDRESS,
                    "coupon_code": "SAVE50",
                    "items": [
                        {"variant_id": str(v1.id), "quantity": 2},
                        {"variant_id": str(v2.id), "quantity": 1},
                    ],
                },
                format="json",
                HTTP_IDEMPOTENCY_KEY="retry-after-502-key",
            )
        assert retry_resp.status_code == status.HTTP_201_CREATED
        assert retry_resp.json()["order"]["currency"] == "INR"
        assert retry_resp.json()["order"]["subtotal_amount"] == "1400.00"
        assert retry_resp.json()["order"]["total_amount"] == "1350.00"

    def test_idempotency_key_normalization_and_replay(self):
        alice = User.objects.create_user(
            username="idem_alice",
            email="idem_alice@example.com",
            password="Str0ng!OrderPassword4",
        )
        _, _, variant = _create_catalog_item("idem1", price=Decimal("750.00"), stock=5)
        client = APIClient()
        client.force_authenticate(user=alice)

        with override_settings(RAZORPAY_KEY_ID="rzp_test_123"):
            with patch(
                "apps.payments.providers.razorpay.Client",
                return_value=_make_razorpay_client_mock(),
            ) as mocked_client:
                # Blank Idempotency-Key headers must normalize to None and never collide
                r_blank_1 = client.post(
                    "/api/checkout/",
                    {
                        "shipping_address": VALID_SHIPPING_ADDRESS,
                        "items": [{"variant_id": str(variant.id), "quantity": 1}],
                    },
                    format="json",
                    HTTP_IDEMPOTENCY_KEY="   ",
                )
                r_blank_2 = client.post(
                    "/api/checkout/",
                    {
                        "shipping_address": VALID_SHIPPING_ADDRESS,
                        "items": [{"variant_id": str(variant.id), "quantity": 1}],
                    },
                    format="json",
                    HTTP_IDEMPOTENCY_KEY="",
                )
                assert r_blank_1.status_code == status.HTTP_201_CREATED
                assert r_blank_2.status_code == status.HTTP_201_CREATED
                assert r_blank_1.json()["order"]["id"] != r_blank_2.json()["order"]["id"]

                # Non-empty Idempotency-Key replays the exact order + payment_session
                r_idem_1 = client.post(
                    "/api/checkout/",
                    {
                        "shipping_address": VALID_SHIPPING_ADDRESS,
                        "items": [{"variant_id": str(variant.id), "quantity": 1}],
                    },
                    format="json",
                    HTTP_IDEMPOTENCY_KEY="stable-key-abc",
                )
                calls_before_replay = mocked_client.return_value.order.create.call_count
                r_idem_2 = client.post(
                    "/api/checkout/",
                    {
                        "shipping_address": VALID_SHIPPING_ADDRESS,
                        "items": [{"variant_id": str(variant.id), "quantity": 1}],
                    },
                    format="json",
                    HTTP_IDEMPOTENCY_KEY="stable-key-abc",
                )
                assert r_idem_1.status_code == status.HTTP_201_CREATED
                assert r_idem_2.status_code == status.HTTP_201_CREATED
                assert r_idem_2.json()["order"]["id"] == r_idem_1.json()["order"]["id"]
                assert (
                    r_idem_2.json()["payment_session"]
                    == r_idem_1.json()["payment_session"]
                )
                assert r_idem_2.json()["payment_session"]["razorpay_key_id"] == "rzp_test_123"
                assert mocked_client.return_value.order.create.call_count == calls_before_replay

        variant.refresh_from_db()
        assert variant.stock == 2

    def test_coupon_validate_preview_is_read_only_and_ignores_client_subtotal(self):
        alice = User.objects.create_user(
            username="prev_alice",
            email="prev_alice@example.com",
            password="Str0ng!OrderPassword5",
        )
        _, _, variant = _create_catalog_item("prev1", price=Decimal("1000.00"), stock=5)
        cart = Cart.objects.create(user=alice)
        CartItem.objects.create(cart=cart, variant=variant, quantity=1)

        now = timezone.now()
        coupon = Coupon.objects.create(
            code="SAVE15",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("15.00"),
            min_order_amount=Decimal("500.00"),
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=5),
            is_active=True,
        )

        client = APIClient()
        client.force_authenticate(user=alice)
        resp = client.post(
            "/api/coupons/validate/",
            {"code": "save15", "subtotal_amount": "99999.00"},
            format="json",
        )
        assert resp.status_code == status.HTTP_200_OK
        assert resp.json() == {
            "code": "SAVE15",
            "discount_type": "PERCENT",
            "discount_value": "15.00",
            "discount_amount": "150.00",
            "total_after_discount": "850.00",
        }
        coupon.refresh_from_db()
        assert coupon.times_used == 0
        assert CouponRedemption.objects.count() == 0

    def test_orders_viewset_scoping_and_idor_protection(self):
        alice = User.objects.create_user(
            username="ord_alice",
            email="ord_alice@example.com",
            password="Str0ng!OrderPassword6",
        )
        bob = User.objects.create_user(
            username="ord_bob",
            email="ord_bob@example.com",
            password="Str0ng!OrderPassword7",
        )
        _, _, variant = _create_catalog_item("idor1", price=Decimal("500.00"), stock=5)

        alice_client = APIClient()
        alice_client.force_authenticate(user=alice)
        with patch("apps.payments.providers.razorpay.Client", return_value=_make_razorpay_client_mock()):
            chk = alice_client.post(
                "/api/checkout/",
                {
                    "shipping_address": VALID_SHIPPING_ADDRESS,
                    "items": [{"variant_id": str(variant.id), "quantity": 1}],
                },
                format="json",
            )
        order_id = chk.json()["order"]["id"]

        alice_list = alice_client.get("/api/orders/")
        assert alice_list.status_code == status.HTTP_200_OK
        assert alice_list.json()["count"] == 1
        assert alice_list.json()["results"][0]["id"] == order_id

        alice_detail = alice_client.get(f"/api/orders/{order_id}/")
        assert alice_detail.status_code == status.HTTP_200_OK
        assert alice_detail.json()["payment_status"] == Payment.Status.CREATED
        assert len(alice_detail.json()["items"]) == 1

        bob_client = APIClient()
        bob_client.force_authenticate(user=bob)
        bob_list = bob_client.get("/api/orders/")
        assert bob_list.status_code == status.HTTP_200_OK
        assert bob_list.json()["count"] == 0

        bob_detail = bob_client.get(f"/api/orders/{order_id}/")
        assert bob_detail.status_code == status.HTTP_404_NOT_FOUND
        assert bob_detail.json()["error"]["code"] == "not_found"

    def test_expire_stale_pending_orders_reaper_command(self):
        alice = User.objects.create_user(
            username="reap_alice",
            email="reap_alice@example.com",
            password="Str0ng!OrderPassword8",
        )
        _, _, v_expired = _create_catalog_item("reap1", price=Decimal("500.00"), stock=5)
        _, _, v_orphan = _create_catalog_item("reap2", price=Decimal("300.00"), stock=5)
        _, _, v_paid_gw = _create_catalog_item("reap3", price=Decimal("400.00"), stock=5)

        now = timezone.now()
        coupon = Coupon.objects.create(
            code="REAP10",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("10.00"),
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=5),
            is_active=True,
        )

        client = APIClient()
        client.force_authenticate(user=alice)
        with patch("apps.payments.providers.razorpay.Client", return_value=_make_razorpay_client_mock()):
            r1 = client.post(
                "/api/checkout/",
                {
                    "shipping_address": VALID_SHIPPING_ADDRESS,
                    "coupon_code": "REAP10",
                    "items": [{"variant_id": str(v_expired.id), "quantity": 2}],
                },
                format="json",
            )
            r3 = client.post(
                "/api/checkout/",
                {
                    "shipping_address": VALID_SHIPPING_ADDRESS,
                    "items": [{"variant_id": str(v_paid_gw.id), "quantity": 1}],
                },
                format="json",
            )

        expired_order = Order.objects.get(pk=r1.json()["order"]["id"])
        paid_gw_order = Order.objects.get(pk=r3.json()["order"]["id"])
        Order.objects.filter(pk__in=[expired_order.pk, paid_gw_order.pk]).update(
            expires_at=now - timedelta(minutes=20)
        )

        # Orphaned PENDING order (no Payment row) past expires_at
        v_orphan.stock = 3
        v_orphan.save(update_fields=["stock"])
        orphan_order = Order.objects.create(
            user=alice,
            order_number="ORD-ORPHAN-001",
            status=Order.Status.PENDING,
            subtotal_amount=Decimal("600.00"),
            discount_amount=Decimal("0.00"),
            total_amount=Decimal("600.00"),
            currency="INR",
            shipping_address=VALID_SHIPPING_ADDRESS,
            expires_at=now - timedelta(minutes=5),
        )
        orphan_order.items.create(
            variant=v_orphan,
            sku_snapshot=v_orphan.sku,
            title_snapshot=v_orphan.product.title,
            unit_price_snapshot=v_orphan.price,
            quantity=2,
        )

        paid_gw_provider_id = paid_gw_order.payment.provider_order_id

        def mock_fetch(provider_order_id: str):
            if provider_order_id == paid_gw_provider_id:
                return {
                    "order": {"id": provider_order_id, "status": "paid"},
                    "payments": {"items": [{"status": "captured"}]},
                }
            return {
                "order": {"id": provider_order_id, "status": "created"},
                "payments": {"items": []},
            }

        with patch.object(
            RazorpayProvider, "fetch_order_or_payments", side_effect=mock_fetch
        ):
            call_command("expire_stale_pending_orders")

        expired_order.refresh_from_db()
        orphan_order.refresh_from_db()
        paid_gw_order.refresh_from_db()
        v_expired.refresh_from_db()
        v_orphan.refresh_from_db()
        v_paid_gw.refresh_from_db()
        coupon.refresh_from_db()

        assert expired_order.status == Order.Status.CANCELLED
        assert orphan_order.status == Order.Status.CANCELLED
        assert paid_gw_order.status == Order.Status.PENDING
        assert v_expired.stock == 5
        assert v_orphan.stock == 5
        assert v_paid_gw.stock == 4
        assert coupon.times_used == 0
        assert CouponRedemption.objects.count() == 0
