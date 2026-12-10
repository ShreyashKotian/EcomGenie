from __future__ import annotations

import json

from datetime import timedelta
from decimal import Decimal

import pytest
from axes.models import AccessAttempt
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.sites import UnfoldAdminSite

from apps.accounts.admin import UserAdmin
from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Coupon, Order
from apps.payments.models import Payment
from config.admin import (
    EnforceOTPAdminSite,
    environment_callback,
    pending_orders_badge_callback,
)

User = get_user_model()


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
class TestCspReportSecurity:
    @pytest.mark.parametrize(
        "content_type,payload",
        [
            (
                "application/reports+json",
                [
                    {
                        "type": "csp-violation",
                        "body": {
                            "documentURL": "https://www.yourdomain.com/",
                            "blockedURL": "https://evil.example/x.js",
                            "effectiveDirective": "script-src-elem",
                        },
                    }
                ],
            ),
            (
                "application/csp-report",
                {
                    "csp-report": {
                        "document-uri": "https://www.yourdomain.com/",
                        "blocked-uri": "inline",
                        "violated-directive": "script-src",
                    }
                },
            ),
            (
                "application/json",
                {"csp-report": {"blocked-uri": "eval", "effective-directive": "script-src"}},
            ),
        ],
    )
    def test_csp_reports_accepts_browser_media_types(self, content_type, payload, caplog):
        client = APIClient()
        with caplog.at_level("WARNING"):
            resp = client.post(
                "/api/csp-reports/",
                data=json.dumps(payload),
                content_type=content_type,
            )
        assert resp.status_code == status.HTTP_204_NO_CONTENT
        assert any("CSP violation report received" in r.message for r in caplog.records)

    def test_csp_reports_bounded_read_blocks_multimegabyte_and_bad_content_length(self):
        client = APIClient()
        # > 2.5 MB (exceeds Django DATA_UPLOAD_MAX_MEMORY_SIZE) must cleanly return 413 without RequestDataTooBig
        three_mb_payload = b"{" + (b"X" * (3 * 1024 * 1024))
        resp = client.post(
            "/api/csp-reports/",
            data=three_mb_payload,
            content_type="application/reports+json",
        )
        assert resp.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE

        bad_cl_resp = client.post(
            "/api/csp-reports/",
            data=b"{}",
            content_type="application/csp-report",
            CONTENT_LENGTH="not-an-int",
        )
        assert bad_cl_resp.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE

    def test_csp_reports_rejects_oversized_raw_body_before_json_parsing(self):
        client = APIClient()
        # Deliberately invalid JSON > 16,384 bytes: must return 413 (before parser 400)
        oversized_invalid_json = b"{" + (b"A" * 16_384)
        assert len(oversized_invalid_json) == 16_385

        resp = client.post(
            "/api/csp-reports/",
            data=oversized_invalid_json,
            content_type="application/csp-report",
        )
        assert resp.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE

        # Exact 16,384-byte valid JSON payload is accepted
        padding_len = 16_384 - len('{"csp-report":{"blocked-uri":""}}')
        exact_payload = json.dumps(
            {"csp-report": {"blocked-uri": "x" * padding_len}},
            separators=(",", ":"),
        ).encode("utf-8")
        assert len(exact_payload) == 16_384
        ok_resp = client.post(
            "/api/csp-reports/",
            data=exact_payload,
            content_type="application/csp-report",
        )
        assert ok_resp.status_code == status.HTTP_204_NO_CONTENT

    def test_csp_reports_throttle_resists_rotating_xff_header_spoofing(self):
        assert settings.REST_FRAMEWORK["NUM_PROXIES"] is None
        client = APIClient()
        body = json.dumps({"csp-report": {"blocked-uri": "https://evil.example"}})

        statuses = []
        for i in range(1, 36):
            resp = client.post(
                "/api/csp-reports/",
                data=body,
                content_type="application/csp-report",
                REMOTE_ADDR="54.1.2.3",
                HTTP_X_FORWARDED_FOR=f"203.0.113.{i}",
            )
            statuses.append(resp.status_code)

        assert statuses.count(status.HTTP_204_NO_CONTENT) == 30
        assert statuses.count(status.HTTP_429_TOO_MANY_REQUESTS) == 5
        assert statuses[:30] == [status.HTTP_204_NO_CONTENT] * 30
        assert statuses[30:] == [status.HTTP_429_TOO_MANY_REQUESTS] * 5

    def test_cors_preflight_allows_idempotency_key_header_for_checkout(self):
        client = APIClient()
        resp = client.options(
            "/api/checkout/",
            HTTP_ORIGIN=settings.FRONTEND_ORIGIN,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type,idempotency-key",
        )
        assert resp.status_code == status.HTTP_200_OK
        allowed_headers = resp.headers.get("Access-Control-Allow-Headers", "").lower()
        assert "idempotency-key" in allowed_headers


