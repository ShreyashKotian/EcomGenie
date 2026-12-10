from __future__ import annotations

from django.conf import settings
from django.contrib import admin
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.utils.html import format_html
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.admin import TabularInline as UnfoldTabularInline
from unfold.contrib.filters.admin import RangeDateFilter, RangeNumericFilter
from unfold.decorators import display

from .forms import ProductAdminForm, ProductVariantAdminForm
from .models import Category, Product, ProductVariant


@admin.register(Category)
class CategoryAdmin(UnfoldModelAdmin):
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True

    list_display = ("name", "slug", "parent", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("id",)


class ProductVariantInline(UnfoldTabularInline):
    model = ProductVariant
    form = ProductVariantAdminForm
    extra = 1
    tab = True
    fields = ("sku", "size", "color", "price", "stock", "image_url", "is_active")


@admin.register(Product)
class ProductAdmin(UnfoldModelAdmin):
    form = ProductAdminForm
    inlines = [ProductVariantInline]
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True
    list_select_related = ("category",)

    list_display = (
        "thumbnail_preview",
        "title",
        "slug",
        "category",
        "base_price_inr",
        "variant_count_display",
        "total_stock_display",
        "is_active",
        "created_at",
    )
    list_display_links = ("title",)
    list_filter = (
        "is_active",
        "category",
        ("base_price", RangeNumericFilter),
        ("created_at", RangeDateFilter),
    )
    search_fields = ("title", "slug", "variants__sku")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("id", "created_at", "updated_at")

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                variant_count=Count("variants", distinct=True),
                total_stock=Coalesce(
                    Sum("variants__stock", filter=Q(variants__is_active=True)), 0
                ),
            )
        )

    @display(description="Preview")
    def thumbnail_preview(self, obj: Product) -> str:
        raw_url = (obj.primary_image_url or "").strip()
        if not raw_url:
            return "—"
        if raw_url.startswith("/products/"):
            resolved = f"{settings.FRONTEND_ORIGIN.rstrip('/')}{raw_url}"
        elif raw_url.lower().startswith("https://"):
            resolved = raw_url
        else:
            return "—"
        return format_html(
            '<img src="{}" alt="{}" class="h-10 w-10 rounded object-cover border border-base-200 dark:border-base-700" loading="lazy" />',
            resolved,
            obj.title,
        )

    @display(description="Base Price (INR)", ordering="base_price")
    def base_price_inr(self, obj: Product) -> str:
        return f"₹{obj.base_price:,.2f}"

    @display(description="Variants", ordering="variant_count")
    def variant_count_display(self, obj: Product) -> int:
        return getattr(obj, "variant_count", 0)

    @display(description="Active Stock", ordering="total_stock")
    def total_stock_display(self, obj: Product) -> int:
        return getattr(obj, "total_stock", 0)
