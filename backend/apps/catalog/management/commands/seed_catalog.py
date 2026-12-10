import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Coupon

SEED_DATA_PATH = Path(__file__).resolve().parent / "catalog_seed_data.json"

COUPONS_DATA = [
    {
        "code": "WELCOME10",
        "discount_type": Coupon.DiscountType.PERCENT,
        "discount_value": Decimal("10.00"),
        "min_order_amount": Decimal("0.00"),
        "single_use_per_user": True,
    },
    {
        "code": "FLAT200",
        "discount_type": Coupon.DiscountType.FIXED,
        "discount_value": Decimal("200.00"),
        "min_order_amount": Decimal("0.00"),
        "single_use_per_user": False,
    },
    {
        "code": "FREE100",
        "discount_type": Coupon.DiscountType.PERCENT,
        "discount_value": Decimal("100.00"),
        "min_order_amount": Decimal("0.00"),
        "single_use_per_user": False,
    },
]


class Command(BaseCommand):
    """Idempotently seed baseline INR catalog categories, products, variants, and coupons."""

    help = "Seed catalog categories, INR products with gallery images, active variants, and coupons."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        seed_data = json.loads(SEED_DATA_PATH.read_text(encoding="utf-8"))

        categories_by_slug: dict[str, Category] = {}
        for item in seed_data["categories"]:
            if not item.get("parent_slug"):
                category, _ = Category.objects.update_or_create(
                    slug=item["slug"],
                    defaults={
                        "name": item["name"],
                        "parent": None,
                        "is_active": True,
                    },
                )
                categories_by_slug[item["slug"]] = category

        for item in seed_data["categories"]:
            parent_slug = item.get("parent_slug")
            if parent_slug:
                category, _ = Category.objects.update_or_create(
                    slug=item["slug"],
                    defaults={
                        "name": item["name"],
                        "parent": categories_by_slug[parent_slug],
                        "is_active": True,
                    },
                )
                categories_by_slug[item["slug"]] = category

        product_count = 0
        variant_count = 0
        for pdata in seed_data["products"]:
            product, _ = Product.objects.update_or_create(
                slug=pdata["slug"],
                defaults={
                    "category": categories_by_slug[pdata["category_slug"]],
                    "title": pdata["title"],
                    "description": pdata.get("description", ""),
                    "base_price": Decimal(str(pdata["base_price"])),
                    "primary_image_url": pdata.get("primary_image_url", ""),
                    "gallery_images": pdata.get("gallery_images", []),
                    "cloudinary_public_id": pdata.get("cloudinary_public_id", ""),
                    "is_active": True,
                },
            )
            product_count += 1

            for vdata in pdata["variants"]:
                ProductVariant.objects.update_or_create(
                    sku=vdata["sku"],
                    defaults={
                        "product": product,
                        "size": vdata["size"],
                        "color": vdata["color"],
                        "price": Decimal(str(vdata["price"])),
                        "stock": vdata["stock"],
                        "image_url": vdata.get("image_url", ""),
                        "is_active": True,
                    },
                )
                variant_count += 1

        now = timezone.now()
        coupon_count = 0
        for cdata in COUPONS_DATA:
            Coupon.objects.update_or_create(
                code=cdata["code"],
                defaults={
                    "discount_type": cdata["discount_type"],
                    "discount_value": cdata["discount_value"],
                    "min_order_amount": cdata["min_order_amount"],
                    "single_use_per_user": cdata["single_use_per_user"],
                    "valid_from": now - timedelta(days=1),
                    "valid_until": now + timedelta(days=365),
                    "is_active": True,
                },
            )
            coupon_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(categories_by_slug)} categories, "
                f"{product_count} products, {variant_count} variants, "
                f"and {coupon_count} coupons."
            )
        )
