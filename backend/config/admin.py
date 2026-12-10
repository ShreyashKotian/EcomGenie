from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db.models import Sum
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django_otp import user_has_device
from two_factor.admin import AdminSiteOTPRequired
from unfold.sites import UnfoldAdminSite

LOW_STOCK_THRESHOLD = 5
PAID_ORDER_STATUSES = ("PAID", "SHIPPED")


class EnforceOTPAdminSite(AdminSiteOTPRequired, UnfoldAdminSite):
    """Enforces staff TOTP verification on top of UnfoldAdminSite without weakening has_permission()."""

    def has_permission(self, request):
        return super().has_permission(request)

    def login(self, request, extra_context=None):
        if (
            request.user.is_authenticated
            and request.user.is_active
            and request.user.is_staff
        ):
            if not user_has_device(request.user):
                return redirect(reverse("two_factor:setup"))
        return super().login(request, extra_context=extra_context)


def environment_callback(request) -> list[str]:
    """Return Unfold environment badge label and color."""
    if settings.DEBUG:
        return ["Development", "warning"]
    return ["Production", "success"]


def pending_orders_badge_callback(request) -> str:
    """Return pending order count string for sidebar badge when > 0."""
    from apps.orders.models import Order

    cnt = Order.objects.filter(status=Order.Status.PENDING).count()
    return str(cnt) if cnt > 0 else ""


def new_inquiries_badge_callback(request) -> str:
    """Return new customer inquiry count string for sidebar badge when > 0."""
    from apps.core.models import ContactInquiry

    cnt = ContactInquiry.objects.filter(status=ContactInquiry.Status.NEW).count()
    return str(cnt) if cnt > 0 else ""


def dashboard_callback(request, context: dict) -> dict:
    """Populate Unfold admin index KPIs, recent orders table, and low-stock table."""
    from apps.catalog.models import Product, ProductVariant
    from apps.orders.models import Order

    paid_revenue = (
        Order.objects.filter(status__in=PAID_ORDER_STATUSES).aggregate(
            total=Sum("total_amount")
        )["total"]
        or Decimal("0.00")
    )
    total_orders = Order.objects.count()
    paid_orders_count = Order.objects.filter(status__in=PAID_ORDER_STATUSES).count()
    pending_orders_count = Order.objects.filter(status=Order.Status.PENDING).count()

    active_products = Product.objects.filter(is_active=True).count()
    active_variants = ProductVariant.objects.filter(
        is_active=True, product__is_active=True
    ).count()

    low_stock_qs = ProductVariant.objects.filter(
        is_active=True,
        product__is_active=True,
        stock__lte=LOW_STOCK_THRESHOLD,
    )
    low_stock_count = low_stock_qs.count()
    out_of_stock_count = low_stock_qs.filter(stock=0).count()

    orders_url = reverse("admin:orders_order_changelist")
    products_url = reverse("admin:catalog_product_changelist")

    context["dashboard_kpis"] = [
        {
            "label": "Paid INR Revenue",
            "value": f"₹{paid_revenue:,.2f}",
            "caption": f"Across {paid_orders_count:,} paid orders",
            "badge": settings.STORE_CURRENCY,
            "href": f"{orders_url}?status__exact={Order.Status.PAID}",
        },
        {
            "label": "Orders",
            "value": f"{total_orders:,}",
            "caption": f"{paid_orders_count:,} paid · {pending_orders_count:,} pending",
            "badge": f"{pending_orders_count} pending" if pending_orders_count else "Clear",
            "href": orders_url,
        },
        {
            "label": "Active Products",
            "value": f"{active_products:,}",
            "caption": f"{active_variants:,} active variants",
            "badge": "Catalog",
            "href": products_url,
        },
        {
            "label": "Low Stock",
            "value": f"{low_stock_count:,}",
            "caption": f"≤ {LOW_STOCK_THRESHOLD} units · {out_of_stock_count:,} out of stock",
            "badge": "Restock" if low_stock_count > 0 else "Healthy",
            "href": f"{products_url}?is_active__exact=1",
        },
    ]

    recent_orders = (
        Order.objects.select_related("user")
        .order_by("-created_at")[:8]
    )
    context["recent_orders_table"] = {
        "headers": ["Order", "Customer", "Status", "Total", "Created"],
        "rows": [
            [
                format_html(
                    '<a href="{}" class="font-medium text-primary-600 hover:underline">{}</a>',
                    reverse("admin:orders_order_change", args=[order.pk]),
                    order.order_number,
                ),
                order.user.email,
                order.get_status_display(),
                f"₹{order.total_amount:,.2f}",
                timezone.localtime(order.created_at).strftime("%Y-%m-%d %H:%M"),
            ]
            for order in recent_orders
        ],
    }

    low_stock_variants = low_stock_qs.select_related("product").order_by("stock", "sku")[:8]
    context["low_stock_table"] = {
        "headers": ["SKU", "Product", "Variant", "Stock"],
        "rows": [
            [
                format_html(
                    '<a href="{}" class="font-medium text-primary-600 hover:underline">{}</a>',
                    reverse("admin:catalog_product_change", args=[variant.product_id]),
                    variant.sku,
                ),
                variant.product.title,
                " / ".join(filter(None, (variant.size, variant.color))) or "Standard",
                str(variant.stock),
            ]
            for variant in low_stock_variants
        ],
    }

    return context
