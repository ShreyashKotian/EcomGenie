from __future__ import annotations

from typing import Any

from axes.helpers import get_lockout_message
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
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

from .serializers import RegisterSerializer, UserSerializer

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
