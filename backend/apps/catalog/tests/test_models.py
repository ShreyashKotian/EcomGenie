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
        assert product.gallery_images == []

        with pytest.raises(ProtectedError):
            category.delete()

    def test_product_gallery_images_and_charfield_urls(self):
        category = Category.objects.create(name="Apparel", slug="test-gallery-apparel")
        gallery = [
            "/products/sample-1.webp",
            "/products/sample-2.webp",
            "https://res.cloudinary.com/demo/image/upload/sample-3.webp",
        ]
        product = Product.objects.create(
            category=category,
            title="Gallery Tee",
            slug="test-gallery-tee",
            base_price=Decimal("1499.00"),
            primary_image_url="/products/sample-1.webp",
            gallery_images=gallery,
        )
        product.full_clean()
        product.refresh_from_db()
        assert product.primary_image_url == "/products/sample-1.webp"
        assert product.gallery_images == gallery

        other = Product.objects.create(
            category=category,
            title="Plain Tee",
            slug="test-plain-tee",
            base_price=Decimal("999.00"),
        )
        assert other.gallery_images == []
        assert isinstance(Product._meta.get_field("primary_image_url"), models.CharField)
        assert isinstance(Product._meta.get_field("gallery_images"), models.JSONField)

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
            image_url="/products/daypack-1.webp",
        )
        variant.full_clean()
        variant.refresh_from_db()
        assert isinstance(variant.id, uuid.UUID)
        assert str(variant) == "Daypack (DAY-BLK-OS)"
        assert variant.image_url == "/products/daypack-1.webp"
        assert isinstance(ProductVariant._meta.get_field("image_url"), models.CharField)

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
        from apps.orders.models import Coupon

        call_command("seed_catalog")
        assert Category.objects.count() == 7
        assert Product.objects.count() == 38
        assert ProductVariant.objects.filter(is_active=True).count() == 94
        assert Coupon.objects.filter(code__in=["WELCOME10", "FLAT200", "FREE100"]).count() == 3

        sample_product = Product.objects.get(slug="supima-crewneck-tee")
        assert sample_product.primary_image_url == "/products/supima-crewneck-tee-1.webp"
        assert len(sample_product.gallery_images) == 4
        sample_variant = ProductVariant.objects.get(sku="SUP-TEE-BLK-M")
        assert sample_variant.image_url == "/products/supima-crewneck-tee-2.webp"

        initial_variant_count = ProductVariant.objects.count()
        call_command("seed_catalog")
        assert Category.objects.count() == 7
        assert Product.objects.count() == 38
        assert ProductVariant.objects.count() == initial_variant_count
