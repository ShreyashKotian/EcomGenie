from __future__ import annotations

import json
import uuid

import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, override_settings
from django.urls import reverse
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework import status
from rest_framework.test import APIClient

from apps.core.admin import ContactInquiryAdmin, StoreSettingsAdmin
from apps.core.models import ContactInquiry, StoreSettings
from config.admin import new_inquiries_badge_callback

User = get_user_model()

TEST_STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

EXPECTED_SITE_CONFIG_KEYS = {
    "brand_name",
    "tagline",
    "short_description",
    "logo_text",
    "logo_url",
    "primary_color",
    "accent_color",
    "currency_code",
    "currency_symbol",
    "country_name",
    "hero_eyebrow",
    "hero_headline",
    "hero_subtitle",
    "hero_primary_cta_label",
    "hero_secondary_cta_label",
    "about_headline",
    "about_intro",
    "about_story",
    "established_year",
    "founder_name",
    "founder_role",
    "founder_quote",
    "about_mission",
    "about_vision",
    "about_values",
    "why_choose_us",
    "achievements",
    "official_email",
    "support_email",
    "support_phone",
    "whatsapp_number",
    "is_online_only",
    "physical_address",
    "operating_hours",
    "support_hours_note",
    "google_maps_url",
    "enable_contact_form",
    "social_links",
    "footer_copyright_name",
    "footer_note",
    "show_payment_icons",
    "supported_payment_methods",
    "show_author_credit",
    "author_name",
    "author_url",
    "author_linkedin_url",
    "author_code360_url",
    "seo_title",
    "seo_description",
    "shipping_notice",
    "policies",
    "updated_at",
}


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
class TestSiteConfigAPI:
    def test_get_site_config_returns_default_contract_shape(self) -> None:
        client = APIClient()
        resp = client.get("/api/site-config/")

        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert set(data.keys()) == EXPECTED_SITE_CONFIG_KEYS
        assert set(data["policies"].keys()) == {"privacy", "terms", "shipping", "refund"}
        assert data["brand_name"] == "SK"
        assert data["currency_code"] == "INR"
        assert data["currency_symbol"] == "₹"
        assert data["enable_contact_form"] is True
        assert "Legal Review" in data["policies"]["privacy"]

    def test_get_site_config_reflects_live_db_updates(self) -> None:
        settings_obj = StoreSettings.get_solo()
        settings_obj.brand_name = "Aura Craft"
        settings_obj.primary_color = "#0f172a"
        settings_obj.privacy_policy = "Updated privacy terms."
        settings_obj.enable_contact_form = False
        settings_obj.achievements = [{"label": "Orders", "value": "5,000+"}]
        settings_obj.social_links = {"instagram": "https://instagram.com/auracraft"}
        settings_obj.full_clean()
        settings_obj.save()

        client = APIClient()
        resp = client.get("/api/site-config/")

        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["brand_name"] == "Aura Craft"
        assert data["primary_color"] == "#0f172a"
        assert data["policies"]["privacy"] == "Updated privacy terms."
        assert data["enable_contact_form"] is False
        assert data["achievements"] == [{"label": "Orders", "value": "5,000+"}]
        assert data["social_links"] == {"instagram": "https://instagram.com/auracraft"}


