from __future__ import annotations

import uuid

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from apps.core.models import ContactInquiry, StoreSettings


@pytest.mark.django_db
class TestStoreSettingsModel:
    def test_get_solo_is_idempotent_and_has_contract_defaults(self) -> None:
        first = StoreSettings.get_solo()
        second = StoreSettings.get_solo()

        assert isinstance(first.id, uuid.UUID)
        assert first.id == second.id
        assert StoreSettings.objects.count() == 1
        assert first.singleton_key == "default"
        assert first.brand_name == "SK"
        assert first.tagline == "Modern Essentials Store"
        assert first.logo_text == "SK"
        assert first.logo_url == ""
        assert first.primary_color == "#1e293b"
        assert first.accent_color == "#4338ca"
        assert first.currency_code == "INR"
        assert first.currency_symbol == "₹"
        assert first.country_name == "India"
        assert first.established_year is None
        assert first.founder_name == ""
        assert first.achievements == []
        assert len(first.about_values) >= 1
        assert len(first.why_choose_us) >= 1
        assert first.official_email == "hello@example.com"
        assert first.support_email == "support@example.com"
        assert first.is_online_only is True
        assert first.enable_contact_form is True
        assert first.social_links == {}
        assert first.supported_payment_methods == [
            "UPI",
            "Cards",
            "NetBanking",
            "Razorpay",
        ]
        assert first.show_author_credit is True
        assert first.author_name == "ShreyashK"
        assert "Legal Review" in first.privacy_policy
        assert "Legal Review" in first.terms_and_conditions
        assert "Legal Review" in first.shipping_policy
        assert "Legal Review" in first.refund_policy
        first.full_clean()

    def test_save_forces_singleton_key_and_prevents_second_row(self) -> None:
        StoreSettings.get_solo()

        duplicate = StoreSettings(singleton_key="other", brand_name="Other")
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                duplicate.save()

        assert duplicate.singleton_key == "default"
        assert StoreSettings.objects.count() == 1

    @pytest.mark.parametrize("field", ["primary_color", "accent_color"])
    @pytest.mark.parametrize(
        "bad_color",
        ["1e293b", "#fff", "#12345", "#1234567", "#GGGGGG", "slate", ""],
    )
    def test_clean_rejects_invalid_hex_colors(self, field: str, bad_color: str) -> None:
        settings_obj = StoreSettings.get_solo()
        setattr(settings_obj, field, bad_color)

        with pytest.raises(ValidationError) as exc_info:
            settings_obj.full_clean()

        assert field in exc_info.value.message_dict

    def test_clean_accepts_valid_hex_colors(self) -> None:
        settings_obj = StoreSettings.get_solo()
        settings_obj.primary_color = "#0F172A"
        settings_obj.accent_color = "#4f46e5"

        settings_obj.full_clean()

    @pytest.mark.parametrize(
        "field",
        [
            "logo_url",
            "google_maps_url",
            "author_url",
            "author_linkedin_url",
            "author_code360_url",
        ],
    )
    @pytest.mark.parametrize(
        "bad_url",
        ["http://example.com", "javascript:alert(1)", "not-a-url", "ftp://example.com"],
    )
    def test_clean_rejects_non_https_external_urls(
        self, field: str, bad_url: str
    ) -> None:
        settings_obj = StoreSettings.get_solo()
        setattr(settings_obj, field, bad_url)

        with pytest.raises(ValidationError) as exc_info:
            settings_obj.full_clean()

        assert field in exc_info.value.message_dict

    def test_clean_validates_social_links_https_urls(self) -> None:
        settings_obj = StoreSettings.get_solo()
        settings_obj.social_links = {
            "instagram": "https://instagram.com/skstore",
            "x": "",
        }
        settings_obj.full_clean()

        settings_obj.social_links = {"instagram": "http://instagram.com/skstore"}
        with pytest.raises(ValidationError) as exc_info:
            settings_obj.full_clean()
        assert "social_links" in exc_info.value.message_dict

        settings_obj.social_links = ["https://instagram.com/skstore"]  # type: ignore[assignment]
        with pytest.raises(ValidationError) as exc_info:
            settings_obj.full_clean()
        assert "social_links" in exc_info.value.message_dict


@pytest.mark.django_db
class TestContactInquiryModel:
    def test_create_contact_inquiry_defaults_and_status_choices(self) -> None:
        inquiry = ContactInquiry.objects.create(
            full_name="Aarav Mehta",
            email="aarav@example.com",
            subject="Order sizing question",
            message="Could you confirm the chest measurement for size M?",
        )

        assert isinstance(inquiry.id, uuid.UUID)
        assert inquiry.status == ContactInquiry.Status.NEW
        assert inquiry.phone == ""
        assert inquiry.staff_notes == ""
        assert inquiry.created_at is not None
        assert inquiry.updated_at is not None
        inquiry.full_clean()

        inquiry.status = ContactInquiry.Status.IN_PROGRESS
        inquiry.staff_notes = "Assigned to support desk."
        inquiry.save()
        inquiry.refresh_from_db()
        assert inquiry.status == ContactInquiry.Status.IN_PROGRESS
        assert inquiry.staff_notes == "Assigned to support desk."

        inquiry.status = ContactInquiry.Status.RESOLVED
        inquiry.save()
        inquiry.refresh_from_db()
        assert inquiry.status == ContactInquiry.Status.RESOLVED

    def test_contact_inquiry_rejects_message_over_3000_chars(self) -> None:
        inquiry = ContactInquiry(
            full_name="Aarav Mehta",
            email="aarav@example.com",
            subject="Long message",
            message="x" * 3001,
        )

        with pytest.raises(ValidationError) as exc_info:
            inquiry.full_clean()

        assert "message" in exc_info.value.message_dict
