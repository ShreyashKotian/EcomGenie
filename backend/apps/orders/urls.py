from django.urls import path

from .views import (
    CartDetailView,
    CartItemCreateView,
    CartItemDetailView,
    CartMergeView,
)

app_name = "orders"

urlpatterns = [
    path("cart/", CartDetailView.as_view(), name="cart-detail"),
    path("cart/items/", CartItemCreateView.as_view(), name="cart-item-create"),
    path(
        "cart/items/<uuid:item_id>/",
        CartItemDetailView.as_view(),
        name="cart-item-detail",
    ),
    path("cart/merge/", CartMergeView.as_view(), name="cart-merge"),
]
