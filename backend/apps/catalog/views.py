from __future__ import annotations

from typing import Any

from django.db.models import Exists, OuterRef, Prefetch, Q, QuerySet
from django.http import Http404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from .filters import ProductFilter
from .models import Category, Product, ProductVariant
from .serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)


class ProductOrderingFilter(OrderingFilter):
    """Restricts catalog ordering strictly to CONTRACTS.md §5.2 terms with deterministic PK tie-breaker."""

    ALLOWED_TERMS = frozenset({"base_price", "-base_price", "-created_at"})

    def get_ordering(
        self, request: Request, queryset: QuerySet, view: Any
    ) -> list[str]:
        params = request.query_params.get(self.ordering_param)
        if params:
            terms = [
                param.strip()
                for param in params.split(",")
                if param.strip() in self.ALLOWED_TERMS
            ]
            if terms:
                return [*terms, "id"]
        default_ordering = getattr(view, "ordering", ("-created_at",))
        return [*default_ordering, "id"]


class _CatalogCacheControlMixin:
    """Preserves browser bfcache on public catalog endpoints (Blueprint §3.3)."""

    def finalize_response(
        self, request: Request, response: Response, *args: Any, **kwargs: Any
    ) -> Response:
        response = super().finalize_response(request, response, *args, **kwargs)  # type: ignore[misc]
        response["Cache-Control"] = "no-cache"
        return response


class CategoryListView(_CatalogCacheControlMixin, generics.ListAPIView):
    """Unpaginated active category listing: GET /api/categories/."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []
    pagination_class = None
    serializer_class = CategorySerializer

    def get_queryset(self) -> QuerySet[Category]:
        return Category.objects.filter(is_active=True).order_by("name", "id")


class ActiveProductSearchFilter(SearchFilter):
    """Searches title, description, or active variant SKUs without join duplicates."""

    def filter_queryset(
        self, request: Request, queryset: QuerySet, view: Any
    ) -> QuerySet:
        search_terms = self.get_search_terms(request)
        if not search_terms:
            return queryset

        conditions = Q()
        for term in search_terms:
            active_sku_exists = Exists(
                ProductVariant.objects.filter(
                    product=OuterRef("pk"),
                    is_active=True,
                    sku__icontains=term,
                )
            )
            conditions &= (
                Q(title__icontains=term)
                | Q(description__icontains=term)
                | active_sku_exists
            )
        return queryset.filter(conditions)


class ProductListView(_CatalogCacheControlMixin, generics.ListAPIView):
    """Paginated (20/page), filterable, searchable active product listing: GET /api/products/."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []
    serializer_class = ProductListSerializer
    filter_backends = (
        DjangoFilterBackend,
        ActiveProductSearchFilter,
        ProductOrderingFilter,
    )
    filterset_class = ProductFilter
    ordering_fields = ("base_price", "created_at")
    ordering = ("-created_at",)

    def get_queryset(self) -> QuerySet[Product]:
        in_stock_subquery = ProductVariant.objects.filter(
            product=OuterRef("pk"),
            is_active=True,
            stock__gt=0,
        )
        return (
            Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category")
            .annotate(in_stock=Exists(in_stock_subquery))
        )


class ProductDetailView(_CatalogCacheControlMixin, generics.RetrieveAPIView):
    """Active product detail with active variants: GET /api/products/<slug>/."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"

    def get_queryset(self) -> QuerySet[Product]:
        active_variants_prefetch = Prefetch(
            "variants",
            queryset=ProductVariant.objects.filter(is_active=True).order_by(
                "price", "sku"
            ),
            to_attr="active_variants",
        )
        return (
            Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category")
            .prefetch_related(active_variants_prefetch)
        )

    def get_object(self) -> Product:
        try:
            return super().get_object()
        except Http404 as exc:
            raise NotFound("Product not found.") from exc
