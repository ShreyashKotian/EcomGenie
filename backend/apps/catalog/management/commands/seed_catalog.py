from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Coupon

CATEGORIES_DATA = [
    {"slug": "apparel", "name": "Apparel", "parent_slug": None},
    {"slug": "t-shirts", "name": "T-Shirts", "parent_slug": "apparel"},
    {"slug": "footwear", "name": "Footwear", "parent_slug": None},
    {"slug": "accessories", "name": "Accessories", "parent_slug": None},
]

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

PRODUCTS_DATA = [
    {
        "slug": "supima-crewneck-tee",
        "title": "Supima Crewneck Tee",
        "category_slug": "t-shirts",
        "description": "Combed Supima cotton jersey tee tailored for everyday comfort in humid climates.",
        "base_price": Decimal("1299.00"),
        "variants": [
            {"sku": "SUP-TEE-BLK-S", "size": "S", "color": "Obsidian Black", "price": Decimal("1299.00"), "stock": 18},
            {"sku": "SUP-TEE-BLK-M", "size": "M", "color": "Obsidian Black", "price": Decimal("1299.00"), "stock": 25},
            {"sku": "SUP-TEE-IVR-L", "size": "L", "color": "Ivory", "price": Decimal("1299.00"), "stock": 14},
        ],
    },
    {
        "slug": "linen-resort-shirt",
        "title": "Linen Resort Shirt",
        "category_slug": "apparel",
        "description": "Breathable 100% European flax linen camp-collar shirt.",
        "base_price": Decimal("2499.00"),
        "variants": [
            {"sku": "LIN-SHT-SAG-M", "size": "M", "color": "Sage", "price": Decimal("2499.00"), "stock": 12},
            {"sku": "LIN-SHT-SAG-L", "size": "L", "color": "Sage", "price": Decimal("2499.00"), "stock": 9},
            {"sku": "LIN-SHT-SND-M", "size": "M", "color": "Sandstone", "price": Decimal("2599.00"), "stock": 11},
        ],
    },
    {
        "slug": "heavyweight-oversized-tee",
        "title": "Heavyweight Oversized Tee",
        "category_slug": "t-shirts",
        "description": "260 GSM loopknit organic cotton tee with dropped shoulders.",
        "base_price": Decimal("1599.00"),
        "variants": [
            {"sku": "HVY-TEE-CHR-M", "size": "M", "color": "Charcoal", "price": Decimal("1599.00"), "stock": 20},
            {"sku": "HVY-TEE-CHR-XL", "size": "XL", "color": "Charcoal", "price": Decimal("1599.00"), "stock": 7},
        ],
    },
    {
        "slug": "suede-court-sneaker",
        "title": "Suede Court Sneaker",
        "category_slug": "footwear",
        "description": "Minimalist low-top court sneaker with suede overlays and cupsole grip.",
        "base_price": Decimal("4499.00"),
        "variants": [
            {"sku": "CRT-SNK-WHT-UK8", "size": "UK 8", "color": "Chalk White", "price": Decimal("4499.00"), "stock": 10},
            {"sku": "CRT-SNK-WHT-UK9", "size": "UK 9", "color": "Chalk White", "price": Decimal("4499.00"), "stock": 12},
            {"sku": "CRT-SNK-OLV-UK10", "size": "UK 10", "color": "Olive", "price": Decimal("4699.00"), "stock": 6},
        ],
    },
    {
        "slug": "canvas-everyday-slip-on",
        "title": "Canvas Everyday Slip-On",
        "category_slug": "footwear",
        "description": "Vulcanized organic canvas slip-on with cushioned memory insole.",
        "base_price": Decimal("2199.00"),
        "variants": [
            {"sku": "CNV-SLP-IND-UK8", "size": "UK 8", "color": "Indigo", "price": Decimal("2199.00"), "stock": 16},
            {"sku": "CNV-SLP-IND-UK9", "size": "UK 9", "color": "Indigo", "price": Decimal("2199.00"), "stock": 15},
        ],
    },
    {
        "slug": "full-grain-leather-tote",
        "title": "Full-Grain Leather Tote",
        "category_slug": "accessories",
        "description": "Vegetable-tanned leather carryall sized for a 15-inch laptop.",
        "base_price": Decimal("3899.00"),
        "variants": [
            {"sku": "LTH-TOT-TAN-OS", "size": "One Size", "color": "Cognac Tan", "price": Decimal("3899.00"), "stock": 8},
            {"sku": "LTH-TOT-ESP-OS", "size": "One Size", "color": "Espresso", "price": Decimal("3899.00"), "stock": 5},
        ],
    },
]


class Command(BaseCommand):
    """Idempotently seed baseline INR catalog categories, products, and variants."""

    help = "Seed initial catalog categories, INR products, and active product variants."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        categories_by_slug: dict[str, Category] = {}
        for item in CATEGORIES_DATA:
            parent = (
                categories_by_slug[item["parent_slug"]]
                if item["parent_slug"]
                else None
            )
            category, _ = Category.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "name": item["name"],
                    "parent": parent,
                    "is_active": True,
                },
            )
            categories_by_slug[item["slug"]] = category

        product_count = 0
        variant_count = 0
        for pdata in PRODUCTS_DATA:
            product, _ = Product.objects.update_or_create(
                slug=pdata["slug"],
                defaults={
                    "category": categories_by_slug[pdata["category_slug"]],
                    "title": pdata["title"],
                    "description": pdata["description"],
                    "base_price": pdata["base_price"],
                    "primary_image_url": "",
                    "cloudinary_public_id": "",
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
                        "price": vdata["price"],
                        "stock": vdata["stock"],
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
