import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Cart, CartItem, Coupon, CouponRedemption, Order, OrderItem

User = get_user_model()


@pytest.mark.django_db
class TestCartModels:
    """Verify Cart and CartItem UUID PKs, uniqueness, and positive quantity constraints."""

    def _create_user_and_variant(self, suffix: str = "1"):
        user = User.objects.create_user(
            username=f"cartuser{suffix}",
            email=f"cartuser{suffix}@example.com",
            password="Str0ng!Password#9",
        )
        category = Category.objects.create(
            name=f"Cat {suffix}", slug=f"cart-cat-{suffix}"
        )
        product = Product.objects.create(
            category=category,
            title=f"Product {suffix}",
            slug=f"cart-prod-{suffix}",
            base_price=Decimal("999.00"),
        )
        variant = ProductVariant.objects.create(
            product=product,
            sku=f"CART-SKU-{suffix}",
            size="M",
            color="Black",
            price=Decimal("999.00"),
            stock=10,
        )
        return user, variant

    def test_cart_uuid_pk_and_one_to_one_user(self):
        user, _ = self._create_user_and_variant("a")
        cart = Cart.objects.create(user=user)
        assert isinstance(cart.id, uuid.UUID)
        assert str(cart) == f"Cart({user.id})"

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Cart.objects.create(user=user)

    def test_cart_item_unique_variant_and_qty_gte_1_constraint(self):
        user, variant = self._create_user_and_variant("b")
        cart = Cart.objects.create(user=user)
        item = CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        assert isinstance(item.id, uuid.UUID)
        assert str(item) == f"2 x {variant.sku}"

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                CartItem.objects.create(cart=cart, variant=variant, quantity=1)

        # Verify chk_cart_qty_gte_1 on both UPDATE and INSERT with a fresh variant
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                CartItem.objects.filter(pk=item.pk).update(quantity=0)

        _, variant2 = self._create_user_and_variant("c")
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                CartItem.objects.create(cart=cart, variant=variant2, quantity=0)


@pytest.mark.django_db
class TestOrderAndCouponModels:
    """Verify Order, Coupon, CouponRedemption, and OrderItem DB constraints."""

    def _create_user_and_variant(self, suffix: str):
        user = User.objects.create_user(
            username=f"orderuser{suffix}",
            email=f"orderuser{suffix}@example.com",
            password="Str0ng!Password#9",
        )
        category = Category.objects.create(
            name=f"OrderCat {suffix}", slug=f"order-cat-{suffix}"
        )
        product = Product.objects.create(
            category=category,
            title=f"OrderProduct {suffix}",
            slug=f"order-prod-{suffix}",
            base_price=Decimal("1299.00"),
        )
        variant = ProductVariant.objects.create(
            product=product,
            sku=f"ORD-SKU-{suffix}",
            size="M",
            color="Black",
            price=Decimal("1299.00"),
            stock=10,
        )
        return user, variant

    def _make_order(self, user, order_number: str, idempotency_key=None, coupon=None):
        return Order.objects.create(
            user=user,
            order_number=order_number,
            coupon=coupon,
            subtotal_amount=Decimal("1299.00"),
            discount_amount=Decimal("0.00"),
            total_amount=Decimal("1299.00"),
            shipping_address={"city": "Mumbai"},
            idempotency_key=idempotency_key,
            expires_at=timezone.now() + timedelta(minutes=15),
        )

    def test_order_conditional_idempotency_key_constraint(self):
        user, _ = self._create_user_and_variant("idem1")
        other_user, _ = self._create_user_and_variant("idem2")

        # Multiple orders with None or "" idempotency_key are allowed for the same user
        o1 = self._make_order(user, "ORD-0001", idempotency_key=None)
        o2 = self._make_order(user, "ORD-0002", idempotency_key=None)
        o3 = self._make_order(user, "ORD-0003", idempotency_key="")
        o4 = self._make_order(user, "ORD-0004", idempotency_key="")
        assert o1.currency == "INR"
        assert isinstance(o1.id, uuid.UUID)
        assert {o1.pk, o2.pk, o3.pk, o4.pk}

        # Non-empty idempotency_key is unique per user, but allowed for another user
        self._make_order(user, "ORD-0005", idempotency_key="key-abc-123")
        self._make_order(other_user, "ORD-0006", idempotency_key="key-abc-123")

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                self._make_order(user, "ORD-0007", idempotency_key="key-abc-123")

    def test_single_use_coupon_user_conditional_constraint(self):
        user, _ = self._create_user_and_variant("cpn1")
        other_user, _ = self._create_user_and_variant("cpn2")
        now = timezone.now()

        single_coupon = Coupon.objects.create(
            code="SINGLE10",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("10.00"),
            single_use_per_user=True,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=7),
        )
        multi_coupon = Coupon.objects.create(
            code="MULTI10",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("10.00"),
            single_use_per_user=False,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=7),
        )

        ord1 = self._make_order(user, "ORD-CPN-1", coupon=single_coupon)
        ord2 = self._make_order(user, "ORD-CPN-2", coupon=single_coupon)
        ord_other = self._make_order(other_user, "ORD-CPN-3", coupon=single_coupon)

        CouponRedemption.objects.create(
            coupon=single_coupon, user=user, order=ord1, is_single_use_coupon=True
        )
        # Different user can redeem the same single-use coupon
        CouponRedemption.objects.create(
            coupon=single_coupon, user=other_user, order=ord_other, is_single_use_coupon=True
        )

        # Same user cannot redeem a single-use coupon twice
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                CouponRedemption.objects.create(
                    coupon=single_coupon,
                    user=user,
                    order=ord2,
                    is_single_use_coupon=True,
                )

        # Multi-use coupon redemptions (is_single_use_coupon=False) are allowed multiple times
        ord3 = self._make_order(user, "ORD-CPN-4", coupon=multi_coupon)
        ord4 = self._make_order(user, "ORD-CPN-5", coupon=multi_coupon)
        r1 = CouponRedemption.objects.create(
            coupon=multi_coupon, user=user, order=ord3, is_single_use_coupon=False
        )
        r2 = CouponRedemption.objects.create(
            coupon=multi_coupon, user=user, order=ord4, is_single_use_coupon=False
        )
        assert r1.pk != r2.pk

    def test_order_item_qty_gte_1_constraint(self):
        user, variant = self._create_user_and_variant("item1")
        order = self._make_order(user, "ORD-ITEM-1")

        item = OrderItem.objects.create(
            order=order,
            variant=variant,
            sku_snapshot=variant.sku,
            title_snapshot=variant.product.title,
            unit_price_snapshot=variant.price,
            quantity=2,
        )
        assert isinstance(item.id, uuid.UUID)
        assert item.quantity == 2

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                OrderItem.objects.filter(pk=item.pk).update(quantity=0)

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                OrderItem.objects.create(
                    order=order,
                    variant=variant,
                    sku_snapshot=variant.sku,
                    title_snapshot=variant.product.title,
                    unit_price_snapshot=variant.price,
                    quantity=0,
                )
