from __future__ import annotations

import pytest
from axes.models import AccessAttempt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.views import LoginView

User = get_user_model()


@pytest.fixture(autouse=True)
def clear_cache_and_axes():
    cache.clear()
    yield
    cache.clear()


def _bootstrap_csrf(client: APIClient) -> str:
    resp = client.get("/api/auth/csrf/")
    assert resp.status_code == status.HTTP_200_OK
    token = resp.json()["csrf_token"]
    assert token
    assert "csrftoken" in resp.cookies
    return token


@pytest.mark.django_db
class TestAuthEndpoints:
    def test_csrf_bootstrap_sets_cookie_and_returns_token(self):
        client = APIClient(enforce_csrf_checks=True)
        resp = client.get("/api/auth/csrf/")

        assert resp.status_code == status.HTTP_200_OK
        body = resp.json()
        assert isinstance(body.get("csrf_token"), str)
        assert len(body["csrf_token"]) >= 32
        assert "csrftoken" in resp.cookies
        assert resp["Cache-Control"] == "no-store"

    def test_register_creates_argon2_user_and_sets_httponly_refresh_cookie(self):
        client = APIClient()
        payload = {
            "email": "Alice.Shopper@Example.com",
            "username": "aliceshopper",
            "password": "V3ryStr0ng!Password2026",
            "phone": "+919876543210",
            "is_staff": True,  # Must be ignored
        }
        resp = client.post("/api/auth/register/", payload, format="json")

        assert resp.status_code == status.HTTP_201_CREATED
        data = resp.json()
        assert "access" in data and isinstance(data["access"], str)
        assert "refresh" not in data

        user_dto = data["user"]
        assert set(user_dto.keys()) == {"id", "email", "username", "phone", "is_staff"}
        assert user_dto["email"] == "alice.shopper@example.com"
        assert user_dto["username"] == "aliceshopper"
        assert user_dto["phone"] == "+919876543210"
        assert user_dto["is_staff"] is False

        cookie = resp.cookies.get(settings.REFRESH_COOKIE_NAME)
        assert cookie is not None
        assert cookie.value != ""
        assert cookie["httponly"] is True
        assert cookie["samesite"].lower() == "lax"
        assert cookie["path"] == settings.REFRESH_COOKIE_PATH

        db_user = User.objects.get(email="alice.shopper@example.com")
        assert db_user.password.startswith("argon2")
        assert db_user.is_staff is False
        assert db_user.is_superuser is False

    def test_register_rejects_duplicate_email_and_weak_password_with_standard_envelope(self):
        User.objects.create_user(
            username="existing",
            email="taken@example.com",
            password="V3ryStr0ng!Password2026",
        )
        client = APIClient()

        dup_resp = client.post(
            "/api/auth/register/",
            {
                "email": "TAKEN@example.com",
                "username": "newuser",
                "password": "V3ryStr0ng!Password2026",
            },
            format="json",
        )
        assert dup_resp.status_code == status.HTTP_400_BAD_REQUEST
        dup_err = dup_resp.json()["error"]
        assert dup_err["code"] == "validation_error"
        assert "email" in dup_err["fields"]

        weak_resp = client.post(
            "/api/auth/register/",
            {
                "email": "fresh@example.com",
                "username": "freshuser",
                "password": "short123",  # < 10 chars
            },
            format="json",
        )
        assert weak_resp.status_code == status.HTTP_400_BAD_REQUEST
        weak_err = weak_resp.json()["error"]
        assert weak_err["code"] == "validation_error"
        assert "password" in weak_err["fields"]

    def test_login_and_me_endpoint(self):
        user = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="Str0ng!LoginPass#99",
            phone="+14155550101",
        )
        client = APIClient()

        unauth_me = client.get("/api/auth/me/")
        assert unauth_me.status_code == status.HTTP_401_UNAUTHORIZED
        assert unauth_me.json()["error"]["code"] == "authentication_failed"
        assert unauth_me.json()["error"]["fields"] == {}

        bad_login = client.post(
            "/api/auth/login/",
            {"email": "bob@example.com", "password": "WrongPassword!123"},
            format="json",
        )
        assert bad_login.status_code == status.HTTP_401_UNAUTHORIZED
        assert bad_login.json()["error"]["code"] == "authentication_failed"

        login_resp = client.post(
            "/api/auth/login/",
            {"email": "bob@example.com", "password": "Str0ng!LoginPass#99"},
            format="json",
        )
        assert login_resp.status_code == status.HTTP_200_OK
        body = login_resp.json()
        assert "access" in body
        assert "refresh" not in body
        assert body["user"]["id"] == str(user.id)
        assert body["user"]["email"] == "bob@example.com"
        assert settings.REFRESH_COOKIE_NAME in login_resp.cookies

        client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access']}")
        me_resp = client.get("/api/auth/me/")
        assert me_resp.status_code == status.HTTP_200_OK
        assert me_resp.json() == {
            "id": str(user.id),
            "email": "bob@example.com",
            "username": "bob",
            "phone": "+14155550101",
            "is_staff": False,
        }

    def test_refresh_rotates_and_blacklists_previous_refresh_token(self):
        User.objects.create_user(
            username="carol",
            email="carol@example.com",
            password="Str0ng!RotatePass#11",
        )
        client = APIClient(enforce_csrf_checks=True)
        csrf_token = _bootstrap_csrf(client)

        login_resp = client.post(
            "/api/auth/login/",
            {"email": "carol@example.com", "password": "Str0ng!RotatePass#11"},
            format="json",
        )
        assert login_resp.status_code == status.HTTP_200_OK
        rt1_raw = login_resp.cookies[settings.REFRESH_COOKIE_NAME].value
        rt1_jti = RefreshToken(rt1_raw)["jti"]

        refresh_resp = client.post(
            "/api/auth/token/refresh/",
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
        )
        assert refresh_resp.status_code == status.HTTP_200_OK
        refresh_body = refresh_resp.json()
        assert set(refresh_body.keys()) == {"access"}
        assert isinstance(refresh_body["access"], str)

        rt2_raw = refresh_resp.cookies[settings.REFRESH_COOKIE_NAME].value
        assert rt2_raw != rt1_raw
        assert BlacklistedToken.objects.filter(token__jti=rt1_jti).exists() is True

        # Replay of rotated/blacklisted rt1 must be rejected with 401
        client.cookies[settings.REFRESH_COOKIE_NAME] = rt1_raw
        replay_resp = client.post(
            "/api/auth/token/refresh/",
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
        )
        assert replay_resp.status_code == status.HTTP_401_UNAUTHORIZED
        assert replay_resp.json()["error"]["code"] == "authentication_failed"

    def test_refresh_and_logout_enforce_csrf_and_exact_origin_pinning(self):
        User.objects.create_user(
            username="dave",
            email="dave@example.com",
            password="Str0ng!OriginPass#22",
        )
        client = APIClient(enforce_csrf_checks=True)
        csrf_token = _bootstrap_csrf(client)

        login_resp = client.post(
            "/api/auth/login/",
            {"email": "dave@example.com", "password": "Str0ng!OriginPass#22"},
            format="json",
        )
        assert login_resp.status_code == status.HTTP_200_OK

        for endpoint in ("/api/auth/token/refresh/", "/api/auth/logout/"):
            # 1. Missing X-CSRFToken -> 403
            no_csrf = client.post(
                endpoint,
                HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
            )
            assert no_csrf.status_code == status.HTTP_403_FORBIDDEN

            # 2. Invalid X-CSRFToken -> 403
            bad_csrf = client.post(
                endpoint,
                HTTP_X_CSRFTOKEN="invalid-csrf-token-value",
                HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
            )
            assert bad_csrf.status_code == status.HTTP_403_FORBIDDEN

            # 3. Missing Origin header (even with valid CSRF token) -> 403
            no_origin = client.post(
                endpoint,
                HTTP_X_CSRFTOKEN=csrf_token,
            )
            assert no_origin.status_code == status.HTTP_403_FORBIDDEN

            # 4. Sibling subdomain Origin (even if in CSRF_TRUSTED_ORIGINS) -> 403
            sibling_origin = "https://blog.yourdomain.com"
            with override_settings(
                CSRF_TRUSTED_ORIGINS=[settings.FRONTEND_ORIGIN, sibling_origin]
            ):
                wrong_origin = client.post(
                    endpoint,
                    HTTP_X_CSRFTOKEN=csrf_token,
                    HTTP_ORIGIN=sibling_origin,
                )
                assert wrong_origin.status_code == status.HTTP_403_FORBIDDEN
                assert wrong_origin.json()["error"]["code"] == "permission_denied"

    def test_logout_blacklists_token_clears_cookie_and_emits_clear_site_data(self):
        User.objects.create_user(
            username="erin",
            email="erin@example.com",
            password="Str0ng!LogoutPass#33",
        )
        client = APIClient(enforce_csrf_checks=True)
        csrf_token = _bootstrap_csrf(client)

        login_resp = client.post(
            "/api/auth/login/",
            {"email": "erin@example.com", "password": "Str0ng!LogoutPass#33"},
            format="json",
        )
        assert login_resp.status_code == status.HTTP_200_OK
        rt_raw = login_resp.cookies[settings.REFRESH_COOKIE_NAME].value
        rt_jti = RefreshToken(rt_raw)["jti"]

        logout_resp = client.post(
            "/api/auth/logout/",
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
        )
        assert logout_resp.status_code == status.HTTP_204_NO_CONTENT
        assert logout_resp["Clear-Site-Data"] == '"cookies", "storage", "cache"'
        cleared_cookie = logout_resp.cookies[settings.REFRESH_COOKIE_NAME]
        assert cleared_cookie.value == ""
        assert int(cleared_cookie["max-age"]) == 0
        assert BlacklistedToken.objects.filter(token__jti=rt_jti).exists() is True

        # Replaying blacklisted refresh cookie after logout must fail
        client.cookies[settings.REFRESH_COOKIE_NAME] = rt_raw
        replay_resp = client.post(
            "/api/auth/token/refresh/",
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
        )
        assert replay_resp.status_code == status.HTTP_401_UNAUTHORIZED

    def test_axes_five_failed_logins_lock_out_sixth_valid_password_attempt(self):
        assert "default" in getattr(LoginView.as_view(), "_non_atomic_requests", set())

        email = "alice@example.com"
        valid_password = "Str0ng!AxesLockout#55"
        User.objects.create_user(
            username="alice_axes",
            email=email,
            password=valid_password,
        )

        client = APIClient()
        client_ip = "198.51.100.77"

        for i in range(5):
            resp = client.post(
                "/api/auth/login/",
                {"email": email, "password": f"WrongPassword#{i}"},
                format="json",
                REMOTE_ADDR=client_ip,
            )
            assert resp.status_code in (
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            )

        attempt = AccessAttempt.objects.filter(username=email).first()
        assert attempt is not None
        assert attempt.username == email
        assert AccessAttempt.objects.filter(username__isnull=True).exists() is False
        assert attempt.failures_since_start >= 5

        # Clear 1-minute DRF rate-throttle bucket so the 6th request reaches django-axes
        # inside its 15-minute lockout window instead of being short-circuited by 429.
        cache.clear()

        sixth_resp = client.post(
            "/api/auth/login/",
            {"email": email, "password": valid_password},
            format="json",
            REMOTE_ADDR=client_ip,
        )
        assert sixth_resp.status_code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        )
        assert "access" not in sixth_resp.json()
        assert settings.REFRESH_COOKIE_NAME not in sixth_resp.cookies

    def test_auth_scope_rate_throttle_limits_burst_above_five_per_minute(self):
        client = APIClient()
        statuses = []
        for i in range(6):
            resp = client.post(
                "/api/auth/register/",
                {"email": "not-an-email", "username": f"u{i}", "password": "x"},
                format="json",
                REMOTE_ADDR="198.51.100.88",
            )
            statuses.append(resp.status_code)

        assert statuses[:5] == [status.HTTP_400_BAD_REQUEST] * 5
        assert statuses[5] == status.HTTP_429_TOO_MANY_REQUESTS