@pytest.mark.django_db
class TestContactInquiryAPI:
    def test_post_contact_creates_inquiry_and_returns_201(self) -> None:
        StoreSettings.get_solo()
        client = APIClient()
        payload = {
            "full_name": "Priya Sharma",
            "email": "priya@example.com",
            "phone": "+91 98111 22333",
            "subject": "Bulk corporate order",
            "message": "Interested in 25 linen shirts for an offsite.",
            "website": "",
        }
        resp = client.post("/api/contact/", data=payload, format="json")

        assert resp.status_code == status.HTTP_201_CREATED
        body = resp.json()
        assert body["message"] == "Thank you for contacting us. Your inquiry has been received."
        inquiry_id = uuid.UUID(body["id"])

        inquiry = ContactInquiry.objects.get(pk=inquiry_id)
        assert inquiry.full_name == "Priya Sharma"
        assert inquiry.email == "priya@example.com"
        assert inquiry.phone == "+91 98111 22333"
        assert inquiry.subject == "Bulk corporate order"
        assert inquiry.status == ContactInquiry.Status.NEW

    def test_post_contact_rejects_honeypot_website_with_400(self) -> None:
        StoreSettings.get_solo()
        client = APIClient()
        payload = {
            "full_name": "Spam Bot",
            "email": "bot@example.com",
            "subject": "Promo",
            "message": "Buy cheap links now.",
            "website": "https://spam.example.com",
        }
        resp = client.post("/api/contact/", data=payload, format="json")

        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        assert resp.json()["error"]["code"] == "validation_error"
        assert ContactInquiry.objects.count() == 0

    def test_post_contact_rejects_when_contact_form_disabled_with_400(self) -> None:
        settings_obj = StoreSettings.get_solo()
        settings_obj.enable_contact_form = False
        settings_obj.save()

        client = APIClient()
        payload = {
            "full_name": "Priya Sharma",
            "email": "priya@example.com",
            "subject": "Support",
            "message": "Need help with my order.",
        }
        resp = client.post("/api/contact/", data=payload, format="json")

        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        assert resp.json()["error"]["code"] == "validation_error"
        assert ContactInquiry.objects.count() == 0

    def test_post_contact_enforces_5_per_minute_rate_limit(self) -> None:
        StoreSettings.get_solo()
        client = APIClient()
        payload = {
            "full_name": "Rohan Verma",
            "email": "rohan@example.com",
            "subject": "Delivery timing",
            "message": "When will my order ship?",
        }

        statuses = []
        for i in range(6):
            resp = client.post(
                "/api/contact/",
                data=payload,
                format="json",
                REMOTE_ADDR="198.51.100.42",
                HTTP_X_FORWARDED_FOR=f"203.0.113.{i + 1}",
            )
            statuses.append(resp.status_code)

        assert statuses[:5] == [status.HTTP_201_CREATED] * 5
        assert statuses[5] == status.HTTP_429_TOO_MANY_REQUESTS
        assert ContactInquiry.objects.count() == 5


