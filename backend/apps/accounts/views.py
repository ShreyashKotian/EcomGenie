from __future__ import annotations

from typing import Any

from axes.helpers import get_lockout_message
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import QuerySet
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotFound,
    PermissionDenied,
    ValidationError,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.throttling import EdgeScopedRateThrottle
from apps.orders.permissions import IsOwner

from .models import SavedAddress
from .serializers import RegisterSerializer, SavedAddressSerializer, UserSerializer

MAX_SAVED_ADDRESSES = 20

User = get_user_model()


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age,
        path=settings.REFRESH_COOKIE_PATH,
        domain=settings.REFRESH_COOKIE_DOMAIN,
        secure=settings.REFRESH_COOKIE_SECURE,
        httponly=settings.REFRESH_COOKIE_HTTPONLY,
        samesite=settings.REFRESH_COOKIE_SAMESITE,
    )


def _clear_refresh_cookie(response: Response) -> None:
    cookie_name = settings.REFRESH_COOKIE_NAME
    secure = settings.REFRESH_COOKIE_SECURE or cookie_name.startswith(
        ("__Secure-", "__Host-")
    )
    response.set_cookie(
        key=cookie_name,
        value="",
        max_age=0,
        expires="Thu, 01 Jan 1970 00:00:00 GMT",
        path=settings.REFRESH_COOKIE_PATH,
        domain=settings.REFRESH_COOKIE_DOMAIN,
        secure=secure,
        httponly=settings.REFRESH_COOKIE_HTTPONLY,
        samesite=settings.REFRESH_COOKIE_SAMESITE,
    )


def _enforce_exact_origin(request: Request) -> None:
    origin = request.headers.get("Origin")
    if origin != settings.FRONTEND_ORIGIN:
        raise PermissionDenied(detail="Origin header does not match FRONTEND_ORIGIN.")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfTokenView(APIView):
    """Issues csrftoken cookie and returns CSRF token string for SPA bootstrap."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []

    def get(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        django_request = getattr(request, "_request", request)
        response = Response(
            {"csrf_token": get_token(django_request)},
            status=status.HTTP_200_OK,
        )
        response["Cache-Control"] = "no-store"
        return response


class RegisterView(APIView):
    """Registers a new customer account and issues in-memory access JWT + HttpOnly refresh cookie."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes = [EdgeScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        response = Response(
            {
                "access": str(refresh.access_token),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )
        _set_refresh_cookie(response, str(refresh))
        response["Cache-Control"] = "no-store"
        return response


@method_decorator(transaction.non_atomic_requests, name="dispatch")
class LoginView(APIView):
    """
    Authenticates via stock TokenObtainPairSerializer (preserving email kwargs for django-axes).
    Runs outside ATOMIC_REQUESTS so failed AccessAttempt rows are never rolled back.
    """

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes = [EdgeScopedRateThrottle]
    throttle_scope = "auth"

    def get_authenticate_header(self, request: Request) -> str:
        return 'Bearer realm="api"'

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        django_request = getattr(request, "_request", request)
        serializer = TokenObtainPairSerializer(
            data=request.data,
            context={"request": django_request},
        )
        try:
            serializer.is_valid(raise_exception=True)
        except AuthenticationFailed as exc:
            if getattr(django_request, "axes_locked_out", False):
                django_request.axes_locked_out = False
                raise PermissionDenied(detail=get_lockout_message()) from exc
            raise

        validated = serializer.validated_data
        response = Response(
            {
                "access": validated["access"],
                "user": UserSerializer(serializer.user).data,
            },
            status=status.HTTP_200_OK,
        )
        _set_refresh_cookie(response, validated["refresh"])
        response["Cache-Control"] = "no-store"
        return response


@method_decorator(csrf_protect, name="dispatch")
class CookieTokenRefreshView(APIView):
    """
    Rotates and blacklists single-use HttpOnly refresh token cookie.
    Enforces both Django CSRF protection and exact Origin == settings.FRONTEND_ORIGIN pinning.
    """

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []

    def get_authenticate_header(self, request: Request) -> str:
        return 'Bearer realm="api"'

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        _enforce_exact_origin(request)

        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not raw_refresh:
            raise AuthenticationFailed("Refresh token cookie is missing.")

        serializer = TokenRefreshSerializer(data={"refresh": raw_refresh})
        try:
            serializer.is_valid(raise_exception=True)
        except (TokenError, User.DoesNotExist) as exc:
            raise InvalidToken("Refresh token is invalid or expired.") from exc

        validated = serializer.validated_data
        response = Response(
            {"access": validated["access"]},
            status=status.HTTP_200_OK,
        )
        rotated_refresh = validated.get("refresh")
        if rotated_refresh:
            _set_refresh_cookie(response, rotated_refresh)
        response["Cache-Control"] = "no-store"
        return response


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    """
    Blacklists active refresh token, clears HttpOnly refresh cookie, and emits Clear-Site-Data.
    Enforces both Django CSRF protection and exact Origin == settings.FRONTEND_ORIGIN pinning.
    """

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes: list[type] = []

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        _enforce_exact_origin(request)

        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if raw_refresh:
            try:
                RefreshToken(raw_refresh).blacklist()
            except TokenError:
                pass

        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_refresh_cookie(response)
        response["Clear-Site-Data"] = '"cookies", "storage", "cache"'
        response["Cache-Control"] = "no-store"
        return response


