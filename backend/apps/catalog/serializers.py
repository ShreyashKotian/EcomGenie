from __future__ import annotations

from rest_framework import serializers

from .models import Category, Product, ProductVariant


class CategorySerializer(serializers.ModelSerializer):
    """Category DTO for GET /api/categories/ (CONTRACTS.md §5.2)."""

    parent = serializers.UUIDField(source="parent_id", allow_null=True, read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "parent")
        read_only_fields = fields


class ProductListCategorySerializer(serializers.ModelSerializer):
    """Nested category summary for ProductListItemDTO (CONTRACTS.md §5.2)."""

    class Meta:
        model = Category
        fields = ("name", "slug")
        read_only_fields = fields


class ProductDetailCategorySerializer(serializers.ModelSerializer):
    """Nested category summary for ProductDetailDTO (CONTRACTS.md §5.2)."""

    class Meta:
        model = Category
        fields = ("id", "name", "slug")
        read_only_fields = fields


class ProductVariantSerializer(serializers.ModelSerializer):
    """Active variant DTO nested inside ProductDetailDTO (CONTRACTS.md §5.2)."""

    class Meta:
        model = ProductVariant
        fields = ("id", "sku", "size", "color", "price", "stock", "image_url")
        read_only_fields = fields


class ProductListSerializer(serializers.ModelSerializer):
    """Paginated catalog card DTO for GET /api/products/ (CONTRACTS.md §5.2)."""

    category = ProductListCategorySerializer(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "base_price",
            "primary_image_url",
            "in_stock",
        )
        read_only_fields = fields


class ProductDetailSerializer(serializers.ModelSerializer):
    """Full product detail DTO for GET /api/products/<slug>/ (CONTRACTS.md §5.2)."""

    category = ProductDetailCategorySerializer(read_only=True)
    gallery_images = serializers.SerializerMethodField()
    variants = ProductVariantSerializer(
        source="active_variants", many=True, read_only=True
    )

    class Meta:
        model = Product
        fields = (
            "id",
            "title",
            "slug",
            "description",
            "category",
            "base_price",
            "primary_image_url",
            "gallery_images",
            "variants",
        )
        read_only_fields = fields

    def get_gallery_images(self, obj: Product) -> list[str]:
        gallery = [
            url for url in (obj.gallery_images or []) if isinstance(url, str) and url
        ]
        if gallery:
            return gallery
        if obj.primary_image_url:
            return [obj.primary_image_url]
        return []