@pytest.mark.django_db
class TestCoreUnfoldAdmin:
    def _otp_verified_staff_client(self) -> Client:
        superuser = User.objects.create_superuser(
            username="core_ops_admin",
            email="core_admin@example.com",
            password="Str0ng!CoreAdmin#1",
        )
        device = TOTPDevice.objects.create(user=superuser, name="default", confirmed=True)
        client = Client()
        client.force_login(superuser)
        session = client.session
        session[DEVICE_ID_SESSION_KEY] = device.persistent_id
        session.save()
        return client

    def test_store_settings_admin_redirect_tabs_and_permissions(self) -> None:
        assert isinstance(admin.site._registry.get(StoreSettings), StoreSettingsAdmin)
        assert isinstance(admin.site._registry.get(ContactInquiry), ContactInquiryAdmin)

        client = self._otp_verified_staff_client()
        changelist_url = reverse("admin:core_storesettings_changelist")

        with override_settings(STORAGES=TEST_STORAGES):
            resp = client.get(changelist_url)
            solo = StoreSettings.get_solo()
            change_url = reverse("admin:core_storesettings_change", args=[solo.pk])

            assert resp.status_code == status.HTTP_302_FOUND
            assert resp["Location"] == change_url

            change_resp = client.get(change_url)
            assert change_resp.status_code == status.HTTP_200_OK
            html = change_resp.content.decode("utf-8")
            for tab_title in (
                "Business &amp; Branding",
                "Homepage Hero",
                "About Us",
                "Contact &amp; Support",
                "Social &amp; Footer",
                "SEO, Shipping &amp; Policies",
            ):
                assert tab_title in html

            # Singleton add/delete disabled once StoreSettings row exists
            store_admin = admin.site._registry[StoreSettings]
            request = change_resp.wsgi_request
            assert store_admin.has_add_permission(request) is False
            assert store_admin.has_delete_permission(request, solo) is False

            # Submitting invalid hex color triggers StoreSettings.full_clean() via ModelForm
            form_data = {
                "brand_name": "Updated Store",
                "tagline": solo.tagline,
                "short_description": solo.short_description,
                "logo_text": solo.logo_text,
                "logo_url": solo.logo_url,
                "primary_color": "invalid-hex",
                "accent_color": solo.accent_color,
                "currency_code": solo.currency_code,
                "currency_symbol": solo.currency_symbol,
                "country_name": solo.country_name,
                "hero_eyebrow": solo.hero_eyebrow,
                "hero_headline": solo.hero_headline,
                "hero_subtitle": solo.hero_subtitle,
                "hero_primary_cta_label": solo.hero_primary_cta_label,
                "hero_secondary_cta_label": solo.hero_secondary_cta_label,
                "about_headline": solo.about_headline,
                "about_intro": solo.about_intro,
                "about_story": solo.about_story,
                "established_year": "",
                "founder_name": solo.founder_name,
                "founder_role": solo.founder_role,
                "founder_quote": solo.founder_quote,
                "about_mission": solo.about_mission,
                "about_vision": solo.about_vision,
                "about_values": json.dumps(solo.about_values),
                "why_choose_us": json.dumps(solo.why_choose_us),
                "achievements": json.dumps(solo.achievements),
                "official_email": solo.official_email,
                "support_email": solo.support_email,
                "support_phone": solo.support_phone,
                "whatsapp_number": solo.whatsapp_number,
                "is_online_only": "on" if solo.is_online_only else "",
                "physical_address": solo.physical_address,
                "operating_hours": solo.operating_hours,
                "support_hours_note": solo.support_hours_note,
                "google_maps_url": solo.google_maps_url,
                "enable_contact_form": "on" if solo.enable_contact_form else "",
                "social_links": json.dumps(solo.social_links),
                "footer_copyright_name": solo.footer_copyright_name,
                "footer_note": solo.footer_note,
                "show_payment_icons": "on" if solo.show_payment_icons else "",
                "supported_payment_methods": json.dumps(solo.supported_payment_methods),
                "show_author_credit": "on" if solo.show_author_credit else "",
                "author_name": solo.author_name,
                "author_url": solo.author_url,
                "author_linkedin_url": solo.author_linkedin_url,
                "author_code360_url": solo.author_code360_url,
                "seo_title": solo.seo_title,
                "seo_description": solo.seo_description,
                "shipping_notice": solo.shipping_notice,
                "privacy_policy": solo.privacy_policy,
                "terms_and_conditions": solo.terms_and_conditions,
                "shipping_policy": solo.shipping_policy,
                "refund_policy": solo.refund_policy,
            }
            invalid_post = client.post(change_url, data=form_data)
            assert invalid_post.status_code == status.HTTP_200_OK
            solo.refresh_from_db()
            assert solo.brand_name == "SK"

            form_data["primary_color"] = "#0f172a"
            valid_post = client.post(change_url, data=form_data)
            assert valid_post.status_code == status.HTTP_302_FOUND
            solo.refresh_from_db()
            assert solo.brand_name == "Updated Store"
            assert solo.primary_color == "#0f172a"

    def test_contact_inquiry_admin_changelist_and_badge_callback(self) -> None:
        assert new_inquiries_badge_callback(None) == ""

        inq_new = ContactInquiry.objects.create(
            full_name="Aarav Mehta",
            email="aarav@example.com",
            subject="Size exchange",
            message="Can I exchange M for L?",
            status=ContactInquiry.Status.NEW,
        )
        ContactInquiry.objects.create(
            full_name="Diya Nair",
            email="diya@example.com",
            subject="Order invoice",
            message="Need GST invoice copy.",
            status=ContactInquiry.Status.RESOLVED,
        )
        assert new_inquiries_badge_callback(None) == "1"

        client = self._otp_verified_staff_client()
        with override_settings(STORAGES=TEST_STORAGES):
            list_resp = client.get(reverse("admin:core_contactinquiry_changelist"))
            assert list_resp.status_code == status.HTTP_200_OK
            assert "Size exchange" in list_resp.content.decode("utf-8")

            change_resp = client.get(
                reverse("admin:core_contactinquiry_change", args=[inq_new.pk])
            )
            assert change_resp.status_code == status.HTTP_200_OK