class MeView(APIView):
    """Returns authenticated UserDTO for the current Bearer access JWT."""

    permission_classes = [IsAuthenticated]
    throttle_classes: list[type] = []

    def get(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        response = Response(
            UserSerializer(request.user).data,
            status=status.HTTP_200_OK,
        )
        response["Cache-Control"] = "no-store"
        return response


class _BaseSavedAddressView(APIView):
    """Base view enforcing authenticated ownership scoping for SavedAddress endpoints."""

    permission_classes = [IsAuthenticated, IsOwner]
    throttle_classes: list[type] = []
    pagination_class = None

    def get_queryset(self) -> QuerySet[SavedAddress]:
        return SavedAddress.objects.filter(user=self.request.user)


class SavedAddressListCreateView(_BaseSavedAddressView):
    """GET / POST /api/auth/addresses/ — lists and creates saved shipping addresses."""

    def get(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        addresses = self.get_queryset().order_by("-is_default", "-updated_at")
        response = Response(
            SavedAddressSerializer(addresses, many=True).data,
            status=status.HTTP_200_OK,
        )
        response["Cache-Control"] = "no-store"
        return response

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = SavedAddressSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            User.objects.select_for_update().only("id").get(pk=request.user.pk)
            existing = list(
                self.get_queryset().select_for_update()
            )
            if len(existing) >= MAX_SAVED_ADDRESSES:
                raise ValidationError(
                    f"Maximum of {MAX_SAVED_ADDRESSES} saved addresses allowed per user."
                )

            is_default = bool(serializer.validated_data.get("is_default", False))
            if not existing:
                is_default = True
            elif is_default:
                SavedAddress.objects.filter(
                    user=request.user, is_default=True
                ).update(is_default=False)

            address = serializer.save(user=request.user, is_default=is_default)

        response = Response(
            SavedAddressSerializer(address).data,
            status=status.HTTP_201_CREATED,
        )
        response["Cache-Control"] = "no-store"
        return response


class SavedAddressDetailView(_BaseSavedAddressView):
    """PATCH / DELETE /api/auth/addresses/<uuid:pk>/ — updates or removes an owned address."""

    def patch(self, request: Request, pk: Any, *args: Any, **kwargs: Any) -> Response:
        with transaction.atomic():
            User.objects.select_for_update().only("id").get(pk=request.user.pk)
            addresses = list(self.get_queryset().select_for_update())
            address = next((addr for addr in addresses if addr.pk == pk), None)
            if address is None:
                raise NotFound("Saved address not found.")

            self.check_object_permissions(request, address)

            serializer = SavedAddressSerializer(
                address, data=request.data, partial=True
            )
            serializer.is_valid(raise_exception=True)

            if serializer.validated_data.get("is_default") is True:
                SavedAddress.objects.filter(
                    user=request.user, is_default=True
                ).exclude(pk=address.pk).update(is_default=False)

            address = serializer.save()

        response = Response(
            SavedAddressSerializer(address).data,
            status=status.HTTP_200_OK,
        )
        response["Cache-Control"] = "no-store"
        return response

    def delete(self, request: Request, pk: Any, *args: Any, **kwargs: Any) -> Response:
        with transaction.atomic():
            User.objects.select_for_update().only("id").get(pk=request.user.pk)
            addresses = list(self.get_queryset().select_for_update())
            address = next((addr for addr in addresses if addr.pk == pk), None)
            if address is None:
                raise NotFound("Saved address not found.")

            self.check_object_permissions(request, address)

            was_default = address.is_default
            address.delete()

            if was_default:
                next_default = (
                    SavedAddress.objects.filter(user=request.user)
                    .order_by("-updated_at", "-created_at")
                    .first()
                )
                if next_default is not None:
                    next_default.is_default = True
                    next_default.save(update_fields=["is_default"])

        response = Response(status=status.HTTP_204_NO_CONTENT)
        response["Cache-Control"] = "no-store"
        return response
