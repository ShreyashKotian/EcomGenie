from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework import status
from rest_framework.test import APIClient, APIRequestFactory

from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Cart, CartItem
from apps.orders.permissions import IsOwner
from apps.orders.views import CartDetailView

User = get_user_model()


@pytest.mark.django_db
class TestServerCartAPI:
    def _setup_users_and_catalog(self):
        alice = User.objects.create_user(
            username="alice_cart",
            email="alice_cart@example.com",
            password="Str0ng!CartPassword1",
        )
        bob = User.objects.create_user(
            username="bob_cart",
            email="bob_cart@example.com",
            password="Str0ng!CartPassword2",
        )
        cat = Category.objects.create(name="Apparel", slug="cart-apparel")
        tee = Product.objects.create(
            category=cat,
            title="Supima Tee",
            slug="cart-supima-tee",
            base_price=Decimal("1299.00"),
            primary_image_url="https://res.cloudinary.com/demo/image/upload/tee.webp",
            is_active=True,
        )
        sneaker = Product.objects.create(
            category=cat,
            title="Court Sneaker",
            slug="cart-court-sneaker",
            base_price=Decimal("4499.50"),
            is_active=True,
        )
        inactive_prod = Product.objects.create(
            category=cat,
            title="Retired Hoodie",
            slug="cart-retired-hoodie",
            base_price=Decimal("2999.00"),
            is_active=False,
        )

        v_tee = ProductVariant.objects.create(
            product=tee,
            sku="CART-TEE-M",
            size="M",
            color="Black",
            price=Decimal("1299.00"),
            stock=5,
            is_active=True,
        )
        v_sneaker = ProductVariant.objects.create(
            product=sneaker,
            sku="CART-SNK-9",
            size="UK 9",
            color="White",
            price=Decimal("4499.50"),
            stock=3,
            is_active=True,
        )
        v_oos = ProductVariant.objects.create(
            product=tee,
            sku="CART-TEE-OOS",
            size="S",
            color="Grey",
            price=Decimal("1299.00"),
            stock=0,
            is_active=True,
        )
        v_inactive = ProductVariant.objects.create(
            product=tee,
            sku="CART-TEE-INACT",
            size="XL",
            color="Olive",
            price=Decimal("1299.00"),
            stock=10,
            is_active=False,
        )
        v_inactive_parent = ProductVariant.objects.create(
            product=inactive_prod,
            sku="CART-HD-M",
            size="M",
            color="Charcoal",
            price=Decimal("2999.00"),
            stock=10,
            is_active=True,
        )
        return {
            "alice": alice,
            "bob": bob,
            "v_tee": v_tee,
            "v_sneaker": v_sneaker,
            "v_oos": v_oos,
            "v_inactive": v_inactive,
            "v_inactive_parent": v_inactive_parent,
        }

    def test_all_cart_endpoints_require_authentication(self):
        client = APIClient()
        dummy_id = uuid.uuid4()

        checks = [
            client.get("/api/cart/"),
            client.post("/api/cart/items/", {"variant_id": str(dummy_id), "quantity": 1}, format="json"),
            client.patch(f"/api/cart/items/{dummy_id}/", {"quantity": 2}, format="json"),
            client.delete(f"/api/cart/items/{dummy_id}/"),
            client.post("/api/cart/merge/", {"items": []}, format="json"),
        ]
        for resp in checks:
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED
            assert resp.json()["error"]["code"] == "authentication_failed"

    def test_cart_crud_stock_capping_and_validation(self):
        ctx = self._setup_users_and_catalog()
        client = APIClient()
        client.force_authenticate(user=ctx["alice"])

        # 1. GET /api/cart/ auto-creates empty cart
        empty_resp = client.get("/api/cart/")
        assert empty_resp.status_code == status.HTTP_200_OK
        empty_body = empty_resp.json()
        assert set(empty_body.keys()) == {"id", "updated_at", "subtotal_amount", "items"}
        assert empty_body["subtotal_amount"] == "0.00"
        assert empty_body["items"] == []

        # 2. POST /api/cart/items/ creates item (201) & computes authoritative subtotal
        add_resp = client.post(
            "/api/cart/items/",
            {"variant_id": str(ctx["v_tee"].id), "quantity": 2, "unit_price": "1.00"},
            format="json",
        )
        assert add_resp.status_code == status.HTTP_201_CREATED
        cart_data = add_resp.json()
        assert cart_data["subtotal_amount"] == "2598.00"
        assert len(cart_data["items"]) == 1

        item_dto = cart_data["items"][0]
        assert set(item_dto.keys()) == {
            "id",
            "variant_id",
            "product_title",
            "product_slug",
            "primary_image_url",
            "sku",
            "size",
            "color",
            "unit_price",
            "available_stock",
            "quantity",
            "line_total",
        }
        assert item_dto["unit_price"] == "1299.00"
        assert item_dto["quantity"] == 2
        assert item_dto["available_stock"] == 5
        assert item_dto["line_total"] == "2598.00"

        # 3. Repeated POST increments & caps at live stock (2 + 10 -> capped at 5, HTTP 200)
        inc_resp = client.post(
            "/api/cart/items/",
            {"variant_id": str(ctx["v_tee"].id), "quantity": 10},
            format="json",
        )
        assert inc_resp.status_code == status.HTTP_200_OK
        assert inc_resp.json()["items"][0]["quantity"] == 5
        assert inc_resp.json()["subtotal_amount"] == "6495.00"

        # 4. Reject out-of-stock, inactive variant, inactive parent product, and qty < 1
        for bad_variant in (ctx["v_oos"], ctx["v_inactive"], ctx["v_inactive_parent"]):
            bad_resp = client.post(
                "/api/cart/items/",
                {"variant_id": str(bad_variant.id), "quantity": 1},
                format="json",
            )
            assert bad_resp.status_code == status.HTTP_400_BAD_REQUEST
            assert bad_resp.json()["error"]["code"] == "validation_error"

        zero_qty_resp = client.post(
            "/api/cart/items/",
            {"variant_id": str(ctx["v_sneaker"].id), "quantity": 0},
            format="json",
        )
        assert zero_qty_resp.status_code == status.HTTP_400_BAD_REQUEST

        # 5. PATCH /api/cart/items/<id>/ validates 1 <= qty <= variant.stock
        item_id = item_dto["id"]
        over_patch = client.patch(
            f"/api/cart/items/{item_id}/", {"quantity": 6}, format="json"
        )
        assert over_patch.status_code == status.HTTP_400_BAD_REQUEST
        assert "quantity" in over_patch.json()["error"]["fields"]

        zero_patch = client.patch(
            f"/api/cart/items/{item_id}/", {"quantity": 0}, format="json"
        )
        assert zero_patch.status_code == status.HTTP_400_BAD_REQUEST

        valid_patch = client.patch(
            f"/api/cart/items/{item_id}/", {"quantity": 3}, format="json"
        )
        assert valid_patch.status_code == status.HTTP_200_OK
        assert valid_patch.json()["items"][0]["quantity"] == 3
        assert valid_patch.json()["subtotal_amount"] == "3897.00"

        # 6. DELETE /api/cart/items/<id>/ removes item and returns 200 CartDTO
        del_resp = client.delete(f"/api/cart/items/{item_id}/")
        assert del_resp.status_code == status.HTTP_200_OK
        assert del_resp.json()["items"] == []
        assert del_resp.json()["subtotal_amount"] == "0.00"

    def test_is_owner_permission_and_zero_cross_user_idor(self):
        ctx = self._setup_users_and_catalog()
        alice_cart = Cart.objects.create(user=ctx["alice"])
        alice_item = CartItem.objects.create(
            cart=alice_cart, variant=ctx["v_tee"], quantity=2
        )

        # Direct unit verification of IsOwner object permission
        factory = APIRequestFactory()
        perm = IsOwner()
        view = CartDetailView()

        req_alice = factory.get("/api/cart/")
        req_alice.user = ctx["alice"]
        assert perm.has_object_permission(req_alice, view, alice_cart) is True
        assert perm.has_object_permission(req_alice, view, alice_item) is True

        req_bob = factory.get("/api/cart/")
        req_bob.user = ctx["bob"]
        assert perm.has_object_permission(req_bob, view, alice_cart) is False
        assert perm.has_object_permission(req_bob, view, alice_item) is False

        req_anon = factory.get("/api/cart/")
        req_anon.user = AnonymousUser()
        assert perm.has_object_permission(req_anon, view, alice_cart) is False

        # API-level cross-user IDOR attempts by Bob against Alice's cart item
        bob_client = APIClient()
        bob_client.force_authenticate(user=ctx["bob"])

        bob_get = bob_client.get("/api/cart/")
        assert bob_get.status_code == status.HTTP_200_OK
        assert bob_get.json()["id"] != str(alice_cart.id)
        assert bob_get.json()["items"] == []

        bob_patch = bob_client.patch(
            f"/api/cart/items/{alice_item.id}/", {"quantity": 1}, format="json"
        )
        assert bob_patch.status_code == status.HTTP_404_NOT_FOUND
        assert bob_patch.json()["error"]["code"] == "not_found"

        bob_delete = bob_client.delete(f"/api/cart/items/{alice_item.id}/")
        assert bob_delete.status_code == status.HTTP_404_NOT_FOUND
        assert bob_delete.json()["error"]["code"] == "not_found"

        # Alice's item must remain completely untouched in PostgreSQL
        alice_item.refresh_from_db()
        assert alice_item.quantity == 2

    def test_guest_cart_merge_clamps_to_stock_aggregates_duplicates_and_skips_inactive(
        self,
    ):
        ctx = self._setup_users_and_catalog()
        alice_cart = Cart.objects.create(user=ctx["alice"])
        # Alice already has 3 x v_tee (stock=5) on server
        CartItem.objects.create(cart=alice_cart, variant=ctx["v_tee"], quantity=3)

        client = APIClient()
        client.force_authenticate(user=ctx["alice"])

        merge_payload = {
            "items": [
                # 3 existing + 4 guest = 7 -> clamped to live stock 5
                {"variant_id": str(ctx["v_tee"].id), "quantity": 4},
                # Duplicate entries in guest cart (2 + 5 = 7) -> clamped to live stock 3
                {"variant_id": str(ctx["v_sneaker"].id), "quantity": 2},
                {"variant_id": str(ctx["v_sneaker"].id), "quantity": 5},
                # Stale guest items (OOS, inactive variant, inactive product, unknown UUID) skipped safely
                {"variant_id": str(ctx["v_oos"].id), "quantity": 1},
                {"variant_id": str(ctx["v_inactive"].id), "quantity": 1},
                {"variant_id": str(ctx["v_inactive_parent"].id), "quantity": 1},
                {"variant_id": str(uuid.uuid4()), "quantity": 2},
            ]
        }
        resp = client.post("/api/cart/merge/", merge_payload, format="json")
        assert resp.status_code == status.HTTP_200_OK

        merged = resp.json()
        by_sku = {item["sku"]: item for item in merged["items"]}
        assert set(by_sku.keys()) == {"CART-TEE-M", "CART-SNK-9"}
        assert by_sku["CART-TEE-M"]["quantity"] == 5
        assert by_sku["CART-SNK-9"]["quantity"] == 3
        # 5 * 1299.00 (6495.00) + 3 * 4499.50 (13498.50) = 19993.50
        assert merged["subtotal_amount"] == "19993.50"

        # Invalid schema quantity (< 1) in merge payload must still return 400 validation_error
        bad_merge = client.post(
            "/api/cart/merge/",
            {"items": [{"variant_id": str(ctx["v_tee"].id), "quantity": 0}]},
            format="json",
        )
        assert bad_merge.status_code == status.HTTP_400_BAD_REQUEST
        assert bad_merge.json()["error"]["code"] == "validation_error"

    def test_inactive_category_rejected_across_cart_add_patch_merge_and_available_stock(
        self,
    ):
        ctx = self._setup_users_and_catalog()
        archived_cat = Category.objects.create(
            name="Archived", slug="cart-archived", is_active=False
        )
        archived_prod = Product.objects.create(
            category=archived_cat,
            title="Archived Cat Tee",
            slug="archived-cat-tee",
            base_price=Decimal("1599.00"),
            is_active=True,
        )
        v_archived_cat = ProductVariant.objects.create(
            product=archived_prod,
            sku="CART-ARCH-CAT-M",
            size="M",
            color="Black",
            price=Decimal("1599.00"),
            stock=7,
            is_active=True,
        )

        client = APIClient()
        client.force_authenticate(user=ctx["alice"])

        # 1. POST /api/cart/items/ rejects active variant under inactive category
        add_resp = client.post(
            "/api/cart/items/",
            {"variant_id": str(v_archived_cat.id), "quantity": 1},
            format="json",
        )
        assert add_resp.status_code == status.HTTP_400_BAD_REQUEST
        assert add_resp.json()["error"]["code"] == "validation_error"

        # 2. POST /api/cart/merge/ skips active variant under inactive category
        merge_resp = client.post(
            "/api/cart/merge/",
            {"items": [{"variant_id": str(v_archived_cat.id), "quantity": 2}]},
            format="json",
        )
        assert merge_resp.status_code == status.HTTP_200_OK
        assert merge_resp.json()["items"] == []

        # 3. Existing cart item whose category becomes inactive reports available_stock=0 and rejects PATCH
        live_add = client.post(
            "/api/cart/items/",
            {"variant_id": str(ctx["v_tee"].id), "quantity": 1},
            format="json",
        )
        assert live_add.status_code == status.HTTP_201_CREATED
        item_id = live_add.json()["items"][0]["id"]

        tee_cat = ctx["v_tee"].product.category
        tee_cat.is_active = False
        tee_cat.save(update_fields=["is_active"])

        get_resp = client.get("/api/cart/")
        assert get_resp.status_code == status.HTTP_200_OK
        assert get_resp.json()["items"][0]["available_stock"] == 0

        patch_resp = client.patch(
            f"/api/cart/items/{item_id}/", {"quantity": 2}, format="json"
        )
        assert patch_resp.status_code == status.HTTP_400_BAD_REQUEST
        assert patch_resp.json()["error"]["code"] == "validation_error"
