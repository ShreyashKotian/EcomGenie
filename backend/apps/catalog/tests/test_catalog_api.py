from __future__ import annotations

import io
import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.admin import ProductVariantInline
from apps.catalog.forms import ProductAdminForm, ProductVariantAdminForm
from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Cart, CartItem
from apps.orders.serializers import CartItemSerializer


@pytest.mark.django_db
class TestCatalogAPI:
    def _seed_sample_catalog(self):
        apparel = Category.objects.create(
            name="Apparel", slug="apparel", is_active=True
        )
        tshirts = Category.objects.create(
            name="T-Shirts", slug="t-shirts", parent=apparel, is_active=True
        )
        footwear = Category.objects.create(
            name="Footwear", slug="footwear", is_active=True
        )
        Category.objects.create(
            name="Archived Category", slug="archived-cat", is_active=False
        )

        now = timezone.now()

        tee = Product.objects.create(
            category=tshirts,
            title="Organic Cotton Crew",
            slug="organic-cotton-crew",
            description="Breathable organic jersey tee.",
            base_price=Decimal("999.00"),
            primary_image_url="https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_800/products/tee",
            is_active=True,
        )
        Product.objects.filter(pk=tee.pk).update(created_at=now - timedelta(hours=3))
        ProductVariant.objects.create(
            product=tee,
            sku="ORG-TEE-BLK-M",
            size="M",
            color="Black",
            price=Decimal("999.00"),
            stock=12,
            is_active=True,
        )
        ProductVariant.objects.create(
            product=tee,
            sku="ORG-TEE-BLK-L",
            size="L",
            color="Black",
            price=Decimal("1049.00"),
            stock=5,
            is_active=True,
        )
        ProductVariant.objects.create(
            product=tee,
            sku="ORG-TEE-HIDDEN-XL",
            size="XL",
            color="Black",
            price=Decimal("1099.00"),
            stock=99,
            is_active=False,
        )

        sold_out_shirt = Product.objects.create(
            category=apparel,
            title="Merino Polo",
            slug="merino-polo",
            description="Fine gauge merino knit polo.",
            base_price=Decimal("2499.00"),
            primary_image_url="",
            is_active=True,
        )
        Product.objects.filter(pk=sold_out_shirt.pk).update(
            created_at=now - timedelta(hours=2)
        )
        ProductVariant.objects.create(
            product=sold_out_shirt,
            sku="MER-POL-NVY-M",
            size="M",
            color="Navy",
            price=Decimal("2499.00"),
            stock=0,
            is_active=True,
        )
        # Inactive variant with stock > 0 must NOT make product appear in_stock
        ProductVariant.objects.create(
            product=sold_out_shirt,
            sku="MER-POL-NVY-L",
            size="L",
            color="Navy",
            price=Decimal("2499.00"),
            stock=15,
            is_active=False,
        )

        sneaker = Product.objects.create(
            category=footwear,
            title="Court Runner",
            slug="court-runner",
            description="Suede low-top sneaker with gum sole.",
            base_price=Decimal("4299.50"),
            primary_image_url="",
            is_active=True,
        )
        Product.objects.filter(pk=sneaker.pk).update(
            created_at=now - timedelta(hours=1)
        )
        ProductVariant.objects.create(
            product=sneaker,
            sku="CRT-RUN-WHT-9",
            size="UK 9",
            color="White",
            price=Decimal("4299.50"),
            stock=4,
            is_active=True,
        )

        Product.objects.create(
            category=apparel,
            title="Unpublished Draft Jacket",
            slug="unpublished-draft-jacket",
            description="Should never appear in public endpoints.",
            base_price=Decimal("5999.00"),
            is_active=False,
        )

        return {
            "apparel": apparel,
            "tshirts": tshirts,
            "footwear": footwear,
            "tee": tee,
            "sold_out_shirt": sold_out_shirt,
            "sneaker": sneaker,
        }

    def test_categories_list_is_allow_any_unpaginated_and_active_only(self):
        data = self._seed_sample_catalog()
        client = APIClient()
        # Stale Bearer header must not break public browsing
        client.credentials(HTTP_AUTHORIZATION="Bearer expired.or.invalid.jwt")

        resp = client.get("/api/categories/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp["Cache-Control"] == "no-cache"

        body = resp.json()
        assert isinstance(body, list)
        assert len(body) == 3

        by_slug = {c["slug"]: c for c in body}
        assert set(by_slug.keys()) == {"apparel", "t-shirts", "footwear"}
        for item in body:
            assert set(item.keys()) == {"id", "name", "slug", "parent"}

        assert by_slug["apparel"]["parent"] is None
        assert by_slug["t-shirts"]["parent"] == str(data["apparel"].id)

    def test_products_list_dto_in_stock_annotation_and_default_ordering(self):
        self._seed_sample_catalog()
        client = APIClient()

        resp = client.get("/api/products/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp["Cache-Control"] == "no-cache"

        payload = resp.json()
        assert set(payload.keys()) == {"count", "next", "previous", "results"}
        assert payload["count"] == 3

        results = payload["results"]
        # Default ordering: -created_at (sneaker -> sold_out_shirt -> tee)
        assert [p["slug"] for p in results] == [
            "court-runner",
            "merino-polo",
            "organic-cotton-crew",
        ]

        first = results[0]
        assert set(first.keys()) == {
            "id",
            "title",
            "slug",
            "category",
            "base_price",
            "primary_image_url",
            "in_stock",
        }
        assert set(first["category"].keys()) == {"name", "slug"}
        assert first["base_price"] == "4299.50"
        assert first["in_stock"] is True

        by_slug = {p["slug"]: p for p in results}
        assert by_slug["merino-polo"]["in_stock"] is False
        assert by_slug["organic-cotton-crew"]["in_stock"] is True

    def test_products_filtering_search_and_ordering_without_duplicate_rows(self):
        self._seed_sample_catalog()
        client = APIClient()

        # 1. Case-insensitive category slug filter
        cat_resp = client.get("/api/products/?category=T-SHIRTS")
        assert cat_resp.status_code == status.HTTP_200_OK
        assert [p["slug"] for p in cat_resp.json()["results"]] == [
            "organic-cotton-crew"
        ]

        # 2. Price range filter (min_price & max_price)
        price_resp = client.get("/api/products/?min_price=1000&max_price=3000")
        assert price_resp.status_code == status.HTTP_200_OK
        assert [p["slug"] for p in price_resp.json()["results"]] == ["merino-polo"]

        # 3. Search across title, description, and variants__sku (multiple matching variants -> distinct product)
        sku_resp = client.get("/api/products/?search=ORG-TEE-BLK&ordering=base_price")
        assert sku_resp.status_code == status.HTTP_200_OK
        assert sku_resp.json()["count"] == 1
        assert [p["slug"] for p in sku_resp.json()["results"]] == [
            "organic-cotton-crew"
        ]

        desc_resp = client.get("/api/products/?search=gum%20sole")
        assert [p["slug"] for p in desc_resp.json()["results"]] == ["court-runner"]

        # 4. Ordering: base_price ascending & -base_price descending
        asc_resp = client.get("/api/products/?ordering=base_price")
        assert [p["slug"] for p in asc_resp.json()["results"]] == [
            "organic-cotton-crew",
            "merino-polo",
            "court-runner",
        ]

        desc_price_resp = client.get("/api/products/?ordering=-base_price")
        assert [p["slug"] for p in desc_price_resp.json()["results"]] == [
            "court-runner",
            "merino-polo",
            "organic-cotton-crew",
        ]

    def test_products_pagination_twenty_per_page(self):
        cat = Category.objects.create(name="Bulk", slug="bulk-cat", is_active=True)
        for idx in range(25):
            Product.objects.create(
                category=cat,
                title=f"Item {idx:02d}",
                slug=f"item-{idx:02d}",
                base_price=Decimal("500.00"),
                is_active=True,
            )

        client = APIClient()
        page1 = client.get("/api/products/")
        assert page1.status_code == status.HTTP_200_OK
        p1_data = page1.json()
        assert p1_data["count"] == 25
        assert len(p1_data["results"]) == 20
        assert p1_data["next"] is not None
        assert p1_data["previous"] is None

        page2 = client.get("/api/products/?page=2")
        assert page2.status_code == status.HTTP_200_OK
        p2_data = page2.json()
        assert len(p2_data["results"]) == 5
        assert p2_data["next"] is None
        assert p2_data["previous"] is not None

        slugs_1 = {p["slug"] for p in p1_data["results"]}
        slugs_2 = {p["slug"] for p in p2_data["results"]}
        assert slugs_1.isdisjoint(slugs_2)

    def test_product_detail_returns_active_variants_and_404_on_inactive(self):
        self._seed_sample_catalog()
        client = APIClient()

        resp = client.get("/api/products/organic-cotton-crew/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp["Cache-Control"] == "no-cache"

        detail = resp.json()
        assert set(detail.keys()) == {
            "id",
            "title",
            "slug",
            "description",
            "category",
            "base_price",
            "primary_image_url",
            "gallery_images",
            "variants",
        }
        assert detail["gallery_images"] == [
            "https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_800/products/tee"
        ]
        assert set(detail["category"].keys()) == {"id", "name", "slug"}
        assert len(detail["variants"]) == 2
        skus = [v["sku"] for v in detail["variants"]]
        assert "ORG-TEE-HIDDEN-XL" not in skus
        for variant in detail["variants"]:
            assert set(variant.keys()) == {
                "id",
                "sku",
                "size",
                "color",
                "price",
                "stock",
                "image_url",
            }
            assert variant["image_url"] == ""

        inactive_resp = client.get("/api/products/unpublished-draft-jacket/")
        assert inactive_resp.status_code == status.HTTP_404_NOT_FOUND
        assert inactive_resp.json()["error"]["code"] == "not_found"

        missing_resp = client.get("/api/products/nonexistent-slug/")
        assert missing_resp.status_code == status.HTTP_404_NOT_FOUND
        assert missing_resp.json()["error"]["code"] == "not_found"

    def test_inactive_category_products_hidden_from_list_and_detail(self):
        archived_cat = Category.objects.create(
            name="Hidden Category", slug="hidden-cat", is_active=False
        )
        hidden_prod = Product.objects.create(
            category=archived_cat,
            title="Secret Category Jacket",
            slug="secret-category-jacket",
            description="Active product under an inactive category.",
            base_price=Decimal("3999.00"),
            is_active=True,
        )
        ProductVariant.objects.create(
            product=hidden_prod,
            sku="HID-CAT-JKT-M",
            size="M",
            color="Black",
            price=Decimal("3999.00"),
            stock=10,
            is_active=True,
        )

        client = APIClient()
        list_resp = client.get("/api/products/")
        assert list_resp.status_code == status.HTTP_200_OK
        assert list_resp.json()["count"] == 0

        cat_filter_resp = client.get("/api/products/?category=hidden-cat")
        assert cat_filter_resp.status_code == status.HTTP_200_OK
        assert cat_filter_resp.json()["count"] == 0

        search_resp = client.get("/api/products/?search=HID-CAT-JKT-M")
        assert search_resp.status_code == status.HTTP_200_OK
        assert search_resp.json()["count"] == 0

        detail_resp = client.get("/api/products/secret-category-jacket/")
        assert detail_resp.status_code == status.HTTP_404_NOT_FOUND
        assert detail_resp.json()["error"]["code"] == "not_found"

    def test_search_ignores_inactive_variant_skus_and_avoids_duplicates(self):
        self._seed_sample_catalog()
        client = APIClient()

        hidden_sku_resp = client.get("/api/products/?search=ORG-TEE-HIDDEN-XL")
        assert hidden_sku_resp.status_code == status.HTTP_200_OK
        assert hidden_sku_resp.json()["count"] == 0
        assert hidden_sku_resp.json()["results"] == []

        inactive_polo_sku = client.get("/api/products/?search=MER-POL-NVY-L")
        assert inactive_polo_sku.status_code == status.HTTP_200_OK
        assert inactive_polo_sku.json()["count"] == 0

        active_multi_sku = client.get("/api/products/?search=ORG-TEE-BLK")
        assert active_multi_sku.status_code == status.HTTP_200_OK
        assert active_multi_sku.json()["count"] == 1
        assert [p["slug"] for p in active_multi_sku.json()["results"]] == [
            "organic-cotton-crew"
        ]

    def test_product_detail_gallery_images_and_variant_image_url(self):
        data = self._seed_sample_catalog()
        client = APIClient()

        # 1. Explicit gallery_images and variant image_url are returned in ProductDetailDTO
        sneaker = data["sneaker"]
        sneaker.primary_image_url = "/products/sneaker-1.webp"
        sneaker.gallery_images = [
            "/products/sneaker-1.webp",
            "/products/sneaker-2.webp",
            "https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_800/products/sneaker-3.webp",
        ]
        sneaker.save(update_fields=["primary_image_url", "gallery_images"])
        ProductVariant.objects.filter(product=sneaker, sku="CRT-RUN-WHT-9").update(
            image_url="/products/sneaker-white.webp"
        )
        ProductVariant.objects.create(
            product=sneaker,
            sku="CRT-RUN-BLK-9",
            size="UK 9",
            color="Black",
            price=Decimal("4399.50"),
            stock=2,
            image_url="https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_800/products/sneaker-black.webp",
            is_active=True,
        )

        resp = client.get("/api/products/court-runner/")
        assert resp.status_code == status.HTTP_200_OK
        detail = resp.json()
        assert detail["gallery_images"] == [
            "/products/sneaker-1.webp",
            "/products/sneaker-2.webp",
            "https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_800/products/sneaker-3.webp",
        ]
        variants_by_sku = {v["sku"]: v for v in detail["variants"]}
        assert variants_by_sku["CRT-RUN-WHT-9"]["image_url"] == "/products/sneaker-white.webp"
        assert (
            variants_by_sku["CRT-RUN-BLK-9"]["image_url"]
            == "https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_800/products/sneaker-black.webp"
        )

        # 2. Empty gallery_images + empty primary_image_url -> []
        polo_resp = client.get("/api/products/merino-polo/")
        assert polo_resp.status_code == status.HTTP_200_OK
        assert polo_resp.json()["gallery_images"] == []

    def test_cart_item_serializer_prefers_variant_image_url_over_product_primary(self):
        data = self._seed_sample_catalog()
        user = get_user_model().objects.create_user(
            username="gallery_cart_user",
            email="gallery_cart@example.com",
            password="Str0ng!Password123",
        )
        cart = Cart.objects.create(user=user)
        tee = data["tee"]
        v_with_img = ProductVariant.objects.get(product=tee, sku="ORG-TEE-BLK-M")
        v_with_img.image_url = "/products/tee-black-m.webp"
        v_with_img.save(update_fields=["image_url"])
        v_without_img = ProductVariant.objects.get(product=tee, sku="ORG-TEE-BLK-L")

        item_with_img = CartItem.objects.create(cart=cart, variant=v_with_img, quantity=1)
        item_without_img = CartItem.objects.create(
            cart=cart, variant=v_without_img, quantity=1
        )

        assert (
            CartItemSerializer(item_with_img).data["primary_image_url"]
            == "/products/tee-black-m.webp"
        )
        assert (
            CartItemSerializer(item_without_img).data["primary_image_url"]
            == tee.primary_image_url
        )

    def test_admin_form_gallery_validation_and_upload_seeding(self):
        assert "gallery_images" in ProductAdminForm.Meta.fields
        assert "image_url" in ProductVariantInline.fields

        cat = Category.objects.create(name="Gallery Admin", slug="gallery-admin")

        # Valid /products/... and https://... accepted
        valid_form = ProductAdminForm(
            data={
                "category": str(cat.id),
                "title": "Valid Gallery Product",
                "slug": "valid-gallery-product",
                "description": "Test",
                "base_price": "1999.00",
                "primary_image_url": "/products/valid-1.webp",
                "gallery_images": json.dumps(
                    [
                        "/products/valid-1.webp",
                        "https://res.cloudinary.com/demo/image/upload/valid-2.webp",
                    ]
                ),
                "is_active": True,
            }
        )
        assert valid_form.is_valid(), valid_form.errors

        # Reject javascript:, data:, http://, protocol-relative, and path traversal
        for unsafe_url in (
            "javascript:alert(1)",
            "data:image/png;base64,AAAA",
            "http://example.com/a.webp",
            "//evil.com/a.webp",
            "/products/../secret.png",
        ):
            bad_primary = ProductAdminForm(
                data={
                    "category": str(cat.id),
                    "title": "Unsafe Primary",
                    "slug": "unsafe-primary",
                    "base_price": "999.00",
                    "primary_image_url": unsafe_url,
                    "is_active": True,
                }
            )
            assert bad_primary.is_valid() is False
            assert "primary_image_url" in bad_primary.errors

            bad_gallery = ProductAdminForm(
                data={
                    "category": str(cat.id),
                    "title": "Unsafe Gallery",
                    "slug": "unsafe-gallery",
                    "base_price": "999.00",
                    "gallery_images": json.dumps(["/products/ok.webp", unsafe_url]),
                    "is_active": True,
                }
            )
            assert bad_gallery.is_valid() is False
            assert "gallery_images" in bad_gallery.errors

            bad_variant = ProductVariantAdminForm(
                data={
                    "sku": "VAR-BAD-URL",
                    "size": "M",
                    "color": "Red",
                    "price": "999.00",
                    "stock": 5,
                    "image_url": unsafe_url,
                    "is_active": True,
                }
            )
            assert bad_variant.is_valid() is False
            assert "image_url" in bad_variant.errors

        # Cloudinary upload seeds gallery_images=[primary_image_url] when empty
        buf = io.BytesIO()
        Image.new("RGB", (32, 32), (10, 20, 30)).save(buf, format="PNG")
        uploaded = SimpleUploadedFile("seed.png", buf.getvalue(), content_type="image/png")

        with (
            override_settings(CLOUDINARY_CLOUD_NAME="ecom-test-cloud"),
            patch("apps.catalog.validators.cloudinary.uploader.upload") as mock_upload,
        ):
            mock_upload.return_value = {
                "public_id": "products/seeded_gal_1",
                "secure_url": "https://res.cloudinary.com/ecom-test-cloud/image/upload/v1/products/seeded_gal_1.png",
            }
            upload_form = ProductAdminForm(
                data={
                    "category": str(cat.id),
                    "title": "Seeded Gallery Upload",
                    "slug": "seeded-gallery-upload",
                    "base_price": "1499.00",
                    "is_active": True,
                },
                files={"image_upload": uploaded},
            )
            assert upload_form.is_valid(), upload_form.errors
            saved = upload_form.save()
            expected_url = (
                "https://res.cloudinary.com/ecom-test-cloud/image/upload/"
                "f_auto,q_auto,w_800/products/seeded_gal_1"
            )
            assert saved.primary_image_url == expected_url
            assert saved.gallery_images == [expected_url]