TEST_STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


@pytest.mark.django_db
class TestSecretOTPAdminSite:
    def test_admin_site_uses_enforce_otp_and_default_admin_path_returns_404(self):
        assert isinstance(admin.site, EnforceOTPAdminSite)
        assert isinstance(admin.site, UnfoldAdminSite)
        assert isinstance(admin.site._registry.get(User), UserAdmin)
        for model in (
            Group,
            TOTPDevice,
            StaticDevice,
            AccessAttempt,
            OutstandingToken,
            BlacklistedToken,
        ):
            assert isinstance(admin.site._registry.get(model), UnfoldModelAdmin)
        assert settings.ADMIN_URL != "admin/"

        client = Client()
        assert client.get("/admin/").status_code == status.HTTP_404_NOT_FOUND
        assert client.get("/admin/login/").status_code == status.HTTP_404_NOT_FOUND

    def test_two_factor_login_renders_unfold_2fa_shell_without_cdn(self):
        client = Client()
        with override_settings(STORAGES=TEST_STORAGES):
            resp = client.get("/account/login/")
        assert resp.status_code == status.HTTP_200_OK
        html = resp.content.decode("utf-8")
        assert "unfold/css/styles.css" in html
        assert "cdnjs.cloudflare.com" not in html

    def test_anonymous_and_non_staff_cannot_access_secret_admin(self):
        client = Client()
        secret_index = f"/{settings.ADMIN_URL}"
        secret_login = f"/{settings.ADMIN_URL}login/"

        anon_login_resp = client.get(secret_login)
        assert anon_login_resp.status_code == status.HTTP_302_FOUND
        assert reverse("two_factor:login") in anon_login_resp["Location"]

        customer = User.objects.create_user(
            username="regular_customer",
            email="customer@example.com",
            password="Str0ng!CustomerPass#1",
            is_staff=False,
        )
        client.force_login(customer)
        cust_resp = client.get(secret_index)
        assert cust_resp.status_code == status.HTTP_302_FOUND

    def test_unenrolled_staff_redirects_to_two_factor_setup_without_permission_bypass(self):
        staff = User.objects.create_user(
            username="unenrolled_staff",
            email="staff1@example.com",
            password="Str0ng!StaffPass#1",
            is_staff=True,
        )
        client = Client()
        client.force_login(staff)

        secret_index = f"/{settings.ADMIN_URL}"
        secret_login = f"/{settings.ADMIN_URL}login/"

        # Index must NOT render 200 without OTP verification
        index_resp = client.get(secret_index)
        assert index_resp.status_code == status.HTTP_302_FOUND

        # Admin login redirects unenrolled staff directly to two_factor:setup
        login_resp = client.get(secret_login)
        assert login_resp.status_code == status.HTTP_302_FOUND
        assert login_resp["Location"] == reverse("two_factor:setup")

    def test_enrolled_staff_requires_otp_verification_before_admin_access(self):
        staff = User.objects.create_user(
            username="enrolled_staff",
            email="staff2@example.com",
            password="Str0ng!StaffPass#2",
            is_staff=True,
        )
        device = TOTPDevice.objects.create(user=staff, name="default", confirmed=True)

        client = Client()
        client.force_login(staff)

        secret_index = f"/{settings.ADMIN_URL}"
        secret_login = f"/{settings.ADMIN_URL}login/"

        # Enrolled but unverified session redirects to two_factor:login (not setup, not 200)
        unverified_index = client.get(secret_index)
        assert unverified_index.status_code == status.HTTP_302_FOUND

        unverified_login = client.get(secret_login)
        assert unverified_login.status_code == status.HTTP_302_FOUND
        assert reverse("two_factor:login") in unverified_login["Location"]

        # Mark session OTP-verified with the confirmed TOTPDevice
        session = client.session
        session[DEVICE_ID_SESSION_KEY] = device.persistent_id
        session.save()

        with override_settings(STORAGES=TEST_STORAGES):
            verified_index = client.get(secret_index)
        assert verified_index.status_code == status.HTTP_200_OK
        assert "dashboard_kpis" in verified_index.context
        assert len(verified_index.context["dashboard_kpis"]) == 4
        assert "recent_orders_table" in verified_index.context
        assert "low_stock_table" in verified_index.context

    def test_otp_verified_staff_can_load_unfold_changelists_and_callbacks(self):
        superuser = User.objects.create_superuser(
            username="ops_superadmin",
            email="superadmin@example.com",
            password="Str0ng!SuperPass#9",
        )
        device = TOTPDevice.objects.create(user=superuser, name="default", confirmed=True)

        category = Category.objects.create(name="Apparel", slug="apparel", is_active=True)
        product = Product.objects.create(
            category=category,
            title="Merino Tee",
            slug="merino-tee",
            base_price=Decimal("1499.00"),
            primary_image_url="/products/merino-tee.webp",
            is_active=True,
        )
        ProductVariant.objects.create(
            product=product,
            sku="MERINO-M-BLK",
            size="M",
            color="Black",
            price=Decimal("1499.00"),
            stock=3,
            is_active=True,
        )
        now = timezone.now()
        coupon = Coupon.objects.create(
            code="WELCOME10",
            discount_type=Coupon.DiscountType.PERCENT,
            discount_value=Decimal("10.00"),
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=7),
            is_active=True,
        )
        order = Order.objects.create(
            user=superuser,
            order_number="ORD-20261210-ABCD1234",
            status=Order.Status.PENDING,
            coupon=coupon,
            subtotal_amount=Decimal("1499.00"),
            discount_amount=Decimal("149.90"),
            total_amount=Decimal("1349.10"),
            currency="INR",
            expires_at=now + timedelta(minutes=15),
        )
        Payment.objects.create(
            order=order,
            provider=Payment.Provider.RAZORPAY,
            provider_order_id="order_rzp_test_001",
            amount_minor=134910,
            currency="INR",
            status=Payment.Status.CREATED,
        )

        client = Client()
        client.force_login(superuser)
        session = client.session
        session[DEVICE_ID_SESSION_KEY] = device.persistent_id
        session.save()

        with override_settings(STORAGES=TEST_STORAGES):
            dashboard_resp = client.get(reverse("admin:index"))
            assert dashboard_resp.status_code == status.HTTP_200_OK
            assert len(dashboard_resp.context["dashboard_kpis"]) == 4

            for url_name in (
                "admin:accounts_user_changelist",
                "admin:catalog_product_changelist",
                "admin:orders_order_changelist",
                "admin:orders_coupon_changelist",
                "admin:payments_payment_changelist",
            ):
                resp = client.get(reverse(url_name))
                assert resp.status_code == status.HTTP_200_OK

            product_list = client.get(reverse("admin:catalog_product_changelist"))
            assert (
                f"{settings.FRONTEND_ORIGIN}/products/merino-tee.webp"
                in product_list.content.decode("utf-8")
            )

        with override_settings(DEBUG=True):
            assert environment_callback(None) == ["Development", "warning"]
        with override_settings(DEBUG=False):
            assert environment_callback(None) == ["Production", "success"]
        assert pending_orders_badge_callback(None) == "1"
