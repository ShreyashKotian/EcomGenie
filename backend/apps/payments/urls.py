from django.urls import path

from .views import RazorpayWebhookView, StripeWebhookView, WebhookRouterView

app_name = "payments"

urlpatterns = [
    path(
        "payments/webhook/razorpay/",
        RazorpayWebhookView.as_view(),
        name="webhook-razorpay",
    ),
    path(
        "payments/webhook/stripe/",
        StripeWebhookView.as_view(),
        name="webhook-stripe",
    ),
    path(
        "payments/webhook/",
        WebhookRouterView.as_view(),
        name="webhook-router",
    ),
]
