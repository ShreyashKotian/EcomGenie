from django.urls import path

from .views import (
    CartDetailView,
    CartItemCreateView,
    CartItemDetailView,
    CartMergeView,
    CheckoutView,
    CouponValidateView,
    OrderViewSet,
)

app_name = "orders"

order_list_view = OrderViewSet.as_view({"get": "list"})
order_detail_view = OrderViewSet.as_view({"get": "retrieve"})

urlpatterns = [
    path("cart/", CartDetailView.as_view(), name="cart-detail"),
    path("cart/items/", CartItemCreateView.as_view(), name="cart-item-create"),
    path(
        "cart/items/<uuid:item_id>/",
        CartItemDetailView.as_view(),
        name="cart-item-detail",
    ),
    path("cart/merge/", CartMergeView.as_view(), name="cart-merge"),
    path("coupons/validate/", CouponValidateView.as_view(), name="coupon-validate"),
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("orders/", order_list_view, name="order-list"),
    path("orders/<uuid:pk>/", order_detail_view, name="order-detail"),
]
