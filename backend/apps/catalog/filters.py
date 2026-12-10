from __future__ import annotations

import django_filters

from .models import Product


class ProductFilter(django_filters.FilterSet):
    """Price range and case-insensitive category slug filter for GET /api/products/."""

    min_price = django_filters.NumberFilter(field_name="base_price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="base_price", lookup_expr="lte")
    category = django_filters.CharFilter(
        field_name="category__slug", lookup_expr="iexact"
    )

    class Meta:
        model = Product
        fields = ["category", "min_price", "max_price"]
