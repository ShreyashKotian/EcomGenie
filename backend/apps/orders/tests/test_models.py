import uuid
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Cart, CartItem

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
