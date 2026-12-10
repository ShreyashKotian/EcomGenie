from django.urls import path

from .views import (
    CookieTokenRefreshView,
    CsrfTokenView,
    LoginView,
    LogoutView,
    MeView,
    RegisterView,
    SavedAddressDetailView,
    SavedAddressListCreateView,
)

app_name = "accounts"

urlpatterns = [
    path("csrf/", CsrfTokenView.as_view(), name="csrf"),
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", CookieTokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("addresses/", SavedAddressListCreateView.as_view(), name="address-list"),
    path(
        "addresses/<uuid:pk>/",
        SavedAddressDetailView.as_view(),
        name="address-detail",
    ),
]
