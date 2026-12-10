import uuid
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.db import IntegrityError, models, transaction
from django.db.models.deletion import ProtectedError

from apps.catalog.models import Category, Product, ProductVariant


@pytest.mark.django_db
class TestCatalogModels:
    """Verify UUID PKs, decimal pricing, indexes, and DB constraints for catalog models."""

    def test_category_uuid_pk_parent_set_null_and_str(self):
        parent = Category.objects.create(name="Apparel", slug="test-apparel")
        child = Category.objects.create(
            name="Shirts", slug="test-shirts", parent=parent
        )
        assert isinstance(parent.id, uuid.UUID)
        assert Category._meta.get_field("id").editable is False
        assert str(child) == "Shirts"
        assert child.parent == parent

        parent.delete()
        child.refresh_from_db()
        assert child.parent is None

    def test_product_decimal_field_indexes_and_protect(self):
        category = Category.objects.create(name="Footwear", slug="test-footwear")
        product = Product.objects.create(
            category=category,
            title="Runner Sneaker",
            slug="test-runner-sneaker",
            base_price=Decimal("2999.00"),
        )
        assert isinstance(product.id, uuid.UUID)
        assert str(product) == "Runner Sneaker"

        base_price_field = Product._meta.get_field("base_price")
        assert isinstance(base_price_field, models.DecimalField)
        assert base_price_field.max_digits == 10
        assert base_price_field.decimal_places == 2

        index_fields = [tuple(idx.fields) for idx in Product._meta.indexes]
        assert ("is_active", "category") in index_fields
        assert ("base_price",) in index_fields

        with pytest.raises(ProtectedError):
            category.delete()

    def test_product_variant_constraints_and_decimal_price(self):
        category = Category.objects.create(name="Bags", slug="test-bags")
        product = Product.objects.create(
            category=category,
            title="Daypack",
            slug="test-daypack",
            base_price=Decimal("1999.00"),
        )
        variant = ProductVariant.objects.create(
            product=product,
            sku="DAY-BLK-OS",
            size="One Size",
            color="Black",
            price=Decimal("1999.00"),
            stock=10,
        )
        assert isinstance(variant.id, uuid.UUID)
        assert str(variant) == "Daypack (DAY-BLK-OS)"

        price_field = ProductVariant._meta.get_field("price")
        assert isinstance(price_field, models.DecimalField)
        assert price_field.max_digits == 10
        assert price_field.decimal_places == 2

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                ProductVariant.objects.create(
                    product=product,
                    sku="DAY-BLK-OS-DUP",
                    size="One Size",
                    color="Black",
                    price=Decimal("1999.00"),
                    stock=5,
                )

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                ProductVariant.objects.create(
                    product=product,
                    sku="DAY-BLK-OS",
                    size="Large",
                    color="Navy",
                    price=Decimal("2099.00"),
                    stock=5,
                )

    def test_seed_catalog_command_is_idempotent(self):
        call_command("seed_catalog")
        assert Category.objects.count() == 4
        assert Product.objects.count() == 6
        assert ProductVariant.objects.filter(is_active=True).count() >= 12

        initial_variant_count = ProductVariant.objects.count()
        call_command("seed_catalog")
        assert Category.objects.count() == 4
        assert Product.objects.count() == 6
        assert ProductVariant.objects.count() == initial_variant_count
